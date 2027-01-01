from datetime import date

import pandas as pd
import pytest
import requests

import data_manager as dm
from conftest import make_bars


class Response:
    status_code = 200

    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


@pytest.fixture
def manager(monkeypatch):
    for name in ('FINNHUB_KEY', 'FMP_KEY', 'ALPHA_VANTAGE_KEY'):
        monkeypatch.setenv(name, 'secret')
    return dm.DataManager()


def fail(*args, **kwargs):
    raise RuntimeError('down')


def serve(monkeypatch, routes):
    def get(url, params, timeout):
        for part, data in routes.items():
            if part in url or part == params.get('function'):
                return Response(data)
        raise requests.ConnectionError('refused')
    monkeypatch.setattr(dm.requests, 'get', get)


def test_without_keys_only_yahoo_is_used():
    assert [p.name for p in dm.DataManager().quote_providers] == ['Yahoo Finance']


def test_history_falls_back_to_fmp(manager, monkeypatch):
    monkeypatch.setattr(dm.YahooProvider, 'get_history', fail)
    bars = make_bars(300).tz_localize(None)
    rows = [{'symbol': 'X', 'date': str(d.date()), **{c.lower(): v for c, v in r.items()}}
            for d, r in bars[::-1].iterrows()]
    serve(monkeypatch, {'historical-price-eod': rows})
    df = manager.get_history('X')
    assert df.attrs['source'] == 'Financial Modeling Prep' and len(df) == 300
    assert df.index.is_monotonic_increasing and list(df.columns) == dm.OHLCV


def test_short_history_is_used_only_as_a_last_resort(manager, monkeypatch):
    monkeypatch.setattr(dm.YahooProvider, 'get_history', lambda *a: make_bars(30))
    series = {str(d.date()): {'1. open': '1', '2. high': '2', '3. low': '1', '4. close': '1.5', '5. volume': '9'}
              for d in pd.bdate_range(end=date.today(), periods=100)}
    serve(monkeypatch, {'historical-price-eod': [], 'TIME_SERIES_DAILY': {'Time Series (Daily)': series}})
    df = manager.get_history('X')
    assert df.attrs['source'] == 'Alpha Vantage' and len(df) == 100


def test_quote_order_and_rate_limit(manager, monkeypatch):
    serve(monkeypatch, {'finnhub.io': {'c': 10.5, 'd': 0.5, 'dp': 5.0}})
    assert manager.get_quote('X') == {'price': 10.5, 'change': 0.5, 'change_pct': 5.0, 'provider': 'Finnhub'}

    monkeypatch.setattr(dm.YahooProvider, 'get_quote', fail)
    serve(monkeypatch, {'finnhub.io': {'c': 0}, 'GLOBAL_QUOTE': {'Information': 'limit'}})
    with pytest.raises(dm.ProviderError):
        manager.get_quote('X')


def test_news_and_fundamentals(manager, monkeypatch):
    serve(monkeypatch, {
        'company-news': [{'headline': 'H', 'source': 'S', 'url': 'U', 'datetime': 1798675200}],
        'stable/profile': [{'companyName': 'X Inc', 'marketCap': 5}],
        'ratios-ttm': [{'priceToEarningsRatioTTM': 20}],
    })
    assert manager.get_news('X') == [{'headline': 'H', 'source': 'S', 'url': 'U', 'published': '2026-12-31'}]
    facts = manager.get_fundamentals('X')
    assert facts == {'name': 'X Inc', 'market_cap': 5, 'pe_ratio': 20, 'provider': 'Financial Modeling Prep'}


def test_missing_news_is_empty_not_an_error(manager, monkeypatch):
    monkeypatch.setattr(dm.YahooProvider, 'get_news', fail)
    serve(monkeypatch, {})
    assert manager.get_news('X') == []


def test_errors_never_contain_the_key(monkeypatch):
    def get(url, params, timeout):
        raise requests.ConnectionError(f"failed: {url}?token={params['token']}")
    monkeypatch.setattr(dm.requests, 'get', get)
    with pytest.raises(dm.ProviderError) as e:
        dm.FinnhubProvider('secret').get_quote('X')
    assert 'secret' not in str(e.value) and e.value.__suppress_context__
