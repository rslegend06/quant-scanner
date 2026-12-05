# Quant Stock Scanner

Autonomous equity screener scanning 15+ large caps via Yahoo Finance. Computes 12+ indicators (EMA/SMA, RSI, MACD, BB, RVOL, ATR), applies deterministic BUY/SELL/WATCH rules with ATR-based entry/stop/target (1.5:1 R:R), and validates every signal with a 90-day walk-forward backtest (win rate, avg return). Logs all scans to CSV for longitudinal auditing. Dark-mode Streamlit dashboard: ranked overview table, interactive Plotly charts (candles + indicators), filterable signal history with per-ticker timelines. One-click rescan, custom tickers, market-session banner. Deploys via Docker (Railway/Render/Streamlit Cloud). Transparent, rules-based, no black boxes.

## Quick Start

```bash
pip install -r requirements.txt
streamlit run app.py
```

Open http://localhost:8501

## Features

- **15 default tickers**: AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA, AVGO, AMD, NFLX, JPM, V, UNH, XOM, COST
- **12+ technical indicators**: EMA(20), SMA(50/200), RSI(14), MACD(12/26/9), Bollinger Bands, RVOL(20), ATR(14)
- **Rule-based signals**: BUY (≥4/6 conditions), SELL (≥3/5), WATCH (otherwise)
- **Risk management**: ATR-based stops (2×) and targets (3×), fixed 1.5:1 R:R
- **90-day walk-forward backtest**: Win rate, avg/median return, signal count per regime
- **Signal persistence**: Every run appends to `signals_log.csv`
- **Streamlit dashboard**: Overview table, interactive charts, signal history with filters

## Deploy

**Railway/Render**: Connect repo — auto-detects `Dockerfile`

**Streamlit Cloud**: share.streamlit.io → deploy from GitHub

## Project Structure

```
analyze_market.py   # Core scanning engine
app.py              # Streamlit dashboard
signals_log.csv     # Historical signal log (auto-generated)
requirements.txt    # Python dependencies
Dockerfile          # Container deployment
render.yaml         # Render.com config
```