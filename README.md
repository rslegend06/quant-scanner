# Quant Stock Scanner

A rules-based equity screener with an optional AI analyst. It scans 48 US-listed stocks, applies deterministic BUY / SELL / WATCH rules with ATR-based entry, stop and target, checks each rule set against a recent backtest, and logs every scan to CSV. There are two front ends: a Streamlit dashboard, and a static page backed by a FastAPI service.

## Quick Start

Use Python 3.11 or 3.12. The pinned pandas and numpy versions do not support newer ones.

```bash
pip install -r requirements.txt

streamlit run app.py              # dashboard at http://localhost:8501
uvicorn api:app --port 8000       # API, used by index.html
python analyze_market.py          # scan in the terminal
python analyze_market.py AAPL MU --exit-mode stop_target
```

On Windows, in PowerShell:

```powershell
py -3.12 -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python -m streamlit run app.py
```

To use `index.html`, open it and set the API Base URL to your running API.

## Settings

Everything works without keys. Each one adds something:

| Variable | What it adds |
|---|---|
| `FINNHUB_KEY` | Finnhub quotes and news |
| `FMP_KEY` | FMP fundamentals, and backup daily prices |
| `ALPHA_VANTAGE_KEY` | Last-resort backup for prices, quotes, news and fundamentals |
| `ANTHROPIC_API_KEY` | The AI analyst. Without it the card shows a rules-based summary, labelled as such |
| `ANALYST_MODEL` | Claude model for the analyst (default `claude-opus-5-6`) |
| `ANALYST_DAILY_LIMIT` | Most AI calls per day per server process (default `100`) |
| `SIGNALS_LOG` | Path of the signal log (default `signals_log.csv`) |

Names ending in `_API_KEY`, such as `FMP_API_KEY`, also work for the data providers.

### Data fallback order

| Data | Order |
|---|---|
| Daily prices | Yahoo, FMP, Alpha Vantage |
| Quotes | Finnhub, Yahoo, Alpha Vantage |
| News | Finnhub, Yahoo, Alpha Vantage |
| Fundamentals | FMP, Yahoo, Alpha Vantage |

Free Alpha Vantage keys return only the latest 100 daily prices, not adjusted for splits. That is too short for the 200-day average and the backtest, so it is used only when nothing better answers.

## Signal rules

- **BUY**: at least 4 of 6 conditions, and the price is above at least one of EMA20, SMA50 and SMA200
- **SELL**: at least 3 of 5 conditions
- **WATCH**: everything else
- **Trade levels**: entry at the last close, stop at 2x ATR, target at 3x ATR (1.5:1)

MACD thresholds are a percentage of the share price, so a $30 stock and a $900 stock are judged alike. The exact conditions are in `evaluate_conditions` in `scanner_core.py`.

## Backtest

The rules are replayed over the last 120 calendar days. Returns are in the signal's direction, so a falling price is a win for SELL. Trades close either:

- `fixed` (default): after 5 trading days
- `stop_target`: when the stop or target is touched, or after 5 trading days. If one day touches both, the stop is assumed to come first

Costs and slippage are not included, and signals on consecutive days overlap, so treat the win rates as rough.

## AI analyst

Press **Analyze** beside a chart to get a BUY / SELL / WAIT verdict with a bullish thesis, key risks and a catalyst summary. It sends the scanner's readings, fundamentals and recent headlines to Claude. Each view is a paid API call, so it runs only on request and is cached for 30 minutes.

The API has no login. If you deploy it publicly with an Anthropic key, anyone with the URL can use up the daily limit.

## API

| Endpoint | Returns |
|---|---|
| `GET /api/scan?tickers=&exit_mode=` | Scan of the watchlist plus extra tickers. Logs the signals |
| `GET /api/ticker/{ticker}` | One stock's reading |
| `GET /api/ticker/{ticker}/chart?days=` | Prices and indicators |
| `GET /api/analyst/{ticker}` | Analyst card |
| `GET /api/prediction/{ticker}?days=` | Monte Carlo price range |
| `GET /api/signal-history` | Logged signals |

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests in `tests/` run offline. The `test_*.py` scripts in the root are older manual checks that need live data.

## Deploy

**Railway / Render**: connect the repo. The API is built from the `Dockerfile` or `render.yaml`. The signal log is lost on redeploy unless `SIGNALS_LOG` points at a persistent disk.

**Streamlit Cloud**: deploy `app.py` from GitHub.

## Project Structure

```
scanner_core.py     # Indicators, signal rules, backtest, scanning, signal log
data_manager.py     # Data providers and fallback
ai_analyst.py       # AI analyst
app.py              # Streamlit dashboard
api.py              # FastAPI service
index.html          # Static dashboard for the API
analyze_market.py   # Command-line scan
tests/              # Offline tests
```

Not financial advice.
