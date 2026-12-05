\---

name: yahoo-trader

description: Autonomous agentic stock-research workflow that pulls Yahoo Finance data, writes and executes Python quantitative scripts, spawns parallel research subagents, and logs verified buy/sell timing signals.

\---



\## Autonomous Agent Execution Loop

When triggered, operate as an autonomous multi-step agent. Complete ALL phases before responding to the user:



\### Phase 1: Task Planning \& Market Clock Check

1\. Use `todowrite` to create a step-by-step execution checklist for the requested tickers (default: `AAPL, MSFT, NVDA, AMZN, GOOGL, META, TSLA`).

2\. Run a quick Python check to verify the current US Eastern time (`America/New\_York`), whether the NYSE/NASDAQ is currently open, pre-market, after-hours, or closed for the weekend, and the exact timestamp of the latest price bar.



\### Phase 2: Parallel Data \& News Gathering

1\. Use `yahoo-finance` MCP tools to pull live quotes, recent news headlines, earnings calendar dates, and analyst consensus targets.

2\. If analyzing 3 or more tickers, spawn parallel `task` subagents (`explore` / `general`) to gather news catalysts and earnings dates concurrently so context stays clean.



\### Phase 3: Autonomous Quantitative Script Execution

1\. Write or update a Python script (`analyze\_market.py`) in the workspace using `yfinance` and `pandas` to fetch 1 year of daily bars plus intraday bars (15m/1h) and compute:

&#x20;  - \*\*Trend Alignment:\*\* Price vs. 20 EMA, 50 SMA, and 200 SMA

&#x20;  - \*\*Momentum \& Timing:\*\* 14-day RSI, MACD (12, 26, 9) histogram slope, and Bollinger Band position

&#x20;  - \*\*Volume \& Volatility:\*\* Relative Volume (RVOL vs. 20-day average) and 14-day ATR

&#x20;  - \*\*90-Day Backtest Check:\*\* Calculate the historical win rate of this exact signal setup over the past 90 days on each ticker so recommendations are backed by recent performance.

2\. Execute `python analyze\_market.py` via `bash`. If any error or missing package occurs, install/fix it automatically and re-run until clean output is produced.



\### Phase 4: Self-Critique \& Persistent Memory Logging

1\. Review your own output for contradictions (e.g., recommending a buy right before an earnings report today or on weak volume) and filter out low-probability setups.

2\. Append every high-conviction `BUY`, `SELL`, or `WATCH` signal (with timestamp, price, entry zone, stop-loss, target, and rationale) into `signals\_log.csv` in the workspace so future runs can track past accuracy.

3\. Present a concise executive summary table and the top actionable setup to the user.



