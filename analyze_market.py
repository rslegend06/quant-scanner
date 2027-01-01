"""Command-line market scan. The engine itself lives in scanner_core.py."""
import argparse

from scanner_core import EXIT_MODES, get_market_session, run_scan


def main():
    parser = argparse.ArgumentParser(description='Scan the market and log the signals.')
    parser.add_argument('tickers', nargs='*', help='tickers to scan (default: the full watchlist)')
    parser.add_argument('--exit-mode', choices=EXIT_MODES, default='fixed',
                        help='how backtested trades close')
    args = parser.parse_args()

    session, now, _ = get_market_session()
    print(f"Market Session: {session} | {now.strftime('%Y-%m-%d %H:%M %z')}")
    for r in run_scan([t.upper() for t in args.tickers] or None, args.exit_mode):
        print(f"{r['ticker']:6} ${r['price']:>8.2f} {r['signal']:5} RSI:{r['rsi']:>5.1f} "
              f"Trend:{r['trend_score']}/3 BUY WR:{r['backtest_buy_wr']:.0f}% "
              f"SELL WR:{r['backtest_sell_wr']:.0f}% Strength:{r['strength']}")


if __name__ == '__main__':
    main()
