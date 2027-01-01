import logging
import re
from datetime import datetime, timedelta
from typing import List, Literal, Optional

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import ai_analyst
from data_manager import ProviderError
from scanner_core import (
    DEFAULT_TICKERS, analyze_ticker, eastern, get_market_session, get_price_history,
    load_signal_log, run_scan
)

logger = logging.getLogger(__name__)

app = FastAPI(title="Quant Stock Scanner API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

ExitMode = Literal['fixed', 'stop_target']
TICKER_PATTERN = re.compile(r'[A-Z0-9.^=-]{1,12}')


def clean_ticker(ticker: str) -> str:
    ticker = ticker.strip().upper()
    if not TICKER_PATTERN.fullmatch(ticker):
        raise HTTPException(status_code=400, detail="Invalid ticker")
    return ticker


class ScanResult(BaseModel):
    ticker: str
    price: float
    signal: str
    rsi: float
    macd_hist: float
    macd_slope: float
    macd_hist_pct: float
    macd_slope_pct: float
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
    exit_mode: str
    data_source: str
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


@app.get("/api/health")
def health_check():
    return {"status": "ok", "timestamp": datetime.now(eastern).isoformat()}


@app.get("/api/market-status", response_model=MarketStatus)
def market_status():
    session, now, is_open = get_market_session()
    return MarketStatus(session=session, timestamp=now.isoformat(), is_open=is_open)


@app.get("/api/scan", response_model=List[ScanResult])
def scan_market(
    tickers: Optional[str] = Query(None, description="Comma-separated tickers"),
    exit_mode: ExitMode = 'fixed',
):
    """Scan the watchlist plus any extra tickers, and append the signals to the log."""
    custom = [clean_ticker(t) for t in (tickers or '').split(',') if t.strip()]
    results = run_scan(list(dict.fromkeys(DEFAULT_TICKERS + custom)), exit_mode)
    return sorted(results, key=lambda r: r['strength'], reverse=True)


@app.get("/api/ticker/{ticker}", response_model=ScanResult)
def get_ticker_data(ticker: str, exit_mode: ExitMode = 'fixed'):
    result = analyze_ticker(clean_ticker(ticker), exit_mode)
    if not result:
        raise HTTPException(status_code=404, detail=f"Ticker {ticker} not found")
    return result


def _series(column: pd.Series, digits: int) -> list:
    """JSON-safe values. Gaps stay null so charts leave them blank instead of drawing zeros."""
    return [None if pd.isna(v) else round(float(v), digits) for v in column]


@app.get("/api/ticker/{ticker}/chart")
def get_ticker_chart(ticker: str, days: int = Query(120, ge=5, le=504)):
    try:
        full = get_price_history(clean_ticker(ticker))
    except ProviderError:
        raise HTTPException(status_code=404, detail="No data")
    df = full.tail(days)
    columns = {
        "open": ('Open', 2), "high": ('High', 2), "low": ('Low', 2), "close": ('Close', 2),
        "volume": ('Volume', 0), "ema20": ('EMA_20', 2), "sma20": ('SMA_20', 2),
        "sma50": ('SMA_50', 2), "sma200": ('SMA_200', 2), "bb_upper": ('BB_Upper', 2),
        "bb_lower": ('BB_Lower', 2), "rsi": ('RSI_14', 1), "macd": ('MACD', 3),
        "macd_signal": ('MACD_Signal', 3), "macd_hist": ('MACD_Hist', 3),
    }
    return {
        "dates": [d.strftime('%Y-%m-%d') for d in df.index],
        **{name: _series(df[col], digits) for name, (col, digits) in columns.items()},
        "data_source": full.attrs['source'],
    }


@app.get("/api/analyst/{ticker}", response_model=ai_analyst.AnalystReport)
def analyst_view(ticker: str):
    """AI verdict, bullish thesis, key risks and catalysts. Falls back to the scanner's rules."""
    result = analyze_ticker(clean_ticker(ticker))
    if not result:
        raise HTTPException(status_code=404, detail=f"Ticker {ticker} not found")
    return ai_analyst.analyze(result)


@app.get("/api/signal-history", response_model=List[SignalLogEntry])
def signal_history(ticker: Optional[str] = None, signal: Optional[str] = None, limit: int = 100):
    df = load_signal_log()
    if df.empty:
        return []
    if ticker:
        df = df[df['ticker'] == ticker.upper()]
    if signal:
        df = df[df['signal'] == signal.upper()]
    df = df.head(limit).assign(timestamp=lambda d: d['timestamp'].map(lambda t: t.isoformat()))
    return df[list(SignalLogEntry.model_fields)].fillna(0).to_dict('records')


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
        df = get_price_history(ticker).tail(252)
        if len(df) < 60:
            return None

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
        logger.warning('Prediction failed for %s: %s', ticker, e)
        return None


@app.get("/api/prediction/{ticker}", response_model=PredictionResponse)
def get_prediction(ticker: str, days: int = Query(21, ge=5, le=63)):
    """Get next-month price prediction with confidence intervals"""
    result = generate_prediction(clean_ticker(ticker), days)
    if not result:
        raise HTTPException(status_code=404, detail=f"Could not generate prediction for {ticker}")
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
