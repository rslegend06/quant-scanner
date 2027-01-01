import numpy as np
import pandas as pd
import pytest

import ai_analyst
import scanner_core
from data_manager import ProviderError


@pytest.fixture(autouse=True)
def isolated(monkeypatch, tmp_path):
    """No test touches the real log, real keys or the AI cache."""
    monkeypatch.setattr(scanner_core, 'LOG_FILE', str(tmp_path / 'signals_log.csv'))
    for name in ('ANTHROPIC_API_KEY', 'ANTHROPIC_AUTH_TOKEN', 'ANTHROPIC_PROFILE', 'ANALYST_MODEL',
                 'ANALYST_DAILY_LIMIT', 'FINNHUB_KEY', 'FMP_KEY', 'ALPHA_VANTAGE_KEY'):
        monkeypatch.delenv(name, raising=False)
    ai_analyst._cache.clear()
    ai_analyst._calls.update(day=None, count=0)


def make_bars(n=500, drift=0.0005, seed=1):
    rng = np.random.default_rng(seed)
    close = 100 * np.cumprod(1 + rng.normal(drift, 0.015, n))
    index = pd.bdate_range(end=pd.Timestamp.now(tz='America/New_York').normalize(), periods=n)
    return pd.DataFrame({
        'Open': close * 0.999, 'High': close * 1.01, 'Low': close * 0.99, 'Close': close,
        'Volume': rng.integers(1_000_000, 2_000_000, n).astype(float),
    }, index=index)


class FakeData:
    news = [{'headline': 'Big <b>news</b>', 'source': 'Wire', 'url': 'https://x.test', 'published': '2026-12-30'}]

    def get_history(self, symbol, period='2y'):
        if symbol == 'NOPE':
            raise ProviderError('nothing')
        df = make_bars(seed=sum(map(ord, symbol)))
        df.attrs['source'] = 'Fake'
        return df

    def get_news(self, symbol, limit=8):
        return self.news

    def get_fundamentals(self, symbol):
        return {'name': symbol}


@pytest.fixture
def fake_data(monkeypatch):
    fake = FakeData()
    monkeypatch.setattr(scanner_core, 'get_data_manager', lambda: fake)
    monkeypatch.setattr(ai_analyst, 'get_data_manager', lambda: fake)
    return fake
