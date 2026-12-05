import time
from api import analyze_ticker, get_market_session, DEFAULT_TICKERS
from analyze_market import run_scan

# Test market session
session, now, is_open = get_market_session()
print(f"Market: {session} | {now} | Open: {is_open}")

# Test single ticker
result = analyze_ticker('AAPL')
if result:
    print(f"AAPL: ${result['price']} | {result['signal']} | RSI: {result['rsi']} | Strength: {result['strength']}")
else:
    print("AAPL: Failed")

# Test scan (just 3 tickers for speed)
start = time.time()
results = run_scan(['AAPL', 'MSFT', 'NVDA'])
print(f"Scan completed in {time.time()-start:.1f}s: {len(results)} results")
for r in results:
    print(f"  {r['ticker']}: ${r['price']} {r['signal']} Strength:{r['strength']}")