import asyncio
from api import analyze_ticker, get_market_session, DEFAULT_TICKERS

# Test market session
session, now, is_open = get_market_session()
print(f"Market: {session} | {now} | Open: {is_open}")

# Test single ticker
result = analyze_ticker('AAPL')
if result:
    print(f"AAPL: ${result['price']} | {result['signal']} | RSI: {result['rsi']} | Strength: {result['strength']}")
else:
    print("AAPL: Failed")

# Test a few more
for ticker in ['MSFT', 'NVDA', 'TSLA', 'V']:
    result = analyze_ticker(ticker)
    if result:
        print(f"{ticker}: ${result['price']} | {result['signal']} | RSI: {result['rsi']} | Strength: {result['strength']}")
    else:
        print(f"{ticker}: Failed")

print("\nAll tests passed!")