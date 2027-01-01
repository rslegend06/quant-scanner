# Top 10 Stock Data Sources for Quant-Scanner

> **What the code uses today:** Yahoo Finance, Finnhub, FMP and Alpha Vantage, in `data_manager.py`.
> The keys and fallback order are in the README. The rest of this file is background research on
> providers, and its code samples are illustrations, not the current implementation.

*Last updated: 2024-12-14*

---

## Tier 1: Primary Data Providers (Used by Quant-Scanner)

### 1. **Yahoo Finance** (Current Primary)
- **API**: `yfinance` (Python), unofficial but stable
- **Coverage**: Global equities, ETFs, crypto, forex, futures
- **History**: 20+ years daily, 730 days intraday (1m)
- **Cost**: Free (unofficial), rate-limited
- **Used by Quant-Scanner**: ✅ Primary source via `yfinance`

```python
import yfinance as yf
data = yf.Ticker("AAPL").history(period="1y", interval="1d")
```

---

### 2. **Alpha Vantage**
- **API**: REST + WebSocket, official
- **Coverage**: Global equities, FX, crypto, technical indicators
- **History**: 20+ years daily, 30 days intraday (1m/5m)
- **Cost**: Free tier (5 req/min, 500/day), Premium $49.99+/mo
- **Best for**: Technical indicators built-in (RSI, MACD, BB)

```python
import requests
url = "https://www.alphavantage.co/query"
params = {"function": "TIME_SERIES_DAILY", "symbol": "AAPL", "apikey": "YOUR_KEY"}
```

---

### 3. **Twelve Data**
- **API**: REST + WebSocket
- **Coverage**: 125,000+ symbols (stocks, ETFs, forex, crypto)
- **History**: 10+ years daily, intraday down to 1min
- **Cost**: Free 800 req/day, paid from $15/mo
- **Best for**: Global coverage, clean JSON

```python
# pip install twelvedata
from twelvedata import TDClient
td = TDClient(apikey="YOUR_KEY")
ts = td.time_series(symbol="AAPL", interval="1day", outputsize=252)
```

---

## Tier 2: Professional / Institutional

### 4. **Polygon.io**
- **API**: REST + WebSocket (sub-millisecond)
- **Coverage**: US stocks, options, forex, crypto
- **History**: Full tick-level history, 15+ years
- **Cost**: Free tier (5 req/sec), Starter $29/mo, Scale $199/mo
- **Best for**: High-frequency, options data, real-time

```python
# pip install polygon-api-client
from polygon import RESTClient
client = RESTClient("YOUR_KEY")
aggs = client.get_aggs("AAPL", 1, "day", "2023-01-01", "2024-01-01")
```

---

### 5. **IEX Cloud**
- **API**: REST + SSE
- **Coverage**: US equities, ETFs, mutual funds
- **History**: 15+ years daily, intraday
- **Cost**: Free tier (500k messages/mo), Launch $9/mo, Grow $49/mo
- **Best for**: US-focused, clean fundamentals + pricing

```python
# pip install iexfinance
from iexfinance.stocks import Stock
aapl = Stock("AAPL", token="YOUR_TOKEN")
df = aapl.get_historical_data("2023-01-01", "2024-01-01")
```

---

### 6. **Finnhub**
- **API**: REST + WebSocket
- **Coverage**: 60+ exchanges, stocks, forex, crypto
- **History**: 10+ years daily, intraday
- **Cost**: Free 60 req/min, paid from $49.95/mo
- **Best for**: Real-time, earnings, insider transactions

```python
# pip install finnhub-python
import finnhub
client = finnhub.Client(api_key="YOUR_KEY")
quote = client.quote("AAPL")
```

---

## Tier 3: Fundamental / Alternative Data

### 7. **Financial Modeling Prep (FMP)**
- **API**: REST
- **Coverage**: 80,000+ stocks, financials, ratios, valuations
- **History**: 30+ years financial statements
- **Cost**: Free 250 req/day, paid from $19.99/mo
- **Best for**: DCF, ratios, transcripts, SEC filings

```python
import requests
url = "https://financialmodelingprep.com/api/v3/income-statement/AAPL"
params = {"apikey": "YOUR_KEY", "limit": 4}
```

---

### 8. **EOD Historical Data (EODHD)**
- **API**: REST
- **Coverage**: 70+ exchanges, 150,000+ tickers
- **History**: 30+ years daily, intraday, fundamentals
- **Cost**: Free 20 req/sec (delayed), paid from $19.99/mo
- **Best for**: International coverage, splits/dividends

```python
import requests
url = "https://eodhistoricaldata.com/api/eod/AAPL.US"
params = {"api_token": "YOUR_KEY", "from": "2023-01-01", "fmt": "json"}
```

---

### 9. **Quandl (Nasdaq Data Link)**
- **API**: REST
- **Coverage**: Economic, financial, alternative data
- **History**: Decades of premium datasets
- **Cost**: Many free, premium per dataset
- **Best for**: Macro, alternative data, futures

```python
# pip install quandl
import quandl
quandl.ApiConfig.api_key = "YOUR_KEY"
data = quandl.get("WIKI/AAPL", start_date="2023-01-01")
```

---

### 10. **Yahoo Finance RapidAPI** (Official Yahoo via RapidAPI)
- **API**: REST via RapidAPI marketplace
- **Coverage**: Same as Yahoo Finance but official
- **History**: Same as Yahoo
- **Cost**: Free tier, paid from $10/mo
- **Best for**: Official SLA, no scraping concerns

```python
import requests
headers = {"X-RapidAPI-Key": "YOUR_KEY", "X-RapidAPI-Host": "yahoo-finance15.p.rapidapi.com"}
response = requests.get("https://yahoo-finance15.p.rapidapi.com/api/v1/markets/stock/quotes", params={"symbols": "AAPL"}, headers=headers)
```

---

## Comparison Matrix

| Source | Cost | Real-time | History | Global | Best For |
|--------|------|-----------|---------|--------|----------|
| **Yahoo Finance** | Free | Delayed | 20+ yr | ✅ | Primary, prototyping |
| **Alpha Vantage** | Free tier | Delayed | 20+ yr | ✅ | Built-in indicators |
| **Twelve Data** | Free tier | Real-time* | 10+ yr | ✅ | Global coverage |
| **Polygon.io** | $29+/mo | Real-time | Tick-level | US | HFT, options |
| **IEX Cloud** | $9+/mo | Near real-time | 15+ yr | US | US equities |
| **Finnhub** | Free tier | Real-time | 10+ yr | ✅ | Real-time + alt data |
| **FMP** | $20/mo | Delayed | 30+ yr | ✅ | Fundamentals |
| **EODHD** | $20/mo | Delayed | 30+ yr | ✅ | International |
| **Quandl** | Varies | Delayed | Decades | ✅ | Macro/alt data |
| **Yahoo RapidAPI** | $10/mo | Delayed | 20+ yr | ✅ | Official Yahoo |

---

## Recommended Stack for Quant-Scanner

### Current (v1)
```
Yahoo Finance (yfinance) → Technical Indicators → Signal Engine → Dashboard/API
```

### Recommended v2 (Multi-Source)
```
┌─────────────────────────────────────────────────────────────┐
│                    Data Aggregation Layer                    │
├─────────────┬─────────────┬─────────────┬───────────────────┤
│  Yahoo      │  Alpha      │  Twelve     │  FMP (Fundamentals)│
│  (Primary)  │  Vantage    │  Data       │                    │
│  (Price)    │  (Indicators)│ (Global)    │                    │
└──────┬──────┴──────┬───────┴──────┬──────┴─────────┬────────┘
       │             │             │                │
       └─────────────┴─────────────┴────────────────┘
                        ▼
            ┌───────────────────────┐
            │   Normalization &     │
            │   Quality Scoring     │
            └───────────┬───────────┘
                        ▼
            ┌───────────────────────┐
            │   Signal Engine       │
            │   (Multi-factor)      │
            └───────────┬───────────┘
                        ▼
         ┌──────────────┼──────────────┐
         ▼              ▼              ▼
      Dashboard      API             Backtest
```

---

## Implementation: Multi-Source Data Manager

Add to Quant-Scanner (`data_manager.py`):

```python
"""
Multi-source data manager for Quant-Scanner.
Supports failover, quality scoring, and source diversity.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional, Dict, List
import pandas as pd
import yfinance as yf
import requests
import os

@dataclass
class DataSource:
    name: str
    priority: int  # Lower = higher priority
    rate_limit: int  # requests per minute
    real_time: bool
    cost_tier: str  # free, paid, premium

class BaseProvider(ABC):
    @abstractmethod
    def get_history(self, symbol: str, period: str, interval: str) -> pd.DataFrame:
        pass
    
    @abstractmethod
    def get_quote(self, symbol: str) -> Dict:
        pass
    
    @property
    @abstractmethod
    def source_info(self) -> DataSource:
        pass

class YahooProvider(BaseProvider):
    def __init__(self):
        self._info = DataSource("Yahoo Finance", 1, 2000, False, "free")
    
    def get_history(self, symbol: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        ticker = yf.Ticker(symbol)
        return ticker.history(period=period, interval=interval)
    
    def get_quote(self, symbol: str) -> Dict:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        return {
            "price": info.get("currentPrice"),
            "change": info.get("regularMarketChange"),
            "volume": info.get("volume"),
            "source": "yahoo"
        }
    
    @property
    def source_info(self) -> DataSource:
        return self._info

class AlphaVantageProvider(BaseProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://www.alphavantage.co/query"
        self._info = DataSource("Alpha Vantage", 2, 5, False, "freemium")
    
    def get_history(self, symbol: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        params = {
            "function": "TIME_SERIES_DAILY_ADJUSTED",
            "symbol": symbol,
            "outputsize": "full",
            "apikey": self.api_key
        }
        response = requests.get(self.base_url, params=params)
        data = response.json()
        # Parse and return DataFrame...
        return pd.DataFrame()
    
    def get_quote(self, symbol: str) -> Dict:
        params = {"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": self.api_key}
        response = requests.get(self.base_url, params=params)
        return response.json()
    
    @property
    def source_info(self) -> DataSource:
        return self._info

class DataManager:
    """Manages multiple data sources with failover and quality scoring."""
    
    def __init__(self):
        self.providers: List[BaseProvider] = [
            YahooProvider(),
        ]
        # Add paid providers if keys available
        if os.getenv("ALPHA_VANTAGE_KEY"):
            self.providers.append(AlphaVantageProvider(os.getenv("ALPHA_VANTAGE_KEY")))
        
        # Sort by priority
        self.providers.sort(key=lambda p: p.source_info.priority)
    
    def get_history(self, symbol: str, period: str = "1y", interval: str = "1d") -> pd.DataFrame:
        """Try providers in priority order until success."""
        last_error = None
        for provider in self.providers:
            try:
                df = provider.get_history(symbol, period, interval)
                if df is not None and not df.empty:
                    df.attrs["source"] = provider.source_info.name
                    return df
            except Exception as e:
                last_error = e
                continue
        raise Exception(f"All providers failed for {symbol}: {last_error}")
    
    def get_quote(self, symbol: str) -> Dict:
        for provider in self.providers:
            try:
                quote = provider.get_quote(symbol)
                if quote:
                    quote["source"] = provider.source_info.name
                    return quote
            except Exception:
                continue
        raise Exception(f"All providers failed for {symbol}")
    
    def compare_sources(self, symbol: str) -> pd.DataFrame:
        """Get data from all sources for comparison."""
        results = {}
        for provider in self.providers:
            try:
                df = provider.get_history(symbol, "1mo", "1d")
                if not df.empty:
                    results[provider.source_info.name] = df["Close"]
            except Exception:
                pass
        return pd.DataFrame(results)

# Usage
if __name__ == "__main__":
    dm = DataManager()
    df = dm.get_history("AAPL", "1y", "1d")
    print(f"Source: {df.attrs.get('source')}")
    print(df.tail())
    
    # Compare sources
    comparison = dm.compare_sources("AAPL")
    print("\nSource Comparison:")
    print(comparison.tail())
```

---

## Environment Setup

```bash
# .env file
ALPHA_VANTAGE_KEY=your_key_here
TWELVE_DATA_KEY=your_key_here
POLYGON_KEY=your_key_here
FMP_KEY=your_key_here
FINNHUB_KEY=your_key_here
```

```bash
pip install yfinance requests pandas python-dotenv
```

---

## Sources for API Keys (Free Tiers)

| Provider | Free Tier | Signup URL |
|----------|-----------|------------|
| Alpha Vantage | 5 req/min, 500/day | https://www.alphavantage.co/support/#api-key |
| Twelve Data | 800 req/day | https://twelvedata.com/pricing |
| Polygon.io | 5 req/sec | https://polygon.io/pricing |
| IEX Cloud | 500k msgs/mo | https://iexcloud.io/pricing |
| Finnhub | 60 req/min | https://finnhub.io/register |
| FMP | 250 req/day | https://financialmodelingprep.com/developer/docs |
| EODHD | 20 req/sec | https://eodhistoricaldata.com/pricing |
| Quandl | Free datasets | https://data.nasdaq.com/ |

---

## License & Attribution

| Source | Attribution Required | Commercial Use |
|--------|---------------------|----------------|
| Yahoo Finance | No (unofficial) | ⚠️ Check ToS |
| Alpha Vantage | Yes | ✅ Paid plans |
| Twelve Data | Yes | ✅ Paid plans |
| Polygon.io | Yes | ✅ Paid plans |
| IEX Cloud | Yes | ✅ Paid plans |
| FMP | Yes | ✅ Paid plans |

---

*This document is part of Quant-Scanner. See github.com/rslegend06/quant-scanner for code.*