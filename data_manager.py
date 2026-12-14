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
        # Parse and return DataFrame
        if "Time Series (Daily)" in data:
            df = pd.DataFrame.from_dict(data["Time Series (Daily)"], orient="index")
            df.index = pd.to_datetime(df.index)
            df.columns = [c.split(". ")[1] for c in df.columns]
            df = df.astype(float)
            return df.sort_index()
        return pd.DataFrame()
    
    def get_quote(self, symbol: str) -> Dict:
        params = {"function": "GLOBAL_QUOTE", "symbol": symbol, "apikey": self.api_key}
        response = requests.get(self.base_url, params=params)
        data = response.json()
        if "Global Quote" in data:
            q = data["Global Quote"]
            return {
                "price": float(q.get("05. price", 0)),
                "change": float(q.get("09. change", 0)),
                "volume": int(q.get("06. volume", 0)),
                "source": "alphavantage"
            }
        return {}
    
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