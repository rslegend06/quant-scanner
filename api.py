from fastapi import FastAPI, Query, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import pytz
import yfinance as yf
import warnings
warnings.filterwarnings('ignore')

app = FastAPI(title="Quant Stock Scanner API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

class ScanResult(BaseModel):
    ticker: str
    price: float
    signal: str
    rsi: float
    macd_hist: float
    macd_slope: float
    bb_position: float
    rvol: float
    atr: float
    above_ema20: bool
    above_sma50: bool
    above_sma200: bool
    trend_score: int
    recent_high: float
    recent_low: float
    entry: float
    stop: float
    target: float
    risk: float
    reward: float
    rr_ratio: float
    backtest_buy_wr: float
    backtest_buy_count: int
    backtest_buy_avg_ret: float
    backtest_sell_wr: float
    backtest_sell_count: int
    backtest_sell_avg_ret: float
    strength: int
    timestamp: str

class MarketStatus(BaseModel):
    session: str
    timestamp: str
    is_open: bool

class SignalLogEntry(BaseModel):
    timestamp: str
    ticker: str
    price: float
    signal: str
    rsi: float
    trend_score: int
    entry: float
    stop: float
    target: float
    rr_ratio: float
    backtest_buy_wr: float
    backtest_buy_count: int
    backtest_buy_avg_ret: float

def get_market_session():
    now = datetime.now(eastern)
    hour = now.hour
    minute = now.minute
    weekday = now.weekday()

    if weekday >= 5:
        return 'CLOSED (Weekend)', now, False
    elif hour < 4 or (hour == 4 and minute == 0):
        return 'CLOSED', now, False
    elif hour < 9 or (hour == 9 and minute < 30):
        return 'PRE-MARKET', now, False
    elif hour < 16 or (hour == 16 and minute == 0):
        return 'REGULAR HOURS', now, True
    elif hour < 20:
        return 'AFTER-HOURS', now, False
    else:
        return 'CLOSED', now, False

def compute_indicators(df: pd.DataFrame) -> pd.DataFrame:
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

def generate_signal(row: pd.Series, prev_row: pd.Series) -> str:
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

def backtest_90_day(df: pd.DataFrame) -> dict:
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
                'avg_return': float(np.mean(rets)),
                'median_return': float(np.median(rets))
            }
        else:
            summary[sig] = {'count': 0, 'win_rate': 0.0, 'avg_return': 0.0, 'median_return': 0.0}

    return summary

def analyze_ticker(ticker: str) -> Optional[dict]:
    try:
        stock = yf.Ticker(ticker)
        df_daily = stock.history(period='1y', interval='1d')

        if df_daily.empty:
            return None

        df_daily = compute_indicators(df_daily)
        latest = df_daily.iloc[-1]
        prev = df_daily.iloc[-2] if len(df_daily) > 1 else latest

        signal = generate_signal(latest, prev)
        backtest = backtest_90_day(df_daily)

        current_price = float(latest['Close'])
        ema20 = latest['EMA_20']
        sma50 = latest['SMA_50']
        sma200 = latest['SMA_200']
        rsi = latest['RSI_14']
        macd_hist = latest['MACD_Hist']
        macd_slope = latest['MACD_Hist_Slope']
        bb_pos = latest['BB_Position']
        rvol = latest['RVOL']
        atr = latest['ATR_14']

        recent_high = float(df_daily['High'].tail(20).max())
        recent_low = float(df_daily['Low'].tail(20).min())

        if signal == 'BUY':
            entry = current_price
            stop = current_price - 2 * float(atr) if not pd.isna(atr) else current_price * 0.95
            target = current_price + 3 * float(atr) if not pd.isna(atr) else current_price * 1.05
        elif signal == 'SELL':
            entry = current_price
            stop = current_price + 2 * float(atr) if not pd.isna(atr) else current_price * 1.05
            target = current_price - 3 * float(atr) if not pd.isna(atr) else current_price * 0.95
        else:
            entry = stop = target = current_price

        risk = abs(entry - stop)
        reward = abs(target - entry)
        rr_ratio = reward / risk if risk > 0 else 0

        now = datetime.now(eastern)

        bt = backtest
        buy_wr = bt['BUY']['win_rate'] if bt else 0
        trend = sum([
            current_price > ema20 if not pd.isna(ema20) else False,
            current_price > sma50 if not pd.isna(sma50) else False,
            current_price > sma200 if not pd.isna(sma200) else False
        ])
        rsi_val = float(rsi) if not pd.isna(rsi) else 50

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
            'rsi': round(rsi_val, 1),
            'macd_hist': round(float(macd_hist), 3) if not pd.isna(macd_hist) else 0.0,
            'macd_slope': round(float(macd_slope), 3) if not pd.isna(macd_slope) else 0.0,
            'bb_position': round(float(bb_pos), 2) if not pd.isna(bb_pos) else 0.5,
            'rvol': round(float(rvol), 2) if not pd.isna(rvol) else 1.0,
            'atr': round(float(atr), 2) if not pd.isna(atr) else 0.0,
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
            'backtest_buy_wr': round(bt['BUY']['win_rate'], 1) if bt else 0.0,
            'backtest_buy_count': bt['BUY']['count'] if bt else 0,
            'backtest_buy_avg_ret': round(bt['BUY']['avg_return'], 2) if bt else 0.0,
            'backtest_sell_wr': round(bt['SELL']['win_rate'], 1) if bt else 0.0,
            'backtest_sell_count': bt['SELL']['count'] if bt else 0,
            'backtest_sell_avg_ret': round(bt['SELL']['avg_return'], 2) if bt else 0.0,
            'strength': int(strength),
            'timestamp': now.strftime('%Y-%m-%d %H:%M:%S %z')
        }
    except Exception as e:
        print(f"Error analyzing {ticker}: {e}")
        return None

def load_signal_log() -> List[dict]:
    try:
        df = pd.read_csv('signals_log.csv')
        # Strip timezone abbreviation (EST, EDT, etc.) for parsing
        df['timestamp'] = pd.to_datetime(df['timestamp'].str.replace(r'\s+[A-Z]{3}$', '', regex=True))
        df = df.sort_values('timestamp', ascending=False)
        return df.to_dict('records')
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return []

@app.get("/api/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.now(eastern).isoformat()}

@app.get("/api/market-status", response_model=MarketStatus)
def market_status():
    session, now, is_open = get_market_session()
    return MarketStatus(session=session, timestamp=now.isoformat(), is_open=is_open)

@app.get("/api/scan", response_model=List[ScanResult])
def scan_market(tickers: Optional[str] = Query(None, description="Comma-separated tickers")):
    tickers_list = DEFAULT_TICKERS
    if tickers:
        custom = [t.strip().upper() for t in tickers.split(',') if t.strip()]
        tickers_list = list(dict.fromkeys(DEFAULT_TICKERS + custom))

    results = []
    for ticker in tickers_list:
        result = analyze_ticker(ticker)
        if result:
            results.append(result)

    results.sort(key=lambda x: x['strength'], reverse=True)
    return results

@app.get("/api/ticker/{ticker}")
def get_ticker_data(ticker: str):
    result = analyze_ticker(ticker.upper())
    if not result:
        raise HTTPException(status_code=404, detail=f"Ticker {ticker} not found")
    return result

@app.get("/api/ticker/{ticker}/chart")
def get_ticker_chart(ticker: str, days: int = 120):
    try:
        stock = yf.Ticker(ticker.upper())
        df = stock.history(period='1y', interval='1d')
        if df.empty:
            raise HTTPException(status_code=404, detail="No data")

        df = compute_indicators(df)
        df = df.tail(days)

        return {
            "dates": [d.strftime('%Y-%m-%d') for d in df.index],
            "open": df['Open'].round(2).tolist(),
            "high": df['High'].round(2).tolist(),
            "low": df['Low'].round(2).tolist(),
            "close": df['Close'].round(2).tolist(),
            "volume": df['Volume'].astype(int).tolist(),
            "ema20": df['EMA_20'].round(2).fillna(0).tolist(),
            "sma50": df['SMA_50'].round(2).fillna(0).tolist(),
            "sma200": df['SMA_200'].round(2).fillna(0).tolist(),
            "rsi": df['RSI_14'].round(1).fillna(50).tolist(),
            "macd": df['MACD'].round(3).fillna(0).tolist(),
            "macd_signal": df['MACD_Signal'].round(3).fillna(0).tolist(),
            "macd_hist": df['MACD_Hist'].round(3).fillna(0).tolist(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/signal-history", response_model=List[SignalLogEntry])
def signal_history(ticker: Optional[str] = None, signal: Optional[str] = None, limit: int = 100):
    logs = load_signal_log()
    if ticker:
        logs = [l for l in logs if l.get('ticker') == ticker.upper()]
    if signal:
        logs = [l for l in logs if l.get('signal') == signal.upper()]
    return logs[:limit]

@app.get("/api/default-tickers")
def default_tickers():
    return {"tickers": DEFAULT_TICKERS}


class PredictionPoint(BaseModel):
    date: str
    price: float
    lower: float
    upper: float


class PredictionResponse(BaseModel):
    ticker: str
    current_price: float
    predictions: List[PredictionPoint]
    expected_return_pct: float
    volatility_annualized: float
    trend: str
    method: str
    generated_at: str


def generate_prediction(ticker: str, days: int = 21, n_simulations: int = 1000) -> dict:
    """Generate Monte Carlo price prediction with confidence intervals"""
    try:
        stock = yf.Ticker(ticker)
        df = stock.history(period='1y', interval='1d')

        if df.empty or len(df) < 60:
            return None

        df = compute_indicators(df)

        returns = df['Close'].pct_change().dropna()
        mu = returns.mean()
        sigma = returns.std()

        current_price = float(df['Close'].iloc[-1])
        atr = float(df['ATR_14'].iloc[-1]) if not pd.isna(df['ATR_14'].iloc[-1]) else current_price * 0.02

        ema20 = float(df['EMA_20'].iloc[-1]) if not pd.isna(df['EMA_20'].iloc[-1]) else current_price
        sma50 = float(df['SMA_50'].iloc[-1]) if not pd.isna(df['SMA_50'].iloc[-1]) else current_price
        sma200 = float(df['SMA_200'].iloc[-1]) if not pd.isna(df['SMA_200'].iloc[-1]) else current_price

        trend_slope = (ema20 - sma50) / sma50 if sma50 > 0 else 0
        drift = mu + trend_slope * 0.1

        np.random.seed(42)
        simulations = np.zeros((n_simulations, days))

        for i in range(n_simulations):
            daily_returns = np.random.normal(drift, sigma, days)
            price_path = current_price * np.cumprod(1 + daily_returns)
            simulations[i] = price_path

        median_path = np.median(simulations, axis=0)
        lower_5 = np.percentile(simulations, 5, axis=0)
        upper_95 = np.percentile(simulations, 95, axis=0)
        lower_25 = np.percentile(simulations, 25, axis=0)
        upper_75 = np.percentile(simulations, 75, axis=0)

        last_date = df.index[-1]
        pred_dates = []
        for d in range(1, days + 1):
            next_date = last_date + timedelta(days=d)
            while next_date.weekday() >= 5:
                next_date += timedelta(days=1)
            pred_dates.append(next_date.strftime('%Y-%m-%d'))

        expected_return = (median_path[-1] - current_price) / current_price * 100
        vol_annual = sigma * np.sqrt(252) * 100

        if current_price > ema20 > sma50 > sma200:
            trend = "Strong Uptrend"
        elif current_price > ema20 > sma50:
            trend = "Uptrend"
        elif current_price < ema20 < sma50 < sma200:
            trend = "Strong Downtrend"
        elif current_price < ema20 < sma50:
            trend = "Downtrend"
        else:
            trend = "Sideways / Mixed"

        predictions = []
        for i in range(days):
            predictions.append(PredictionPoint(
                date=pred_dates[i],
                price=round(float(median_path[i]), 2),
                lower=round(float(lower_5[i]), 2),
                upper=round(float(upper_95[i]), 2)
            ))

        return PredictionResponse(
            ticker=ticker,
            current_price=round(current_price, 2),
            predictions=predictions,
            expected_return_pct=round(expected_return, 2),
            volatility_annualized=round(vol_annual, 2),
            trend=trend,
            method="Monte Carlo (GBM) with trend adjustment, 90% CI",
            generated_at=datetime.now(eastern).isoformat()
        )
    except Exception as e:
        print(f"Prediction error for {ticker}: {e}")
        return None


@app.get("/api/prediction/{ticker}", response_model=PredictionResponse)
def get_prediction(ticker: str, days: int = Query(21, ge=5, le=63)):
    """Get next-month price prediction with confidence intervals"""
    result = generate_prediction(ticker.upper(), days)
    if not result:
        raise HTTPException(status_code=404, detail=f"Could not generate prediction for {ticker}")
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)