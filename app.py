import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime
import pytz
import time
import json

from analyze_market import (
    DEFAULT_TICKERS, get_market_session, analyze_ticker, run_scan,
    log_signals, compute_indicators, generate_signal, backtest_90_day
)

st.set_page_config(
    page_title="Quant Stock Scanner",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .main { background-color: #0e1117; color: #fafafa; }
    .stApp { background-color: #0e1117; }
    .market-banner { padding: 1rem; border-radius: 8px; margin-bottom: 1rem; text-align: center; font-weight: 600; font-size: 1.1rem; }
    .market-open { background: linear-gradient(90deg, #0d4d1a, #1a7a2e); color: #a8e6b3; border: 1px solid #2e8b40; }
    .market-pre { background: linear-gradient(90deg, #4d3a0d, #7a5c1a); color: #ffe08a; border: 1px solid #b8860b; }
    .market-after { background: linear-gradient(90deg, #4d2e0d, #7a4a1a); color: #ffcc8a; border: 1px solid #cd853f; }
    .market-closed { background: linear-gradient(90deg, #4d0d0d, #7a1a1a); color: #ff8a8a; border: 1px solid #b22222; }
    .signal-buy { background-color: #0d4d1a; color: #a8e6b3; padding: 0.25rem 0.75rem; border-radius: 4px; font-weight: 600; }
    .signal-sell { background-color: #4d0d0d; color: #ff8a8a; padding: 0.25rem 0.75rem; border-radius: 4px; font-weight: 600; }
    .signal-watch { background-color: #4d3a0d; color: #ffe08a; padding: 0.25rem 0.75rem; border-radius: 4px; font-weight: 600; }
    .metric-card { background-color: #1a1f2e; padding: 1rem; border-radius: 8px; border: 1px solid #2d3748; }
    .stDataFrame { background-color: #0e1117; }
    div[data-testid="stHorizontalBlock"] > div { background-color: #1a1f2e; padding: 1rem; border-radius: 8px; border: 1px solid #2d3748; }
</style>
""", unsafe_allow_html=True)

@st.cache_data(ttl=60)
def get_market_status():
    return get_market_session()

@st.cache_data(ttl=300)
def run_full_scan(tickers_tuple):
    tickers = list(tickers_tuple)
    return run_scan(tickers)

@st.cache_data(ttl=300)
def get_ticker_data(ticker):
    return analyze_ticker(ticker)

@st.cache_data(ttl=60)
def load_signal_log():
    try:
        df = pd.read_csv('signals_log.csv')
        df['timestamp'] = pd.to_datetime(df['timestamp'], format='mixed')
        return df.sort_values('timestamp', ascending=False)
    except (FileNotFoundError, pd.errors.EmptyDataError):
        return pd.DataFrame()

def render_market_banner():
    session, now = get_market_status()
    session_class = {
        'REGULAR HOURS': 'market-open',
        'PRE-MARKET': 'market-pre',
        'AFTER-HOURS': 'market-after',
    }.get(session, 'market-closed')

    st.markdown(f"""
    <div class="market-banner {session_class}">
        🕐 {now.strftime('%A, %B %d, %Y %H:%M:%S %Z')} | Market: {session}
    </div>
    """, unsafe_allow_html=True)

def render_overview_table(results):
    if not results:
        st.warning("No scan results available. Click 'Run Fresh Market Scan' to analyze.")
        return

    rows = []
    for r in results:
        bt = r['backtest']
        buy_wr = bt['BUY']['win_rate'] if bt else 0
        sell_wr = bt['SELL']['win_rate'] if bt else 0

        trend_icons = ""
        trend_icons += "🟢" if r['above_ema20'] else "🔴"
        trend_icons += "🟢" if r['above_sma50'] else "🔴"
        trend_icons += "🟢" if r['above_sma200'] else "🔴"

        signal_class = f"signal-{r['signal'].lower()}"

        rows.append({
            'Ticker': r['ticker'],
            'Price': f"${r['price']:.2f}",
            'Signal': f'<span class="{signal_class}">{r["signal"]}</span>',
            'Strength': r.get('strength', 0),
            'RSI': f"{r['rsi']:.1f}",
            'MACD Hist': f"{r['macd_hist']:.3f}",
            'BB Pos': f"{r['bb_position']:.2f}",
            'RVOL': f"{r['rvol']:.2f}x",
            'Trend': f"{r['trend_score']}/3 {trend_icons}",
            '90d BUY WR': f"{buy_wr:.0f}%" if bt else "N/A",
            '90d SELL WR': f"{sell_wr:.0f}%" if bt else "N/A",
            'Entry': f"${r['entry']:.2f}",
            'Stop': f"${r['stop']:.2f}",
            'Target': f"${r['target']:.2f}",
            'R:R': f"1:{r['rr_ratio']:.2f}" if r['rr_ratio'] > 0 else "N/A"
        })

    df = pd.DataFrame(rows)
    df = df.sort_values('Strength', ascending=False)

    st.dataframe(
        df.style.format({'Strength': '{:.0f}'}).background_gradient(
            subset=['Strength'], cmap='RdYlGn'
        ),
        use_container_width=True,
        hide_index=True,
        column_config={
            "Signal": st.column_config.TextColumn("Signal"),
            "Strength": st.column_config.ProgressColumn("Strength", min_value=0, max_value=100, format="%d"),
        }
    )

def render_chart_tab(ticker, results):
    result = next((r for r in results if r['ticker'] == ticker), None)
    if not result or 'df_daily' not in result:
        st.error(f"No chart data available for {ticker}")
        return

    df = result['df_daily'].copy()
    df = df.tail(120)

    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.6, 0.2, 0.2],
        subplot_titles=(f"{ticker} - Price & Moving Averages", "RSI (14)", "MACD (12, 26, 9)")
    )

    fig.add_trace(go.Candlestick(
        x=df.index, open=df['Open'], high=df['High'],
        low=df['Low'], close=df['Close'],
        name='Price', increasing_line_color='#26a69a', decreasing_line_color='#ef5350'
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=df.index, y=df['EMA_20'], name='EMA 20',
        line=dict(color='#ff9800', width=1.5)
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=df.index, y=df['SMA_50'], name='SMA 50',
        line=dict(color='#2196f3', width=1.5)
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=df.index, y=df['SMA_200'], name='SMA 200',
        line=dict(color='#9c27b0', width=1.5)
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=df.index, y=df['RSI_14'], name='RSI 14',
        line=dict(color='#ff9800', width=1.5)
    ), row=2, col=1)

    fig.add_hline(y=70, line_dash="dash", line_color="#ef5350", row=2, col=1)
    fig.add_hline(y=30, line_dash="dash", line_color="#26a69a", row=2, col=1)
    fig.add_hline(y=50, line_dash="dot", line_color="#666", row=2, col=1)

    fig.add_trace(go.Bar(
        x=df.index, y=df['MACD_Hist'], name='MACD Hist',
        marker_color=np.where(df['MACD_Hist'] >= 0, '#26a69a', '#ef5350')
    ), row=3, col=1)

    fig.add_trace(go.Scatter(
        x=df.index, y=df['MACD'], name='MACD',
        line=dict(color='#2196f3', width=1.5)
    ), row=3, col=1)

    fig.add_trace(go.Scatter(
        x=df.index, y=df['MACD_Signal'], name='Signal',
        line=dict(color='#ff9800', width=1)
    ), row=3, col=1)

    fig.update_layout(
        template='plotly_dark',
        height=800,
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis_rangeslider_visible=False,
        margin=dict(l=50, r=50, t=60, b=50),
        plot_bgcolor='#0e1117',
        paper_bgcolor='#0e1117',
        font=dict(color='#fafafa')
    )

    fig.update_yaxes(title_text="Price ($)", row=1, col=1)
    fig.update_yaxes(title_text="RSI", row=2, col=1, range=[0, 100])
    fig.update_yaxes(title_text="MACD", row=3, col=1)

    st.plotly_chart(fig, use_container_width=True)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Current Price", f"${result['price']:.2f}")
    with col2:
        st.metric("RSI (14)", f"{result['rsi']:.1f}")
    with col3:
        st.metric("MACD Hist", f"{result['macd_hist']:.3f}")
    with col4:
        st.metric("RVOL", f"{result['rvol']:.2f}x")

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Signal", result['signal'])
    with col2:
        st.metric("Entry", f"${result['entry']:.2f}")
    with col3:
        st.metric("Stop Loss", f"${result['stop']:.2f}")
    with col4:
        st.metric("Target", f"${result['target']:.2f}")

    bt = result['backtest']
    if bt:
        st.markdown("### 90-Day Backtest Performance")
        bc1, bc2, bc3, bc4 = st.columns(4)
        with bc1:
            st.metric("BUY Win Rate", f"{bt['BUY']['win_rate']:.0f}%", f"{bt['BUY']['count']} signals")
        with bc2:
            st.metric("BUY Avg Return", f"{bt['BUY']['avg_return']:.2f}%")
        with bc3:
            st.metric("SELL Win Rate", f"{bt['SELL']['win_rate']:.0f}%", f"{bt['SELL']['count']} signals")
        with bc4:
            st.metric("SELL Avg Return", f"{bt['SELL']['avg_return']:.2f}%")

def render_signal_history():
    df = load_signal_log()
    if df.empty:
        st.info("No signal history yet. Run a scan to generate signals.")
        return

    st.markdown(f"### Signal Log ({len(df)} total entries)")

    col1, col2 = st.columns([3, 1])
    with col2:
        tickers = ['All'] + sorted(df['ticker'].unique().tolist())
        selected_ticker = st.selectbox("Filter by Ticker", tickers)
        signals = ['All'] + sorted(df['signal'].unique().tolist())
        selected_signal = st.selectbox("Filter by Signal", signals)

    filtered = df.copy()
    if selected_ticker != 'All':
        filtered = filtered[filtered['ticker'] == selected_ticker]
    if selected_signal != 'All':
        filtered = filtered[filtered['signal'] == selected_signal]

    display_df = filtered[['timestamp', 'ticker', 'price', 'signal', 'rsi', 'trend_score',
                           'entry', 'stop', 'target', 'rr_ratio',
                           'backtest_buy_wr', 'backtest_buy_count', 'backtest_buy_avg_ret']].copy()
    display_df['timestamp'] = display_df['timestamp'].dt.strftime('%Y-%m-%d %H:%M')

    st.dataframe(
        display_df.style.format({
            'price': '${:.2f}',
            'entry': '${:.2f}',
            'stop': '${:.2f}',
            'target': '${:.2f}',
            'rr_ratio': '{:.2f}',
            'backtest_buy_wr': '{:.0f}%',
            'backtest_buy_avg_ret': '{:.2f}%'
        }).background_gradient(subset=['backtest_buy_wr'], cmap='RdYlGn'),
        use_container_width=True,
        hide_index=True
    )

    if selected_ticker != 'All':
        ticker_df = df[df['ticker'] == selected_ticker].copy()
        if len(ticker_df) > 1:
            ticker_df = ticker_df.sort_values('timestamp')
            fig = go.Figure()
            fig.add_trace(go.Scatter(
                x=ticker_df['timestamp'], y=ticker_df['price'],
                mode='lines+markers', name='Price',
                line=dict(color='#2196f3', width=2),
                marker=dict(size=8,
                    color=['#26a69a' if s == 'BUY' else '#ef5350' if s == 'SELL' else '#ff9800'
                           for s in ticker_df['signal']])
            ))
            fig.update_layout(
                template='plotly_dark', height=300,
                title=f"{selected_ticker} - Signal History",
                plot_bgcolor='#0e1117', paper_bgcolor='#0e1117'
            )
            st.plotly_chart(fig, use_container_width=True)

def main():
    render_market_banner()

    with st.sidebar:
        st.markdown("## ⚙️ Controls")

        if st.button("🔄 Run Fresh Market Scan", type="primary", use_container_width=True):
            st.cache_data.clear()
            st.rerun()

        st.markdown("---")
        st.markdown("### Custom Tickers")
        custom_input = st.text_input(
            "Add tickers (comma-separated)",
            placeholder="e.g., SPY, QQQ, IWM",
            help="Enter additional tickers to scan alongside the default 15"
        )

        custom_tickers = []
        if custom_input:
            custom_tickers = [t.strip().upper() for t in custom_input.split(',') if t.strip()]

        all_tickers = DEFAULT_TICKERS + custom_tickers
        all_tickers = list(dict.fromkeys(all_tickers))

        st.markdown(f"**Scanning {len(all_tickers)} tickers:**")
        st.caption(", ".join(all_tickers))

        st.markdown("---")
        st.markdown("### Signal Legend")
        st.markdown("""
        - **BUY** 🟢: Trend aligned, momentum positive, volume confirmed
        - **SELL** 🔴: Trend broken, overbought, momentum negative
        - **WATCH** 🟡: Mixed signals, wait for clearer setup
        """)

    with st.spinner("Running market scan..."):
        results = run_full_scan(tuple(all_tickers))

    for r in results:
        r['strength'] = r.get('strength', 0)
        bt = r['backtest']
        buy_wr = bt['BUY']['win_rate'] if bt else 0
        trend = r['trend_score']
        rsi = r['rsi']
        strength = 0
        if r['signal'] == 'BUY':
            strength += 30
        elif r['signal'] == 'SELL':
            strength += 20
        strength += trend * 10
        strength += min(buy_wr / 2, 25)
        if 40 <= rsi <= 60:
            strength += 10
        elif 30 <= rsi <= 70:
            strength += 5
        r['strength'] = min(strength, 100)

    tab1, tab2, tab3 = st.tabs(["📊 Overview", "📈 Charts", "📜 Signal History"])

    with tab1:
        st.markdown("### Market Overview — Ranked by Signal Strength")
        render_overview_table(results)

        st.markdown("---")
        col1, col2, col3, col4 = st.columns(4)
        buy_count = sum(1 for r in results if r['signal'] == 'BUY')
        sell_count = sum(1 for r in results if r['signal'] == 'SELL')
        watch_count = sum(1 for r in results if r['signal'] == 'WATCH')
        avg_strength = np.mean([r['strength'] for r in results]) if results else 0

        with col1:
            st.metric("BUY Signals", buy_count, delta=f"{buy_count/len(results)*100:.0f}%" if results else None)
        with col2:
            st.metric("SELL Signals", sell_count, delta=f"{sell_count/len(results)*100:.0f}%" if results else None)
        with col3:
            st.metric("WATCH Signals", watch_count, delta=f"{watch_count/len(results)*100:.0f}%" if results else None)
        with col4:
            st.metric("Avg Strength", f"{avg_strength:.0f}/100")

    with tab2:
        st.markdown("### Interactive Technical Charts")
        ticker_options = [r['ticker'] for r in results]
        selected = st.selectbox("Select Stock", ticker_options, index=0)
        render_chart_tab(selected, results)

    with tab3:
        render_signal_history()

    st.markdown("---")
    st.caption(f"Last updated: {datetime.now(pytz.timezone('America/New_York')).strftime('%Y-%m-%d %H:%M:%S %Z')} | Data: Yahoo Finance | Not financial advice")

if __name__ == '__main__':
    main()