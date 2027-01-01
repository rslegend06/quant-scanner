import pandas as pd
import pytest

import scanner_core as core
from conftest import make_bars


def row(close=100, ema=90, sma50=90, sma200=90, rsi=50, hist=0.0, slope=0.0, bb=0.5, rvol=1.0):
    return pd.Series({'Close': close, 'EMA_20': ema, 'SMA_50': sma50, 'SMA_200': sma200, 'RSI_14': rsi,
                      'MACD_Hist_Pct': hist, 'MACD_Slope_Pct': slope, 'BB_Position': bb, 'RVOL': rvol})


def test_watchlist_has_48_unique_tickers():
    assert len(core.DEFAULT_TICKERS) == len(set(core.DEFAULT_TICKERS)) == 48


def test_below_all_averages_is_never_buy():
    assert core.generate_signal(row()) == 'BUY'
    # The other five BUY conditions still pass here; the old rules called this a BUY.
    assert core.generate_signal(row(ema=110, sma50=110, sma200=110)) == 'WATCH'


def test_signals_do_not_depend_on_share_price():
    bars = make_bars()
    scaled = bars.copy()
    scaled[['Open', 'High', 'Low', 'Close']] *= 50
    a, b = core.compute_indicators(bars), core.compute_indicators(scaled)
    assert [core.generate_signal(a.iloc[i]) for i in range(200, 500)] == \
           [core.generate_signal(b.iloc[i]) for i in range(200, 500)]


def trade(rows):
    """Entry at 100 with ATR 2, so a SELL has its stop at 104 and its target at 94."""
    df = pd.DataFrame([(100, 100, 100, 100)] + rows, columns=['Open', 'High', 'Low', 'Close'])
    df['ATR_14'] = 2.0
    return df


FLAT = (100, 101, 99, 100)


def test_sell_profits_when_price_falls():
    df = trade([FLAT] * 4 + [(97, 97, 95, 95)])
    assert core._trade_return(df, 0, 'SELL', 'fixed') == pytest.approx(5)
    assert core._trade_return(df, 0, 'BUY', 'fixed') == pytest.approx(-5)


@pytest.mark.parametrize('signal, bar, expected', [
    ('BUY', (100, 107, 99, 100), 6),      # target
    ('BUY', (100, 101, 95, 100), -4),     # stop
    ('BUY', (100, 107, 95, 100), -4),     # both touched: assume the stop
    ('BUY', (90, 91, 89, 90), -10),       # gap through the stop fills at the open
    ('SELL', (100, 101, 93, 100), 6),
    ('SELL', (100, 105, 99, 100), -4),
])
def test_stop_target_exit(signal, bar, expected):
    df = trade([FLAT, bar, FLAT, FLAT, FLAT])
    assert core._trade_return(df, 0, signal, 'stop_target') == pytest.approx(expected)


def test_backtest_counts_every_bar_once_and_needs_history():
    bt = core.backtest_90_day(make_bars())
    window = core.compute_indicators(make_bars())
    window = window[window.index >= window.index[-1] - pd.Timedelta(days=120)]
    assert sum(s['count'] for s in bt.values()) == len(window) - 5
    assert core.backtest_90_day(make_bars(150)) is None
    with pytest.raises(ValueError):
        core.backtest_90_day(make_bars(), 'bogus')


def test_short_history_still_analyzes(fake_data, monkeypatch):
    def short(symbol, period='2y'):
        df = make_bars(100)
        df.attrs['source'] = 'Short'
        return df
    monkeypatch.setattr(fake_data, 'get_history', short)
    r = core.analyze_ticker('ABC')
    assert r['backtest'] is None and r['above_sma200'] is False and r['data_source'] == 'Short'


def test_scan_logs_and_reads_back(fake_data):
    results = core.run_scan(['AAA', 'NOPE', 'BBB'])
    assert [r['ticker'] for r in results] == ['AAA', 'BBB']
    core.run_scan(['CCC'])
    log = core.load_signal_log()
    assert set(log['ticker']) == {'AAA', 'BBB', 'CCC'}


def test_log_reads_old_timestamp_format():
    with open(core.LOG_FILE, 'w') as f:
        f.write('timestamp,ticker\n2026-01-05 10:00:00 EST,OLD\n2026-07-06 10:00:00 -0400,NEW\n')
    log = core.load_signal_log()
    assert list(log['ticker']) == ['NEW', 'OLD']
    assert log['timestamp'].iloc[1] == pd.Timestamp('2026-01-05 15:00', tz='UTC')
