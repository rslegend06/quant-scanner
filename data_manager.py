"""
Market data with automatic fallback between providers.

Yahoo Finance needs no key. The others join in when their key is set:
    FINNHUB_KEY         quotes and news
    FMP_KEY             fundamentals and daily prices
    ALPHA_VANTAGE_KEY   last-resort backup for everything

Each kind of data has its own provider order (see DataManager). If a provider fails,
is rate limited or has nothing, the next one is tried.
"""
import logging
import os
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from typing import Dict, List, Optional

import pandas as pd
import requests
import yfinance as yf

logger = logging.getLogger(__name__)

TIMEOUT = 15
OHLCV = ['Open', 'High', 'Low', 'Close', 'Volume']
MIN_FULL_HISTORY = 200  # bars needed for the 200-day average
PERIOD_DAYS = {'1mo': 31, '3mo': 92, '6mo': 183, '1y': 366, '2y': 731, '5y': 1827}


class ProviderError(Exception):
    """A provider could not answer. The message never contains the request URL, which holds the key."""


def _get_json(url: str, params: Dict):
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
    except requests.RequestException as e:
        raise ProviderError(type(e).__name__) from None
    if response.status_code != 200:
        raise ProviderError(f'HTTP {response.status_code}')
    try:
        return response.json()
    except ValueError:
        raise ProviderError('response was not JSON') from None


def _first(data: Dict, *names):
    """First value present under any of the names, as a float where possible."""
    for name in names:
        value = data.get(name)
        if value not in (None, '', 'None', '-'):
            try:
                return float(value)
            except (TypeError, ValueError):
                return value
    return None


def _clean_history(df: pd.DataFrame, period: str) -> pd.DataFrame:
    df = df[OHLCV].astype(float).dropna(subset=['Close']).sort_index()
    start = pd.Timestamp.now(tz=df.index.tz) - timedelta(days=PERIOD_DAYS[period])
    return df[df.index >= start]


class YahooProvider:
    name = 'Yahoo Finance'

    def get_history(self, symbol: str, period: str) -> pd.DataFrame:
        return yf.Ticker(symbol).history(period=period, interval='1d')

    def get_quote(self, symbol: str) -> Dict:
        info = yf.Ticker(symbol).fast_info
        price, previous = info['lastPrice'], info['previousClose']
        return {'price': price, 'change': price - previous, 'change_pct': (price / previous - 1) * 100}

    def get_news(self, symbol: str, limit: int) -> List[Dict]:
        items = []
        for item in yf.Ticker(symbol).news or []:
            content = item.get('content') or {}
            items.append({
                'headline': content.get('title'),
                'source': (content.get('provider') or {}).get('displayName'),
                'url': (content.get('canonicalUrl') or {}).get('url'),
                'published': (content.get('pubDate') or '')[:10],
            })
        return items

    def get_fundamentals(self, symbol: str) -> Dict:
        info = yf.Ticker(symbol).info
        return {
            'name': info.get('longName'),
            'sector': info.get('sector'),
            'industry': info.get('industry'),
            'market_cap': _first(info, 'marketCap'),
            'pe_ratio': _first(info, 'trailingPE'),
            'price_to_sales': _first(info, 'priceToSalesTrailing12Months'),
            'net_margin': _first(info, 'profitMargins'),
            'beta': _first(info, 'beta'),
        }


class FinnhubProvider:
    name = 'Finnhub'
    base = 'https://finnhub.io/api/v1'

    def __init__(self, key: str):
        self.key = key

    def get_quote(self, symbol: str) -> Dict:
        q = _get_json(f'{self.base}/quote', {'symbol': symbol, 'token': self.key})
        if not q.get('c'):  # unknown symbols come back as zeros
            return {}
        return {'price': q['c'], 'change': q.get('d'), 'change_pct': q.get('dp')}

    def get_news(self, symbol: str, limit: int) -> List[Dict]:
        today = date.today()
        items = _get_json(f'{self.base}/company-news', {
            'symbol': symbol, 'from': str(today - timedelta(days=14)), 'to': str(today), 'token': self.key,
        })
        return [{
            'headline': i.get('headline'),
            'source': i.get('source'),
            'url': i.get('url'),
            'published': str(datetime.fromtimestamp(i.get('datetime', 0), timezone.utc).date()),
        } for i in items]


class FMPProvider:
    name = 'Financial Modeling Prep'
    base = 'https://financialmodelingprep.com/stable'

    def __init__(self, key: str):
        self.key = key

    def _rows(self, path: str, **params) -> List[Dict]:
        data = _get_json(f'{self.base}/{path}', {**params, 'apikey': self.key})
        if not isinstance(data, list):
            raise ProviderError('unexpected response')
        return data

    def get_history(self, symbol: str, period: str) -> pd.DataFrame:
        start = date.today() - timedelta(days=PERIOD_DAYS[period])
        rows = self._rows('historical-price-eod/full', symbol=symbol, **{'from': str(start)})
        if not rows:
            return pd.DataFrame()
        df = pd.DataFrame(rows).rename(columns=str.capitalize)
        df.index = pd.to_datetime(df['Date'])
        return df

    def get_fundamentals(self, symbol: str) -> Dict:
        profile = (self._rows('profile', symbol=symbol) or [{}])[0]
        try:
            ratios = (self._rows('ratios-ttm', symbol=symbol) or [{}])[0]
        except ProviderError:  # not on every plan; the profile alone is still useful
            ratios = {}
        return {
            'name': profile.get('companyName'),
            'sector': profile.get('sector'),
            'industry': profile.get('industry'),
            'market_cap': _first(profile, 'marketCap', 'mktCap'),
            'beta': _first(profile, 'beta'),
            'pe_ratio': _first(ratios, 'priceToEarningsRatioTTM', 'peRatioTTM'),
            'price_to_sales': _first(ratios, 'priceToSalesRatioTTM'),
            'net_margin': _first(ratios, 'netProfitMarginTTM'),
            'debt_to_equity': _first(ratios, 'debtToEquityRatioTTM', 'debtEquityRatioTTM'),
        }


class AlphaVantageProvider:
    name = 'Alpha Vantage'
    base = 'https://www.alphavantage.co/query'

    def __init__(self, key: str):
        self.key = key

    def _query(self, function: str, **params) -> Dict:
        data = _get_json(self.base, {'function': function, **params, 'apikey': self.key})
        # Rate limits and premium-only features arrive as HTTP 200 with one of these keys.
        for key in ('Note', 'Information', 'Error Message'):
            if key in data:
                raise ProviderError('rate limited, premium-only or unknown symbol')
        return data

    def get_history(self, symbol: str, period: str) -> pd.DataFrame:
        # Free keys get the latest 100 bars, unadjusted for splits. That is too short for the
        # 200-day average, so DataManager only settles for it when nothing better answers.
        series = self._query('TIME_SERIES_DAILY', symbol=symbol).get('Time Series (Daily)')
        if not series:
            return pd.DataFrame()
        df = pd.DataFrame.from_dict(series, orient='index')
        df.columns = [c.split('. ')[1].capitalize() for c in df.columns]
        df.index = pd.to_datetime(df.index)
        return df

    def get_quote(self, symbol: str) -> Dict:
        q = self._query('GLOBAL_QUOTE', symbol=symbol).get('Global Quote')
        if not q:
            return {}
        return {
            'price': float(q['05. price']),
            'change': float(q['09. change']),
            'change_pct': float(q['10. change percent'].rstrip('%')),
        }

    def get_news(self, symbol: str, limit: int) -> List[Dict]:
        feed = self._query('NEWS_SENTIMENT', tickers=symbol, limit=50).get('feed', [])
        return [{
            'headline': i.get('title'),
            'source': i.get('source'),
            'url': i.get('url'),
            'published': pd.to_datetime(i['time_published']).strftime('%Y-%m-%d'),
        } for i in feed]

    def get_fundamentals(self, symbol: str) -> Dict:
        o = self._query('OVERVIEW', symbol=symbol)
        return {
            'name': o.get('Name'),
            'sector': o.get('Sector'),
            'industry': o.get('Industry'),
            'market_cap': _first(o, 'MarketCapitalization'),
            'pe_ratio': _first(o, 'PERatio'),
            'price_to_sales': _first(o, 'PriceToSalesRatioTTM'),
            'net_margin': _first(o, 'ProfitMargin'),
            'beta': _first(o, 'Beta'),
        }


def _key(name: str) -> Optional[str]:
    """Accept both FMP_KEY and FMP_API_KEY style names."""
    return os.getenv(f'{name}_KEY') or os.getenv(f'{name}_API_KEY')


class DataManager:
    def __init__(self):
        yahoo = YahooProvider()
        finnhub = FinnhubProvider(_key('FINNHUB')) if _key('FINNHUB') else None
        fmp = FMPProvider(_key('FMP')) if _key('FMP') else None
        alpha = AlphaVantageProvider(_key('ALPHA_VANTAGE')) if _key('ALPHA_VANTAGE') else None

        def order(*providers):
            return [p for p in providers if p]

        self.history_providers = order(yahoo, fmp, alpha)
        self.quote_providers = order(finnhub, yahoo, alpha)
        self.news_providers = order(finnhub, yahoo, alpha)
        self.fundamentals_providers = order(fmp, yahoo, alpha)

    @staticmethod
    def _attempts(providers, call, kind: str, symbol: str):
        """Yield (provider, answer) for each provider that answers, skipping failures."""
        for provider in providers:
            try:
                answer = call(provider)
            except Exception as e:
                logger.info('%s %s from %s failed: %s', symbol, kind, provider.name, e)
                continue
            if answer is not None and len(answer):
                yield provider, answer

    def get_history(self, symbol: str, period: str = '2y') -> pd.DataFrame:
        """Daily bars, oldest first. Takes the first full history, else the longest short one."""
        best = None
        for provider, df in self._attempts(
                self.history_providers, lambda p: _clean_history_or_empty(p, symbol, period), 'history', symbol):
            df.attrs['source'] = provider.name
            if len(df) >= MIN_FULL_HISTORY:
                return df
            if best is None or len(df) > len(best):
                best = df
        if best is None:
            raise ProviderError(f'no price history for {symbol} from any source')
        return best

    def get_quote(self, symbol: str) -> Dict:
        for provider, quote in self._attempts(
                self.quote_providers, lambda p: p.get_quote(symbol), 'quote', symbol):
            return {**quote, 'provider': provider.name}
        raise ProviderError(f'no quote for {symbol} from any source')

    def get_news(self, symbol: str, limit: int = 8) -> List[Dict]:
        """Recent headlines, or an empty list. Missing news should never stop an analysis."""
        for _, items in self._attempts(
                self.news_providers, lambda p: p.get_news(symbol, limit), 'news', symbol):
            items = [i for i in items if i['headline']]
            if items:
                return items[:limit]
        return []

    def get_fundamentals(self, symbol: str) -> Dict:
        """Company facts, or an empty dict."""
        for provider, facts in self._attempts(
                self.fundamentals_providers, lambda p: p.get_fundamentals(symbol), 'fundamentals', symbol):
            facts = {k: v for k, v in facts.items() if v is not None}
            if facts:
                return {**facts, 'provider': provider.name}
        return {}


def _clean_history_or_empty(provider, symbol: str, period: str) -> pd.DataFrame:
    df = provider.get_history(symbol, period)
    return df if df is None or df.empty else _clean_history(df, period)


@lru_cache(maxsize=1)
def get_data_manager() -> DataManager:
    return DataManager()


if __name__ == '__main__':
    manager = get_data_manager()
    history = manager.get_history('AAPL')
    print(f"{len(history)} bars from {history.attrs['source']}")
    print(history.tail())
    print(manager.get_quote('AAPL'))
