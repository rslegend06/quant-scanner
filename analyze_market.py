import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import pytz
import warnings
warnings.filterwarnings('ignore')

DEFAULT_TICKERS = [
    # Mega-cap Tech (7)
    'AAPL', 'MSFT', 'NVDA', 'AMZN', 'GOOGL', 'META', 'TSLA',
    # Semiconductors (4) - removed QCOM
    'AVGO', 'AMD', 'ASML', 'MU',
    # Space / Defense / Aerospace (5)
    'LMT', 'RTX', 'BA', 'NOC', 'LHX',
    # Software / Cloud (3) - removed ORCL
    'NFLX', 'SNOW', 'PLTR',
    # Financials (3) - removed MS
    'JPM', 'V', 'BLK',
    # Healthcare (3)
    'UNH', 'JNJ', 'ABBV',
    # Energy / Clean Energy (3)
    'NEE', 'ENPH', 'COST',
    # Industrial / Consumer (2)
    'WMT', 'HD'
]

eastern = pytz.timezone('America/New_York')

def get_market_session():
    now = datetime.now(eastern)
    hour = now.hour
    minute = now.minute
    weekday = now.weekday()

    if weekday >= 5:
        return 'CLOSED (Weekend)', now
    elif hour < 4 or (hour == 4 and minute == 0):
        return 'CLOSED', now
    elif hour < 9 or (hour == 9 and minute < 30):
        return 'PRE-MARKET', now
    elif hour < 16 or (hour == 16 and minute == 0):
        return 'REGULAR HOURS', now
    elif hour < 20:
        return 'AFTER-HOURS', now
    else:
        return 'CLOSED', now

def compute_indicators(df):
    df = df.copy()

    df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()
    df['SMA_50'] = df['Close'].rolling(window=50).mean()
    df['SMA_200'] = df['Close'].rolling(window=200).mean()

    delta = df['Close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
    rs = gain / loss
    df['RSI_14'] = 100 - (100 / (1 + rs))

    ema_12 = df['Close'].ewm(span=12, adjust=False).mean()
    ema_26 = df['Close'].ewm(span=26, adjust=False).mean()
    df['MACD'] = ema_12 - ema_26
    df['MACD_Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()
    df['MACD_Hist'] = df['MACD'] - df['MACD_Signal']
    df['MACD_Hist_Slope'] = df['MACD_Hist'].diff()

    df['BB_Middle'] = df['Close'].rolling(window=20).mean()
    bb_std = df['Close'].rolling(window=20).std()
    df['BB_Upper'] = df['BB_Middle'] + 2 * bb_std
    df['BB_Lower'] = df['BB_Middle'] - 2 * bb_std
    df['BB_Position'] = (df['Close'] - df['BB_Lower']) / (df['BB_Upper'] - df['BB_Lower'])

    df['Vol_Avg_20'] = df['Volume'].rolling(window=20).mean()
    df['RVOL'] = df['Volume'] / df['Vol_Avg_20']

    high_low = df['High'] - df['Low']
    high_close = np.abs(df['High'] - df['Close'].shift())
    low_close = np.abs(df['Low'] - df['Close'].shift())
    ranges = pd.concat([high_low, high_close, low_close], axis=1)
    true_range = ranges.max(axis=1)
    df['ATR_14'] = true_range.rolling(window=14).mean()

    return df

def generate_signal(row, prev_row):
    price = row['Close']
    above_ema20 = price > row['EMA_20']
    above_sma50 = price > row['SMA_50']
    above_sma200 = price > row['SMA_200']
    trend_score = sum([above_ema20, above_sma50, above_sma200])

    rsi = row['RSI_14']
    macd_hist = row['MACD_Hist']
    macd_slope = row['MACD_Hist_Slope']
    bb_pos = row['BB_Position']
    rvol = row['RVOL']

    buy_conditions = [
        trend_score >= 2,
        rsi > 35 and rsi < 75,
        macd_hist > -0.5,
        macd_slope > -0.2,
        bb_pos > 0.1 and bb_pos < 0.9,
        rvol > 0.6,
    ]

    sell_conditions = [
        trend_score <= 1,
        rsi > 75,
        macd_hist < -0.5,
        macd_slope < -0.2,
        bb_pos > 0.9,
    ]

    buy_score = sum(buy_conditions)
    sell_score = sum(sell_conditions)

    if buy_score >= 4:
        return 'BUY'
    elif sell_score >= 3:
        return 'SELL'
    else:
        return 'WATCH'

def backtest_90_day(ticker, df):
    if len(df) < 200:
        return None

    df = compute_indicators(df)
    cutoff = df.index[-1] - timedelta(days=120)
    df_recent = df[df.index >= cutoff].copy()

    if len(df_recent) < 30:
        return None

    signals = ['HOLD']
    for i in range(1, len(df_recent)):
        sig = generate_signal(df_recent.iloc[i], df_recent.iloc[i-1])
        signals.append(sig)
    df_recent['Signal'] = signals

    results = {'BUY': [], 'SELL': [], 'WATCH': [], 'HOLD': []}

    for i in range(len(df_recent) - 5):
        signal = df_recent.iloc[i]['Signal']
        entry_price = df_recent.iloc[i]['Close']
        exit_price = df_recent.iloc[i+5]['Close']
        ret = (exit_price - entry_price) / entry_price * 100
        if signal in results:
            results[signal].append(ret)

    summary = {}
    for sig, rets in results.items():
        if rets:
            summary[sig] = {
                'count': len(rets),
                'win_rate': sum(1 for r in rets if r > 0) / len(rets) * 100,
                'avg_return': np.mean(rets),
                'median_return': np.median(rets)
            }
        else:
            summary[sig] = {'count': 0, 'win_rate': 0, 'avg_return': 0, 'median_return': 0}

    return summary

def analyze_ticker(ticker):
    try:
        stock = yf.Ticker(ticker)
        df_daily = stock.history(period='1y', interval='1d')

        if df_daily.empty:
            return None

        df_daily = compute_indicators(df_daily)
        latest = df_daily.iloc[-1]
        prev = df_daily.iloc[-2] if len(df_daily) > 1 else latest

        signal = generate_signal(latest, prev)
        backtest = backtest_90_day(ticker, df_daily)

        current_price = latest['Close']
        ema20 = latest['EMA_20']
        sma50 = latest['SMA_50']
        sma200 = latest['SMA_200']
        rsi = latest['RSI_14']
        macd_hist = latest['MACD_Hist']
        macd_slope = latest['MACD_Hist_Slope']
        bb_pos = latest['BB_Position']
        rvol = latest['RVOL']
        atr = latest['ATR_14']

        recent_high = df_daily['High'].tail(20).max()
        recent_low = df_daily['Low'].tail(20).min()

        if signal == 'BUY':
            entry = current_price
            stop = current_price - 2 * atr
            target = current_price + 3 * atr
        elif signal == 'SELL':
            entry = current_price
            stop = current_price + 2 * atr
            target = current_price - 3 * atr
        else:
            entry = stop = target = current_price

        risk = abs(entry - stop)
        reward = abs(target - entry)
        rr_ratio = reward / risk if risk > 0 else 0

        now = datetime.now(eastern)

        # Calculate signal strength (same logic as in app.py and api.py)
        buy_wr = backtest['BUY']['win_rate'] if backtest else 0
        trend = sum([
            current_price > ema20 if not pd.isna(ema20) else False,
            current_price > sma50 if not pd.isna(sma50) else False,
            current_price > sma200 if not pd.isna(sma200) else False
        ])
        rsi_val = round(rsi, 1) if not pd.isna(rsi) else 50
        
        strength = 0
        if signal == 'BUY':
            strength += 30
        elif signal == 'SELL':
            strength += 20
        strength += trend * 10
        strength += min(buy_wr / 2, 25)
        if 40 <= rsi_val <= 60:
            strength += 10
        elif 30 <= rsi_val <= 70:
            strength += 5
        strength = min(strength, 100)

        return {
            'ticker': ticker,
            'price': round(current_price, 2),
            'signal': signal,
            'rsi': rsi_val,
            'macd_hist': round(macd_hist, 3) if not pd.isna(macd_hist) else 0,
            'macd_slope': round(macd_slope, 3) if not pd.isna(macd_slope) else 0,
            'bb_position': round(bb_pos, 2) if not pd.isna(bb_pos) else 0.5,
            'rvol': round(rvol, 2) if not pd.isna(rvol) else 1,
            'atr': round(atr, 2) if not pd.isna(atr) else 0,
            'above_ema20': bool(current_price > ema20) if not pd.isna(ema20) else False,
            'above_sma50': bool(current_price > sma50) if not pd.isna(sma50) else False,
            'above_sma200': bool(current_price > sma200) if not pd.isna(sma200) else False,
            'trend_score': trend,
            'recent_high': round(recent_high, 2),
            'recent_low': round(recent_low, 2),
            'entry': round(entry, 2),
            'stop': round(stop, 2),
            'target': round(target, 2),
            'risk': round(risk, 2),
            'reward': round(reward, 2),
            'rr_ratio': round(rr_ratio, 2),
            'backtest': backtest,
            'timestamp': now.strftime('%Y-%m-%d %H:%M:%S %z'),
            'df_daily': df_daily,
            'strength': strength
        }
    except Exception as e:
        import traceback
        print(f"Error analyzing {ticker}: {e}")
        traceback.print_exc()
        return None

def run_scan(tickers=None):
    if tickers is None:
        tickers = DEFAULT_TICKERS

    results = []
    for ticker in tickers:
        result = analyze_ticker(ticker)
        if result:
            results.append(result)

    log_signals(results)
    return results

def log_signals(results):
    log_file = 'signals_log.csv'

    rows = []
    for r in results:
        bt = r['backtest']
        row = {
            'timestamp': r['timestamp'],
            'ticker': r['ticker'],
            'price': r['price'],
            'signal': r['signal'],
            'rsi': r['rsi'],
            'macd_hist': r['macd_hist'],
            'bb_position': r['bb_position'],
            'rvol': r['rvol'],
            'trend_score': r['trend_score'],
            'entry': r['entry'],
            'stop': r['stop'],
            'target': r['target'],
            'risk': r['risk'],
            'reward': r['reward'],
            'rr_ratio': r['rr_ratio'],
            'backtest_buy_wr': bt['BUY']['win_rate'] if bt else 0,
            'backtest_buy_count': bt['BUY']['count'] if bt else 0,
            'backtest_buy_avg_ret': bt['BUY']['avg_return'] if bt else 0,
            'backtest_sell_wr': bt['SELL']['win_rate'] if bt else 0,
            'backtest_sell_count': bt['SELL']['count'] if bt else 0,
            'backtest_sell_avg_ret': bt['SELL']['avg_return'] if bt else 0,
        }
        rows.append(row)

    df_new = pd.DataFrame(rows)

    try:
        df_existing = pd.read_csv(log_file)
        if df_existing.empty:
            df_combined = df_new
        else:
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        df_combined = df_new

    df_combined.to_csv(log_file, index=False)
    return len(rows)

def get_signal_strength(row):
    bt = row['backtest']
    buy_wr = bt['BUY']['win_rate'] if bt else 0
    trend = row['trend_score']
    rsi = row['rsi']

    strength = 0
    if row['signal'] == 'BUY':
        strength += 30
    elif row['signal'] == 'SELL':
        strength += 20

    strength += trend * 10
    strength += min(buy_wr / 2, 25)
    if 40 <= rsi <= 60:
        strength += 10
    elif 30 <= rsi <= 70:
        strength += 5

    return min(strength, 100)

if __name__ == '__main__':
    session, now = get_market_session()
    print(f"Market Session: {session} | {now.strftime('%Y-%m-%d %H:%M %z')}")
    results = run_scan()
    for r in results:
        strength = get_signal_strength(r)
        bt = r['backtest']
        buy_wr = bt['BUY']['win_rate'] if bt else 0
        print(f"{r['ticker']:6} ${r['price']:>8.2f} {r['signal']:5} RSI:{r['rsi']:>5.1f} Trend:{r['trend_score']}/3 WR:{buy_wr:.0f}% Strength:{strength:.0f}")