"""
Shared scanning engine for Quant-Scanner.

The CLI (analyze_market.py), the API (api.py) and the Streamlit dashboard (app.py)
all import from here, so indicators, signal rules, backtests and the signal log
are defined exactly once.
"""
import logging
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import numpy as np
import pandas as pd
import pytz

from data_manager import get_data_manager

logger = logging.getLogger(__name__)

WATCHLIST = {
    'Mega-cap Tech': ['AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA'],
    'Semiconductors': ['AVGO', 'AMD', 'ASML', 'MU', 'TSM', 'ARM', 'MRVL'],
    'Space / Defense / Aerospace': ['LMT', 'RTX', 'BA', 'NOC', 'LHX', 'GD', 'KTOS', 'RKLB', 'ASTS'],
    'Software / Cloud / Media': ['NFLX', 'SNOW', 'PLTR', 'CRM', 'NOW', 'CRWD'],
    'Financials': ['JPM', 'V', 'BLK', 'GS', 'MA', 'COIN'],
    'Healthcare': ['UNH', 'JNJ', 'ABBV', 'LLY'],
    'Energy / Power': ['NEE', 'ENPH', 'XOM', 'CVX', 'CEG', 'GEV'],
    'Consumer': ['COST', 'WMT', 'HD'],
}
DEFAULT_TICKERS = [t for group in WATCHLIST.values() for t in group]

# MACD is measured in dollars, so a fixed dollar threshold is far stricter on a
# $30 stock than on a $900 one. These are percentages of the closing price.
MACD_HIST_PCT_MIN = -0.25
MACD_SLOPE_PCT_MIN = -0.10

ATR_STOP_MULT = 2
ATR_TARGET_MULT = 3
BACKTEST_WINDOW_DAYS = 120  # calendar days, roughly 82 trading days
BACKTEST_HOLD_DAYS = 5      # trading days
EXIT_MODES = ('fixed', 'stop_target')

# Two years, so the 200-day average is defined across the whole backtest window
# and across a one-year chart.
HISTORY_PERIOD = '2y'
SCAN_WORKERS = 6

LOG_FILE = os.getenv('SIGNALS_LOG', 'signals_log.csv')
_log_lock = threading.Lock()

eastern = pytz.timezone('America/New_York')


def get_market_session():
    """Return (session name, current Eastern time, whether regular trading is open)."""
    now = datetime.now(eastern)
    minutes = now.hour * 60 + now.minute

    if now.weekday() >= 5:
        return 'CLOSED (Weekend)', now, False
    if minutes <= 4 * 60:
        return 'CLOSED', now, False
    if minutes < 9 * 60 + 30:
        return 'PRE-MARKET', now, False
    if minutes <= 16 * 60:
        return 'REGULAR HOURS', now, True
    if minutes < 20 * 60:
        return 'AFTER-HOURS', now, False
    return 'CLOSED', now, False


# ─── Indicators and signal rules ────────────────────────────────

def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    close = df['Close']

    df['EMA_20'] = close.ewm(span=20, adjust=False).mean()
    df['SMA_20'] = close.rolling(window=20).mean()
    df['SMA_50'] = close.rolling(window=50).mean()
    df['SMA_200'] = close.rolling(window=200).mean()

    delta = close.diff()
    gain = delta.where(delta > 0, 0).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    df['RSI_14'] = 100 - (100 / (1 + gain / loss))

    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    df['MACD'] = ema_12 - ema_26
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
    df['MACD_Hist_Slope'] = df['MACD_Hist'].diff()
    df['MACD_Hist_Pct'] = df['MACD_Hist'] / close * 100
    df['MACD_Slope_Pct'] = df['MACD_Hist_Slope'] / close * 100

    bb_std = close.rolling(window=20).std()
    df['BB_Middle'] = df['SMA_20']
    df['BB_Upper'] = df['BB_Middle'] + 2 * bb_std
    df['BB_Lower'] = df['BB_Middle'] - 2 * bb_std
    df['BB_Position'] = (close - df['BB_Lower']) / (df['BB_Upper'] - df['BB_Lower'])

    df['Vol_Avg_20'] = df['Volume'].rolling(window=20).mean()
    df['RVOL'] = df['Volume'] / df['Vol_Avg_20']

    true_range = pd.concat([
        df['High'] - df['Low'],
        (df['High'] - close.shift()).abs(),
        (df['Low'] - close.shift()).abs(),
    ], axis=1).max(axis=1)
    df['ATR_14'] = true_range.rolling(window=14).mean()

    return df


def _trend_score(row) -> int:
    # A moving average that is not defined yet (NaN) compares False, so it never
    # counts in the stock's favour.
    return int(sum(bool(row['Close'] > row[ma]) for ma in ('EMA_20', 'SMA_50', 'SMA_200')))


def evaluate_conditions(trend_score, rsi, macd_hist_pct, macd_slope_pct, bb_position, rvol) -> Dict[str, List[dict]]:
    """Every BUY and SELL condition with its outcome. The signal and the dashboard both use this."""
    buy = [
        ('Trend alignment: price above at least 2 of EMA20, SMA50, SMA200', trend_score >= 2),
        ('RSI in healthy range: 35 < RSI < 75', 35 < rsi < 75),
        (f'MACD histogram above {MACD_HIST_PCT_MIN}% of price', macd_hist_pct > MACD_HIST_PCT_MIN),
        (f'MACD histogram change above {MACD_SLOPE_PCT_MIN}% of price', macd_slope_pct > MACD_SLOPE_PCT_MIN),
        ('Price inside Bollinger Bands: 0.1 < position < 0.9', 0.1 < bb_position < 0.9),
        ('Volume confirmation: relative volume > 0.6x', rvol > 0.6),
    ]
    sell = [
        ('Trend breakdown: price above 1 or fewer averages', trend_score <= 1),
        ('RSI overbought: RSI > 75', rsi > 75),
        (f'MACD histogram below {MACD_HIST_PCT_MIN}% of price', macd_hist_pct < MACD_HIST_PCT_MIN),
        (f'MACD histogram change below {MACD_SLOPE_PCT_MIN}% of price', macd_slope_pct < MACD_SLOPE_PCT_MIN),
        ('Price at upper Bollinger Band: position > 0.9', bb_position > 0.9),
    ]
    return {
        side: [{'description': text, 'passed': bool(ok)} for text, ok in rules]
        for side, rules in (('BUY', buy), ('SELL', sell))
    }


def generate_signal(row) -> str:
    trend = _trend_score(row)
    conditions = evaluate_conditions(
        trend, row['RSI_14'], row['MACD_Hist_Pct'], row['MACD_Slope_Pct'],
        row['BB_Position'], row['RVOL'],
    )
    buy_score = sum(c['passed'] for c in conditions['BUY'])
    sell_score = sum(c['passed'] for c in conditions['SELL'])

    # A stock below all three averages is never a BUY, whatever else passes.
    if buy_score >= 4 and trend > 0:
        return 'BUY'
    if sell_score >= 3:
        return 'SELL'
    return 'WATCH'


def trade_levels(signal: str, price: float, atr: float):
    """Entry, stop (2x ATR) and target (3x ATR). WATCH has no trade, so all three equal the price."""
    if signal not in ('BUY', 'SELL') or pd.isna(atr):
        return price, price, price
    side = 1 if signal == 'BUY' else -1
    return price, price - side * ATR_STOP_MULT * atr, price + side * ATR_TARGET_MULT * atr


# ─── Backtest ───────────────────────────────────────────────────

def _trade_return(df: pd.DataFrame, i: int, signal: str, exit_mode: str) -> float:
    """Percent return of the trade opened at bar i's close. Positive means the signal was right."""
    entry = df['Close'].iloc[i]
    exit_price = df['Close'].iloc[i + BACKTEST_HOLD_DAYS]
    side = -1 if signal == 'SELL' else 1

    atr = df['ATR_14'].iloc[i]
    if exit_mode == 'stop_target' and signal in ('BUY', 'SELL') and not pd.isna(atr):
        _, stop, target = trade_levels(signal, entry, atr)
        for j in range(i + 1, i + BACKTEST_HOLD_DAYS + 1):
            open_, high, low = (df[c].iloc[j] for c in ('Open', 'High', 'Low'))
            hit_stop = low <= stop if side == 1 else high >= stop
            hit_target = high >= target if side == 1 else low <= target
            # Daily bars do not say which level traded first, so assume the worse one.
            if hit_stop:
                # A gap through the stop fills at the open, not at the stop.
                exit_price = min(open_, stop) if side == 1 else max(open_, stop)
                break
            if hit_target:
                exit_price = target
                break

    return side * (exit_price - entry) / entry * 100


def backtest_90_day(df: pd.DataFrame, exit_mode: str = 'fixed') -> Optional[dict]:
    """
    Replay the signal rules over the recent window.

    Returns are directional: for SELL, a falling price is a positive return and a win.
    exit_mode 'fixed' closes after 5 trading days. 'stop_target' closes earlier if the
    2x ATR stop or the 3x ATR target is touched first.
    """
    if exit_mode not in EXIT_MODES:
        raise ValueError(f'exit_mode must be one of {EXIT_MODES}')
    if len(df) < 200:
        return None
    if 'ATR_14' not in df.columns:
        df = compute_indicators(df)

    recent = df[df.index >= df.index[-1] - timedelta(days=BACKTEST_WINDOW_DAYS)]
    if len(recent) < 30:
        return None

    returns = {'BUY': [], 'SELL': [], 'WATCH': []}
    for i in range(len(recent) - BACKTEST_HOLD_DAYS):
        signal = generate_signal(recent.iloc[i])
        returns[signal].append(_trade_return(recent, i, signal, exit_mode))

    return {
        signal: {
            'count': len(rets),
            'win_rate': sum(r > 0 for r in rets) / len(rets) * 100 if rets else 0.0,
            'avg_return': float(np.mean(rets)) if rets else 0.0,
            'median_return': float(np.median(rets)) if rets else 0.0,
        }
        for signal, rets in returns.items()
    }


# ─── Scanning ───────────────────────────────────────────────────

def get_signal_strength(result: dict) -> float:
    bt = result['backtest']
    strength = {'BUY': 30, 'SELL': 20}.get(result['signal'], 0)
    strength += result['trend_score'] * 10
    strength += min((bt['BUY']['win_rate'] if bt else 0) / 2, 25)
    if 40 <= result['rsi'] <= 60:
        strength += 10
    elif 30 <= result['rsi'] <= 70:
        strength += 5
    return min(strength, 100)


def _num(value, digits: int, default: float) -> float:
    return default if pd.isna(value) else round(float(value), digits)


def get_price_history(ticker: str) -> pd.DataFrame:
    """Daily bars with indicators, from the first data source that has them."""
    raw = get_data_manager().get_history(ticker, HISTORY_PERIOD)
    df = compute_indicators(raw)
    df.attrs['source'] = raw.attrs.get('source', 'unknown')
    return df


def analyze_ticker(ticker: str, exit_mode: str = 'fixed') -> Optional[dict]:
    try:
        df = get_price_history(ticker)
        latest = df.iloc[-1]
        price = float(latest['Close'])
        signal = generate_signal(latest)
        entry, stop, target = trade_levels(signal, price, latest['ATR_14'])
        risk, reward = abs(entry - stop), abs(target - entry)
        bt = backtest_90_day(df, exit_mode)

        result = {
            'ticker': ticker,
            'price': round(price, 2),
            'signal': signal,
            'rsi': _num(latest['RSI_14'], 1, 50.0),
            'macd_hist': _num(latest['MACD_Hist'], 3, 0.0),
            'macd_slope': _num(latest['MACD_Hist_Slope'], 3, 0.0),
            'macd_hist_pct': _num(latest['MACD_Hist_Pct'], 3, 0.0),
            'macd_slope_pct': _num(latest['MACD_Slope_Pct'], 3, 0.0),
            'bb_position': _num(latest['BB_Position'], 2, 0.5),
            'rvol': _num(latest['RVOL'], 2, 1.0),
            'atr': _num(latest['ATR_14'], 2, 0.0),
            'above_ema20': bool(price > latest['EMA_20']),
            'above_sma50': bool(price > latest['SMA_50']),
            'above_sma200': bool(price > latest['SMA_200']),
            'trend_score': _trend_score(latest),
            'recent_high': round(float(df['High'].tail(20).max()), 2),
            'recent_low': round(float(df['Low'].tail(20).min()), 2),
            'entry': round(entry, 2),
            'stop': round(stop, 2),
            'target': round(target, 2),
            'risk': round(risk, 2),
            'reward': round(reward, 2),
            'rr_ratio': round(reward / risk, 2) if risk > 0 else 0.0,
            'backtest': bt,
            'exit_mode': exit_mode,
            'data_source': df.attrs['source'],
            'timestamp': datetime.now(eastern).strftime('%Y-%m-%d %H:%M:%S %z'),
            'df_daily': df,
        }
        for side in ('buy', 'sell'):
            stats = bt[side.upper()] if bt else {'win_rate': 0.0, 'count': 0, 'avg_return': 0.0}
            result[f'backtest_{side}_wr'] = round(stats['win_rate'], 1)
            result[f'backtest_{side}_count'] = stats['count']
            result[f'backtest_{side}_avg_ret'] = round(stats['avg_return'], 2)
        result['strength'] = int(get_signal_strength(result))
        return result
    except Exception as e:
        logger.warning('Could not analyze %s: %s', ticker, e)
        return None


def run_scan(tickers: Optional[List[str]] = None, exit_mode: str = 'fixed') -> List[dict]:
    """Analyze the tickers in parallel, log the signals, and return results in the order given."""
    tickers = list(tickers or DEFAULT_TICKERS)
    with ThreadPoolExecutor(max_workers=SCAN_WORKERS) as pool:
        results = [r for r in pool.map(lambda t: analyze_ticker(t, exit_mode), tickers) if r]
    log_signals(results)
    return results


# ─── Signal log ─────────────────────────────────────────────────

LOG_COLUMNS = [
    'timestamp', 'ticker', 'price', 'signal', 'strength', 'rsi', 'macd_hist', 'bb_position',
    'rvol', 'trend_score', 'entry', 'stop', 'target', 'risk', 'reward', 'rr_ratio',
    'backtest_buy_wr', 'backtest_buy_count', 'backtest_buy_avg_ret',
    'backtest_sell_wr', 'backtest_sell_count', 'backtest_sell_avg_ret', 'exit_mode',
]


def log_signals(results: List[dict]) -> int:
    if not results:
        return 0
    new = pd.DataFrame([{c: r[c] for c in LOG_COLUMNS} for r in results])
    with _log_lock:
        try:
            new = pd.concat([pd.read_csv(LOG_FILE), new], ignore_index=True)
        except (FileNotFoundError, pd.errors.EmptyDataError):
            pass
        new.to_csv(LOG_FILE, index=False)
    return len(results)


def load_signal_log() -> pd.DataFrame:
    """The signal log, newest first, with UTC timestamps. Empty if there is none."""
    with _log_lock:
        try:
            df = pd.read_csv(LOG_FILE)
        except (FileNotFoundError, pd.errors.EmptyDataError):
            return pd.DataFrame()
    # Older rows end in EST or EDT, newer ones in a numeric offset.
    stamps = (df['timestamp'].astype(str)
              .str.replace(r'\s+EST$', ' -0500', regex=True)
              .str.replace(r'\s+EDT$', ' -0400', regex=True))
    df['timestamp'] = pd.to_datetime(stamps, format='mixed', utc=True, errors='coerce')
    return df.dropna(subset=['timestamp']).sort_values('timestamp', ascending=False)
