import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import pytz
import time
import json
import re
import textwrap

import html

import ai_analyst
import scanner_core
from scanner_core import (
    DEFAULT_TICKERS, analyze_ticker, evaluate_conditions, get_market_session, run_scan
)

st.set_page_config(
    page_title="Quant-Scanner",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ─── DESIGN SYSTEM ──────────────────────────────────────────────
st.markdown(textwrap.dedent("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">

<style>
:root {
    --bg: #0B0F14;
    --bg-secondary: #111820;
    --bg-card: #151D27;
    --bg-elevated: #1B2532;
    --border: #263445;
    --text-primary: #F1F5F9;
    --text-secondary: #94A3B8;
    --text-muted: #64748B;
    --accent-blue: #3B82F6;
    --buy: #22C55E;
    --sell: #EF4444;
    --watch: #F59E0B;
    --radius: 8px;
    --radius-lg: 12px;
    --transition: 150ms ease;
    --shadow: 0 4px 24px rgba(0,0,0,0.3);
    --shadow-sm: 0 2px 8px rgba(0,0,0,0.2);
}

* { font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif; }

html, body, .stApp, .main, [data-testid="stAppViewContainer"] {
    background: var(--bg) !important;
    color: var(--text-primary) !important;
}

.block-container {
    padding-top: 0 !important;
    padding-bottom: 2rem !important;
    max-width: 100% !important;
}

/* ─── TYPOGRAPHY ─── */
h1, h2, h3, h4, h5, h6 { font-family: 'Space Grotesk', sans-serif !important; font-weight: 600 !important; color: var(--text-primary) !important; }
h1 { font-size: 1.75rem !important; letter-spacing: -0.02em; }
h2 { font-size: 1.25rem !important; letter-spacing: -0.01em; }
h3 { font-size: 1rem !important; }

.font-mono { font-family: 'JetBrains Mono', monospace !important; font-variant-numeric: tabular-nums; }
.font-display { font-family: 'Space Grotesk', sans-serif !important; }

/* ─── TOP NAVIGATION ─── */
.qs-nav {
    position: sticky; top: 0; z-index: 100;
    background: rgba(17, 24, 32, 0.95);
    backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
    padding: 0.75rem 1.5rem;
    margin: -1rem -1.5rem 1.5rem -1.5rem;
    display: flex; align-items: center; justify-content: space-between;
    gap: 1rem; flex-wrap: wrap;
}
.qs-nav__brand {
    display: flex; align-items: center; gap: 0.75rem;
    text-decoration: none;
}
.qs-nav__brand svg { width: 28px; height: 28px; color: var(--accent-blue); flex-shrink: 0; }
.qs-nav__brand-text { display: flex; flex-direction: column; line-height: 1.1; }
.qs-nav__brand-title {
    font-family: 'Space Grotesk', sans-serif;
    font-weight: 700; font-size: 1.25rem; color: var(--text-primary);
    letter-spacing: -0.02em;
}
.qs-nav__brand-subtitle {
    font-family: 'Inter', sans-serif;
    font-weight: 400; font-size: 0.625rem; color: var(--text-muted);
    text-transform: uppercase; letter-spacing: 0.08em;
    margin-top: 1px;
}
.qs-nav__links { display: flex; gap: 0.25rem; }
.qs-nav__link {
    padding: 0.5rem 1rem; border-radius: 6px;
    font-size: 0.875rem; font-weight: 500; color: var(--text-secondary);
    text-decoration: none; transition: all var(--transition);
    background: transparent; border: none; cursor: pointer;
}
.qs-nav__link:hover { color: var(--text-primary); background: var(--bg-card); }
.qs-nav__link--active { color: var(--accent-blue); background: rgba(59,130,246,0.1); }
.qs-nav__actions { display: flex; align-items: center; gap: 0.75rem; margin-left: auto; }
.qs-nav__status { display: flex; align-items: center; gap: 0.5rem; font-size: 0.75rem; color: var(--text-muted); font-family: 'JetBrains Mono', monospace; }
.qs-nav__status-dot { width: 8px; height: 8px; border-radius: 50%; }
.qs-nav__status-dot--open { background: var(--buy); box-shadow: 0 0 8px var(--buy); }
.qs-nav__status-dot--closed { background: var(--text-muted); }

/* ─── BUTTONS ─── */
.stButton > button {
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 600 !important; font-size: 0.875rem !important;
    border-radius: 6px !important; padding: 0.625rem 1.25rem !important;
    transition: all var(--transition) !important; border: none !important;
}
.stButton > button[kind="primary"] {
    background: var(--accent-blue) !important; color: white !important;
}
.stButton > button[kind="primary"]:hover {
    background: #2563EB !important; box-shadow: 0 4px 16px rgba(59,130,246,0.3) !important;
}
.stButton > button[kind="secondary"] {
    background: var(--bg-card) !important; color: var(--text-primary) !important;
    border: 1px solid var(--border) !important;
}
.stButton > button[kind="secondary"]:hover {
    background: var(--bg-elevated) !important; border-color: var(--accent-blue) !important;
}
.stButton > button:disabled { opacity: 0.5 !important; cursor: not-allowed !important; }

/* ─── METRIC CARDS ─── */
.qs-metric-card {
    background: var(--bg-card); border: 1px solid var(--border);
    border-radius: var(--radius-lg); padding: 1.25rem;
    transition: all var(--transition);
}
.qs-metric-card:hover { border-color: var(--accent-blue); box-shadow: var(--shadow-sm); }
.qs-metric-card__icon { width: 40px; height: 40px; border-radius: 8px; display: flex; align-items: center; justify-content: center; margin-bottom: 0.75rem; }
.qs-metric-card__icon--buy { background: rgba(34,197,94,0.15); color: var(--buy); }
.qs-metric-card__icon--sell { background: rgba(239,68,68,0.15); color: var(--sell); }
.qs-metric-card__icon--watch { background: rgba(245,158,11,0.15); color: var(--watch); }
.qs-metric-card__icon--strength { background: rgba(59,130,246,0.15); color: var(--accent-blue); }
.qs-metric-card__value { font-family: 'Space Grotesk', sans-serif; font-size: 2rem; font-weight: 700; line-height: 1.2; color: var(--text-primary); margin: 0; }
.qs-metric-card__label { font-size: 0.75rem; font-weight: 500; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; margin-top: 0.25rem; }
.qs-metric-card__subtitle { font-size: 0.75rem; color: var(--text-secondary); margin-top: 0.5rem; }

/* ─── MARKET STATUS ─── */
.qs-market-status {
    background: var(--bg-card); border: 1px solid var(--border);
    border-radius: var(--radius-lg); padding: 1rem 1.5rem;
    display: flex; align-items: center; justify-content: space-between;
    gap: 1rem; flex-wrap: wrap; margin-bottom: 1.5rem;
}
.qs-market-status__main { display: flex; align-items: center; gap: 1rem; }
.qs-market-status__indicator { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
.qs-market-status__indicator--open { background: var(--buy); box-shadow: 0 0 12px var(--buy); }
.qs-market-status__indicator--pre { background: var(--watch); box-shadow: 0 0 12px var(--watch); }
.qs-market-status__indicator--after { background: var(--watch); box-shadow: 0 0 12px var(--watch); }
.qs-market-status__indicator--closed { background: var(--text-muted); }
.qs-market-status__label { font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: 0.875rem; }
.qs-market-status__label--open { color: var(--buy); }
.qs-market-status__label--pre { color: var(--watch); }
.qs-market-status__label--after { color: var(--watch); }
.qs-market-status__label--closed { color: var(--text-muted); }
.qs-market-status__time { font-family: 'JetBrains Mono', monospace; font-size: 0.875rem; color: var(--text-secondary); }
.qs-market-status__meta { display: flex; gap: 1.5rem; font-size: 0.75rem; color: var(--text-muted); }
.qs-market-status__meta-item { display: flex; align-items: center; gap: 0.375rem; }

/* ─── TABLE ─── */
.qs-table-container { overflow-x: auto; border-radius: var(--radius-lg); border: 1px solid var(--border); background: var(--bg-card); }
.qs-table { width: 100%; border-collapse: collapse; font-size: 0.8125rem; }
.qs-table th, .qs-table td { padding: 0.75rem 1rem; text-align: left; border-bottom: 1px solid var(--border); white-space: nowrap; }
.qs-table th { background: var(--bg-secondary); font-weight: 600; color: var(--text-muted); font-size: 0.6875rem; text-transform: uppercase; letter-spacing: 0.05em; font-family: 'Inter', sans-serif; position: sticky; top: 0; z-index: 10; }
.qs-table tbody tr { transition: background var(--transition); }
.qs-table tbody tr:hover { background: var(--bg-elevated); }
.qs-table tbody tr:last-child td { border-bottom: none; }
.qs-table td { color: var(--text-primary); font-family: 'JetBrains Mono', monospace; }
.qs-table .col-ticker { font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: 0.875rem; color: var(--text-primary); }
.qs-table .col-price { font-weight: 600; }
.qs-table .col-numeric { text-align: right; }
.qs-table .col-signal { text-align: center; }

/* Signal Badges */
.qs-badge { display: inline-flex; align-items: center; justify-content: center; padding: 0.25rem 0.625rem; border-radius: 4px; font-size: 0.6875rem; font-weight: 600; font-family: 'Space Grotesk', sans-serif; text-transform: uppercase; letter-spacing: 0.02em; min-width: 56px; }
.qs-badge--buy { background: rgba(34,197,94,0.15); color: var(--buy); border: 1px solid rgba(34,197,94,0.3); }
.qs-badge--sell { background: rgba(239,68,68,0.15); color: var(--sell); border: 1px solid rgba(239,68,68,0.3); }
.qs-badge--watch { background: rgba(245,158,11,0.15); color: var(--watch); border: 1px solid rgba(245,158,11,0.3); }

/* Strength Bar */
.qs-strength { display: flex; align-items: center; gap: 0.75rem; min-width: 140px; }
.qs-strength__bar { flex: 1; height: 6px; background: var(--bg-secondary); border-radius: 3px; overflow: hidden; position: relative; }
.qs-strength__fill { height: 100%; border-radius: 3px; transition: width 300ms ease; background: linear-gradient(90deg, var(--watch), var(--accent-blue), var(--buy)); }
.qs-strength__fill--top { box-shadow: 0 0 8px var(--buy); }
.qs-strength__value { font-size: 0.75rem; font-weight: 600; color: var(--text-primary); min-width: 28px; text-align: right; }

/* Trend Icons */
.qs-trend { display: flex; gap: 0.125rem; font-size: 0.875rem; }
.qs-trend__dot { width: 8px; height: 8px; border-radius: 50%; }
.qs-trend__dot--up { background: var(--buy); }
.qs-trend__dot--down { background: var(--sell); }

/* Rank */
.qs-rank { font-family: 'Space Grotesk', sans-serif; font-weight: 700; font-size: 0.875rem; color: var(--text-muted); min-width: 36px; }
.qs-rank--top { color: var(--accent-blue); }

/* ─── TOOLTIPS ─── */
.qs-tooltip { position: relative; cursor: help; }
.qs-tooltip__text {
    visibility: hidden; opacity: 0; position: absolute; z-index: 1000;
    bottom: 125%; left: 50%; transform: translateX(-50%);
    background: var(--bg-elevated); border: 1px solid var(--border);
    padding: 0.5rem 0.75rem; border-radius: 6px; font-size: 0.75rem;
    color: var(--text-secondary); white-space: nowrap; max-width: 280px;
    transition: opacity var(--transition); pointer-events: none;
}
.qs-tooltip:hover .qs-tooltip__text { visibility: visible; opacity: 1; }

/* ─── CHART CONTAINER ─── */
.qs-chart-wrap { background: var(--bg-card); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: 1rem; margin-bottom: 1rem; }
.qs-chart-header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 1rem; gap: 1rem; flex-wrap: wrap; }
.qs-chart-title { font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: 1rem; color: var(--text-primary); margin: 0; }
.qs-chart-controls { display: flex; gap: 0.5rem; }
.qs-chart-controls .stSelectbox { min-width: 160px; }
.qs-chart-controls .stMultiSelect { min-width: 200px; }

/* ─── INDICATOR CARDS ─── */
.qs-indicator-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-top: 1rem; }
.qs-indicator-card {
    background: var(--bg-secondary); border: 1px solid var(--border);
    border-radius: var(--radius); padding: 1rem;
}
.qs-indicator-card__header { display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.5rem; }
.qs-indicator-card__name { font-size: 0.75rem; font-weight: 500; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; }
.qs-indicator-card__value { font-family: 'Space Grotesk', sans-serif; font-size: 1.5rem; font-weight: 700; color: var(--text-primary); line-height: 1.2; }
.qs-indicator-card__desc { font-size: 0.75rem; color: var(--text-secondary); margin-top: 0.75rem; padding-top: 0.75rem; border-top: 1px solid var(--border); }
.qs-indicator-card__interpretation { font-size: 0.75rem; margin-top: 0.5rem; padding: 0.5rem; border-radius: 4px; background: var(--bg); }

/* ─── SIGNAL EXPLANATION ─── */
.qs-signal-explanation { background: var(--bg-secondary); border: 1px solid var(--border); border-radius: var(--radius); padding: 1rem; margin-top: 1rem; }
.qs-signal-explanation__title { font-family: 'Space Grotesk', sans-serif; font-weight: 600; font-size: 0.875rem; margin-bottom: 0.75rem; color: var(--text-primary); }
.qs-signal-explanation__item { display: flex; align-items: center; gap: 0.75rem; padding: 0.5rem 0; border-bottom: 1px solid var(--border); font-size: 0.8125rem; }
.qs-signal-explanation__item:last-child { border-bottom: none; }
.qs-signal-explanation__icon { width: 20px; height: 20px; border-radius: 4px; display: flex; align-items: center; justify-content: center; flex-shrink: 0; font-size: 0.75rem; }
.qs-signal-explanation__icon--pass { background: rgba(34,197,94,0.15); color: var(--buy); }
.qs-signal-explanation__icon--fail { background: rgba(239,68,68,0.15); color: var(--sell); }
.qs-signal-explanation__condition { flex: 1; color: var(--text-secondary); }
.qs-signal-explanation__result { font-family: 'JetBrains Mono', monospace; font-weight: 600; }

/* ─── TABS ─── */
.stTabs [data-baseweb="tab-list"] { gap: 0; background: var(--bg-secondary); border-radius: var(--radius); padding: 4px; border: 1px solid var(--border); }
.stTabs [data-baseweb="tab"] {
    background: transparent !important; border-radius: calc(var(--radius) - 2px) !important;
    font-family: 'Space Grotesk', sans-serif !important; font-weight: 500 !important;
    font-size: 0.875rem !important; color: var(--text-secondary) !important;
    padding: 0.625rem 1.25rem !important; transition: all var(--transition) !important;
    border: none !important;
}
.stTabs [data-baseweb="tab"]:hover { color: var(--text-primary) !important; background: var(--bg) !important; }
.stTabs [aria-selected="true"] { color: var(--accent-blue) !important; background: var(--bg-card) !important; box-shadow: var(--shadow-sm) !important; }
.stTabs [data-baseweb="tab-panel"] { padding: 1.5rem 0 !important; }

/* ─── SIDEBAR ─── */
section[data-testid="stSidebar"] { background: var(--bg-secondary) !important; border-right: 1px solid var(--border) !important; }
section[data-testid="stSidebar"] .stMarkdown { color: var(--text-primary) !important; }

/* ─── SELECTBOX / INPUTS ─── */
.stSelectbox > div > div, .stMultiSelect > div > div, .stTextInput > div > div {
    background: var(--bg-card) !important; border: 1px solid var(--border) !important; border-radius: 6px !important;
}
.stSelectbox > div > div:focus-within, .stMultiSelect > div > div:focus-within, .stTextInput > div > div:focus-within {
    border-color: var(--accent-blue) !important; box-shadow: 0 0 0 3px rgba(59,130,246,0.15) !important;
}
.stSelectbox label, .stMultiSelect label, .stTextInput label {
    font-family: 'Space Grotesk', sans-serif !important; font-weight: 500 !important; font-size: 0.8125rem !important; color: var(--text-secondary) !important;
}

/* ─── DATAFRAME OVERRIDES ─── */
.stDataFrame { background: transparent !important; }
.stDataFrame [data-testid="stTable"] { overflow: visible !important; }

/* ─── LOADING / SPINNER ─── */
.qs-loading { display: flex; align-items: center; justify-content: center; gap: 0.75rem; padding: 3rem; color: var(--text-secondary); }
.qs-spinner { width: 24px; height: 24px; border: 3px solid var(--border); border-top-color: var(--accent-blue); border-radius: 50%; animation: qs-spin 0.8s linear infinite; }
@keyframes qs-spin { to { transform: rotate(360deg); } }

/* ─── TOAST / NOTIFICATION ─── */
.qs-toast { position: fixed; bottom: 1.5rem; right: 1.5rem; z-index: 1000; padding: 1rem 1.5rem; border-radius: var(--radius); box-shadow: var(--shadow); animation: qs-slide-in 300ms ease; }
.qs-toast--success { background: rgba(34,197,94,0.95); color: white; border: 1px solid var(--buy); }
.qs-toast--error { background: rgba(239,68,68,0.95); color: white; border: 1px solid var(--sell); }
.qs-toast--info { background: var(--bg-elevated); color: var(--text-primary); border: 1px solid var(--accent-blue); }
@keyframes qs-slide-in { from { opacity: 0; transform: translateY(1rem); } to { opacity: 1; transform: translateY(0); } }

/* ─── FOOTER ─── */
.qs-footer { margin-top: 3rem; padding: 1.5rem; border-top: 1px solid var(--border); text-align: center; }
.qs-footer__text { font-size: 0.75rem; color: var(--text-muted); line-height: 1.6; }
.qs-footer__links { display: flex; justify-content: center; gap: 1.5rem; margin-top: 0.75rem; font-size: 0.75rem; }
.qs-footer__links a { color: var(--text-muted); text-decoration: none; transition: color var(--transition); }
.qs-footer__links a:hover { color: var(--accent-blue); }

/* ─── RESPONSIVE ─── */
@media (max-width: 1024px) {
    .qs-nav { padding: 0.75rem 1rem; margin: -1rem -1rem 1rem -1rem; }
    .qs-metric-card__value { font-size: 1.5rem; }
    .qs-table { font-size: 0.75rem; }
    .qs-table th, .qs-table td { padding: 0.5rem 0.75rem; }
    .qs-strength { min-width: 120px; }
}
@media (max-width: 768px) {
    .qs-nav__links { display: none; }
    .qs-market-status__meta { flex-direction: column; gap: 0.5rem; }
    .qs-indicator-grid { grid-template-columns: 1fr; }
    .qs-chart-controls { width: 100%; }
}
@media (max-width: 640px) {
    .block-container { padding-left: 1rem !important; padding-right: 1rem !important; }
    .qs-metric-card { padding: 1rem; }
    .qs-metric-card__value { font-size: 1.25rem; }
    .qs-chart-wrap { padding: 0.75rem; }
}
</style>
"""), unsafe_allow_html=True)

@st.cache_data(ttl=60)
def get_market_status():
    return get_market_session()

@st.cache_data(ttl=300)
def run_full_scan(tickers_tuple, exit_mode):
    return run_scan(list(tickers_tuple), exit_mode)

@st.cache_data(ttl=60)
def load_signal_log():
    return scanner_core.load_signal_log()

def render_nav(current_tab: str = "overview"):
    """Render top navigation bar"""
    tabs = [
        ("overview", "📊 Overview"),
        ("charts", "📈 Technical Charts"),
        ("history", "📜 Signal History"),
        ("backtest", "📈 Backtesting"),
    ]
    
    nav_links = ""
    for tab_id, tab_label in tabs:
        active_class = "qs-nav__link--active" if tab_id == current_tab else ""
        nav_links += f'<button class="qs-nav__link {active_class}" onclick="window.parent.postMessage({{type: \"streamlit:setComponentValue\", value: \"{tab_id}\"}}, \"*\")">{tab_label}</button>'
    
    session, now, is_open = get_market_status()
    status_class = "qs-nav__status-dot--open" if is_open else "qs-nav__status-dot--closed"
    status_text = "OPEN" if is_open else "CLOSED"
    
    nav_html = f"""
    <nav class="qs-nav" role="navigation" aria-label="Main navigation">
        <div class="qs-nav__brand" aria-label="Quant-Scanner Home">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">
                <path d="M18 20V10M12 20V4M6 20v-6"/>
                <path d="M3 20h18"/>
            </svg>
            <div class="qs-nav__brand-text">
                <span class="qs-nav__brand-title">Quant-Scanner</span>
                <span class="qs-nav__brand-subtitle">Quantitative Stock Scanner</span>
            </div>
        </div>
        <div class="qs-nav__links" role="tablist">
            {nav_links}
        </div>
        <div class="qs-nav__actions">
            <div class="qs-nav__status" aria-live="polite">
                <span class="qs-nav__status-dot {status_class}" aria-hidden="true"></span>
                <span>Market: {status_text}</span>
            </div>
        </div>
    </nav>
    """
    # Strip leading whitespace to prevent Markdown code block interpretation
    nav_html = "\n".join(line.lstrip() for line in nav_html.splitlines())
    st.markdown(nav_html, unsafe_allow_html=True)

def render_market_status():
    """Render compact market status component"""
    session, now, is_open = get_market_status()
    
    status_config = {
        'REGULAR HOURS': ('open', 'OPEN', 'Regular Trading Hours'),
        'PRE-MARKET': ('pre', 'PRE-MARKET', 'Pre-Market Session'),
        'AFTER-HOURS': ('after', 'AFTER-HOURS', 'After-Hours Session'),
    }.get(session, ('closed', 'CLOSED', 'Market Closed'))
    
    status_class, status_label, status_desc = status_config
    indicator_class = f"qs-market-status__indicator--{status_class}"
    label_class = f"qs-market-status__label--{status_class}"
    
    # Last scan time from signal log
    df_log = load_signal_log()
    last_scan = df_log['timestamp'].max() if not df_log.empty else None
    last_scan_str = last_scan.strftime('%Y-%m-%d %H:%M:%S') if last_scan is not None else "—"
    
    st.markdown(textwrap.dedent(f"""
    <div class="qs-market-status" role="region" aria-label="Market status">
        <div class="qs-market-status__main">
            <span class="qs-market-status__indicator {indicator_class}" aria-hidden="true"></span>
            <div>
                <div class="qs-market-status__label {label_class}">{status_label}</div>
                <div style="font-size: 0.75rem; color: var(--text-muted);">{status_desc}</div>
            </div>
            <div class="qs-market-status__time">{now.strftime('%A, %B %d, %Y %H:%M:%S %z')}</div>
        </div>
        <div class="qs-market-status__meta">
            <div class="qs-market-status__meta-item">
                <span>🕐</span><span>Last Scan: {last_scan_str}</span>
            </div>
            <div class="qs-market-status__meta-item">
                <span>📡</span><span>Daily prices: Yahoo Finance, with fallback sources</span>
            </div>
            <div class="qs-market-status__meta-item">
                <span>🔄</span><span>Auto-refresh: 5 min</span>
            </div>
        </div>
    </div>
    """), unsafe_allow_html=True)

def render_metric_cards(results):
    """Render four professional metric cards"""
    buy_count = sum(1 for r in results if r['signal'] == 'BUY')
    sell_count = sum(1 for r in results if r['signal'] == 'SELL')
    watch_count = sum(1 for r in results if r['signal'] == 'WATCH')
    avg_strength = np.mean([r['strength'] for r in results]) if results else 0
    total = len(results)
    
    cards = [
        {
            'icon_class': 'qs-metric-card__icon--buy',
            'icon_svg': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><path d="M18 15l-6-6-6 6"/></svg>',
            'value': str(buy_count),
            'label': 'BUY Signals',
            'subtitle': f"{buy_count/total*100:.0f}% of universe" if total else "No data"
        },
        {
            'icon_class': 'qs-metric-card__icon--sell',
            'icon_svg': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><path d="M6 9l6 6 6-6"/></svg>',
            'value': str(sell_count),
            'label': 'SELL Signals',
            'subtitle': f"{sell_count/total*100:.0f}% of universe" if total else "No data"
        },
        {
            'icon_class': 'qs-metric-card__icon--watch',
            'icon_svg': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/></svg>',
            'value': str(watch_count),
            'label': 'WATCH Signals',
            'subtitle': f"{watch_count/total*100:.0f}% of universe" if total else "No data"
        },
        {
            'icon_class': 'qs-metric-card__icon--strength',
            'icon_svg': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>',
            'value': f"{avg_strength:.0f}",
            'label': 'Avg Signal Strength',
            'subtitle': "0–100 composite score"
        },
    ]
    
    cols = st.columns(4)
    for i, (col, card) in enumerate(zip(cols, cards)):
        with col:
            st.markdown(textwrap.dedent(f"""
            <div class="qs-metric-card">
                <div class="qs-metric-card__icon {card['icon_class']}" aria-hidden="true">
                    {card['icon_svg']}
                </div>
                <div class="qs-metric-card__value font-display">{card['value']}</div>
                <div class="qs-metric-card__label">{card['label']}</div>
                <div class="qs-metric-card__subtitle">{card['subtitle']}</div>
            </div>
            """), unsafe_allow_html=True)

def render_overview_table(results, search_text="", signal_filter="All", sort_by="Strength"):
    """Render professional overview table with proper signal badges and strength bars.
    Applies filtering and sorting based on form inputs."""
    if not results:
        st.markdown(textwrap.dedent("""
        <div style="text-align: center; padding: 3rem; color: var(--text-muted);">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="48" height="48" style="margin-bottom: 1rem; opacity: 0.5;">
                <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>
            </svg>
            <p style="font-size: 1rem; font-weight: 500;">No scan results available</p>
            <p style="font-size: 0.875rem; margin-top: 0.5rem;">Click "Run Fresh Market Scan" to analyze the market</p>
        </div>
        """), unsafe_allow_html=True)
        return

    # Apply search filter (ticker substring, case-insensitive)
    filtered = results
    if search_text:
        search_lower = search_text.lower()
        filtered = [r for r in filtered if search_lower in r['ticker'].lower()]

    # Apply signal filter
    if signal_filter != "All":
        filtered = [r for r in filtered if r['signal'] == signal_filter]

    # Apply sorting
    sort_key_map = {
        "Strength": lambda x: x['strength'],
        "Ticker": lambda x: x['ticker'],
        "Price": lambda x: x['price'],
        "RSI": lambda x: x['rsi'],
        "RVOL": lambda x: x['rvol'],
    }
    reverse_map = {
        "Strength": True,
        "Ticker": False,
        "Price": True,
        "RSI": True,
        "RVOL": True,
    }
    sort_key = sort_key_map.get(sort_by, lambda x: x['strength'])
    reverse = reverse_map.get(sort_by, True)
    filtered = sorted(filtered, key=sort_key, reverse=reverse)

    # Show filter status
    total_count = len(results)
    filtered_count = len(filtered)
    if search_text or signal_filter != "All":
        filter_parts = []
        if search_text:
            filter_parts.append(f"ticker: \"{search_text}\"")
        if signal_filter != "All":
            filter_parts.append(f"signal: {signal_filter}")
        st.caption(f"Showing {filtered_count} of {total_count} tickers • Filter: {', '.join(filter_parts)}")

    if not filtered:
        st.markdown(textwrap.dedent(f"""
        <div style="text-align: center; padding: 3rem; color: var(--text-muted);">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="48" height="48" style="margin-bottom: 1rem; opacity: 0.5;">
                <path d="M13.5 18.5a2.5 2.5 0 1 1 5 0 2.5 2.5 0 1 1 -5 0"/>
                <path d="M21 21l-4.35-4.35"/>
            </svg>
            <p style="font-size: 1rem; font-weight: 500;">No tickers match your filters</p>
            <p style="font-size: 0.875rem; margin-top: 0.5rem;">Try adjusting your search or signal filter</p>
        </div>
        """), unsafe_allow_html=True)
        return

    # Table header
    headers = [
        ("#", "col-rank", "Rank"),
        ("Ticker", "col-ticker", "Ticker Symbol"),
        ("Price", "col-price col-numeric", "Latest Price"),
        ("Signal", "col-signal", "Signal Classification"),
        ("Strength", "col-strength", "Signal Strength (0-100)"),
        ("RSI", "col-numeric", "RSI (14)"),
        ("MACD Hist", "col-numeric", "MACD Histogram"),
        ("BB Pos", "col-numeric", "Bollinger Band Position"),
        ("RVOL", "col-numeric", "Relative Volume"),
        ("Trend", "col-trend", "Trend Alignment (EMA20/SMA50/SMA200)"),
        ("Entry", "col-price col-numeric", "Entry Reference"),
        ("Stop", "col-price col-numeric", "Stop Loss"),
        ("Target", "col-price col-numeric", "Price Target"),
        ("R:R", "col-numeric", "Risk:Reward Ratio"),
    ]

    header_html = "".join(f'<th class="{cls}" title="{title}">{label}</th>' for label, cls, title in headers)

    rows_html = ""
    for idx, r in enumerate(filtered):
        rank = idx + 1
        rank_class = "qs-rank--top" if rank <= 3 else ""

        # Signal badge
        signal_class = f"qs-badge--{r['signal'].lower()}"
        signal_badge = f'<span class="qs-badge {signal_class}">{r["signal"]}</span>'

        # Strength bar
        strength_pct = r['strength']
        fill_class = "qs-strength__fill--top" if rank <= 3 else ""
        strength_bar = textwrap.dedent(f"""
        <div class="qs-strength">
            <div class="qs-strength__bar">
                <div class="qs-strength__fill {fill_class}" style="width: {strength_pct}%"></div>
            </div>
            <span class="qs-strength__value font-mono">{strength_pct:.0f}</span>
        </div>
        """)

        # Trend icons
        trend_icons = ""
        trend_icons += '<span class="qs-trend__dot qs-trend__dot--up" title="Above EMA 20"></span>' if r['above_ema20'] else '<span class="qs-trend__dot qs-trend__dot--down" title="Below EMA 20"></span>'
        trend_icons += '<span class="qs-trend__dot qs-trend__dot--up" title="Above SMA 50"></span>' if r['above_sma50'] else '<span class="qs-trend__dot qs-trend__dot--down" title="Below SMA 50"></span>'
        trend_icons += '<span class="qs-trend__dot qs-trend__dot--up" title="Above SMA 200"></span>' if r['above_sma200'] else '<span class="qs-trend__dot qs-trend__dot--down" title="Below SMA 200"></span>'
        trend_html = f'<div class="qs-trend" title="Green=Above, Red=Below">{trend_icons}</div>'

        row_html = textwrap.dedent(f"""
        <tr>
            <td class="col-rank"><span class="qs-rank {rank_class}">{rank}</span></td>
            <td class="col-ticker font-display">{r['ticker']}</td>
            <td class="col-price col-numeric font-mono">${r['price']:.2f}</td>
            <td class="col-signal">{signal_badge}</td>
            <td class="col-strength">{strength_bar}</td>
            <td class="col-numeric font-mono">{r['rsi']:.1f}</td>
            <td class="col-numeric font-mono">{r['macd_hist']:.3f}</td>
            <td class="col-numeric font-mono">{r['bb_position']:.2f}</td>
            <td class="col-numeric font-mono">{r['rvol']:.2f}x</td>
            <td class="col-trend">{trend_html}</td>
            <td class="col-price col-numeric font-mono">${r['entry']:.2f}</td>
            <td class="col-price col-numeric font-mono">${r['stop']:.2f}</td>
            <td class="col-price col-numeric font-mono">${r['target']:.2f}</td>
            <td class="col-numeric font-mono">{r['rr_ratio']:.2f}:1</td>
        </tr>
        """)
        rows_html += row_html

    table_html = textwrap.dedent(f"""
    <div class="qs-table-container" role="region" aria-label="Market overview table">
        <table class="qs-table">
            <thead><tr>{header_html}</tr></thead>
            <tbody>{rows_html}</tbody>
        </table>
    </div>
    """)
    # Strip leading whitespace from each line to prevent Markdown code block interpretation
    table_html = "\n".join(line.lstrip() for line in table_html.splitlines())
    st.markdown(table_html, unsafe_allow_html=True)

def render_stock_detail(ticker, results):
    """Render detailed stock analysis panel"""
    result = next((r for r in results if r['ticker'] == ticker), None)
    if not result:
        st.error(f"No data available for {ticker}")
        return
    
    bt = result['backtest']
    buy_wr = bt['BUY']['win_rate'] if bt else 0
    sell_wr = bt['SELL']['win_rate'] if bt else 0
    
    # Header
    signal_class = f"qs-badge--{result['signal'].lower()}"
    st.markdown(textwrap.dedent(f"""
    <div style="display: flex; align-items: center; justify-content: space-between; gap: 1rem; flex-wrap: wrap; margin-bottom: 1.5rem; padding-bottom: 1rem; border-bottom: 1px solid var(--border);">
        <div>
            <h2 class="font-display" style="margin: 0; font-size: 1.5rem;">{result['ticker']}</h2>
            <p style="margin: 0.25rem 0 0; color: var(--text-secondary); font-size: 0.875rem;">Latest analysis · {result['timestamp']}</p>
        </div>
        <div style="display: flex; align-items: center; gap: 1rem;">
            <span class="qs-badge {signal_class}" style="font-size: 0.75rem; padding: 0.375rem 0.875rem;">{result['signal']}</span>
            <div style="text-align: right;">
                <div class="font-display font-mono" style="font-size: 1.5rem; font-weight: 700;">${result['price']:.2f}</div>
                <div style="font-size: 0.75rem; color: var(--text-muted);">Strength: {result['strength']:.0f}/100</div>
            </div>
        </div>
    </div>
    """), unsafe_allow_html=True)
    
    # Key metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Entry", f"${result['entry']:.2f}")
    with col2:
        st.metric("Stop Loss", f"${result['stop']:.2f}", delta=f"-{abs(result['entry']-result['stop']):.2f}", delta_color="inverse")
    with col3:
        st.metric("Target", f"${result['target']:.2f}", delta=f"+{abs(result['target']-result['entry']):.2f}")
    with col4:
        st.metric("Risk:Reward", f"1:{result['rr_ratio']:.2f}")
    
    # Technical Indicator Cards
    st.markdown("### Technical Indicators")
    
    indicators = [
        {
            'name': 'EMA 20',
            'value': f"${result.get('ema20', 0):.2f}" if 'ema20' in result else "—",
            'desc': 'Exponential Moving Average (20 periods). Price above = short-term bullish.',
            'interpretation': ('Bullish: Price above EMA20', 'pass') if result['above_ema20'] else ('Bearish: Price below EMA20', 'fail')
        },
        {
            'name': 'SMA 50',
            'value': f"${result.get('sma50', 0):.2f}" if 'sma50' in result else "—",
            'desc': 'Simple Moving Average (50 periods). Medium-term trend indicator.',
            'interpretation': ('Bullish: Price above SMA50', 'pass') if result['above_sma50'] else ('Bearish: Price below SMA50', 'fail')
        },
        {
            'name': 'SMA 200',
            'value': f"${result.get('sma200', 0):.2f}" if 'sma200' in result else "—",
            'desc': 'Simple Moving Average (200 periods). Long-term trend benchmark.',
            'interpretation': ('Bullish: Price above SMA200', 'pass') if result['above_sma200'] else ('Bearish: Price below SMA200', 'fail')
        },
        {
            'name': 'RSI 14',
            'value': f"{result['rsi']:.1f}",
            'desc': 'Relative Strength Index (14). 70+ overbought, 30- oversold.',
            'interpretation': _rsi_interpretation(result['rsi'])
        },
        {
            'name': 'MACD Hist',
            'value': f"{result['macd_hist']:.3f}",
            'desc': 'MACD Histogram (12,26,9). Positive = bullish momentum.',
            'interpretation': ('Bullish: Histogram positive', 'pass') if result['macd_hist'] > 0 else ('Bearish: Histogram negative', 'fail')
        },
        {
            'name': 'BB Position',
            'value': f"{result['bb_position']:.2f}",
            'desc': 'Position within Bollinger Bands. 0=lower, 1=upper, 0.5=middle.',
            'interpretation': _bb_interpretation(result['bb_position'])
        },
        {
            'name': 'Rel Volume',
            'value': f"{result['rvol']:.2f}x",
            'desc': 'Volume vs 20-day average. >1 = above average activity.',
            'interpretation': ('High: Above average volume', 'pass') if result['rvol'] > 1 else ('Low: Below average volume', 'fail')
        },
        {
            'name': 'ATR 14',
            'value': f"${result['atr']:.2f}",
            'desc': 'Average True Range (14). Measures volatility for stop sizing.',
            'interpretation': (f"Volatility: ${result['atr']:.2f}", 'pass')
        },
    ]
    
    indicator_html = '<div class="qs-indicator-grid">'
    for ind in indicators:
        interp_text, interp_type = ind['interpretation']
        interp_class = "qs-indicator-card__interpretation"
        if interp_type == 'pass':
            interp_class += " qs-tooltip qs-tooltip--pass"  # We'll handle via inline style
        icon_svg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M20 6L9 17l-5-5"/></svg>' if interp_type == 'pass' else '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>'
        icon_color = "var(--buy)" if interp_type == 'pass' else "var(--sell)"
        icon_bg = "rgba(34,197,94,0.15)" if interp_type == 'pass' else "rgba(239,68,68,0.15)"
        
        indicator_html += textwrap.dedent(f"""
        <div class="qs-indicator-card">
            <div class="qs-indicator-card__header">
                <span class="qs-indicator-card__name">{ind['name']}</span>
                <span style="width: 24px; height: 24px; border-radius: 4px; background: {icon_bg}; color: {icon_color}; display: flex; align-items: center; justify-content: center;">{icon_svg}</span>
            </div>
            <div class="qs-indicator-card__value font-display font-mono">{ind['value']}</div>
            <div class="qs-indicator-card__desc">{ind['desc']}</div>
            <div class="qs-indicator-card__interpretation" style="background: {icon_bg}; color: {icon_color}; border-left: 3px solid {icon_color};">
                {interp_text}
            </div>
        </div>
        """)
    indicator_html += '</div>'
    st.markdown(indicator_html, unsafe_allow_html=True)
    
    # Signal Explanation
    st.markdown("### Why This Signal Was Generated")
    
    conditions = _get_signal_conditions(result)
    explanation_html = '<div class="qs-signal-explanation"><div class="qs-signal-explanation__title">Signal Conditions Analysis</div>'
    for cond in conditions:
        icon_svg = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><path d="M20 6L9 17l-5-5"/></svg>' if cond['passed'] else '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="12" height="12"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg>'
        icon_class = "qs-signal-explanation__icon--pass" if cond['passed'] else "qs-signal-explanation__icon--fail"
        result_text = "✓ Met" if cond['passed'] else "✗ Not met"
        result_class = "qs-signal-explanation__result" + ("" if cond['passed'] else " qs-text-sell")
        
        explanation_html += textwrap.dedent(f"""
        <div class="qs-signal-explanation__item">
            <span class="qs-signal-explanation__icon {icon_class}">{icon_svg}</span>
            <span class="qs-signal-explanation__condition">{cond['description']}</span>
            <span class="{result_class}">{result_text}</span>
        </div>
        """)
    explanation_html += '</div>'
    st.markdown(explanation_html, unsafe_allow_html=True)
    
    # Backtest summary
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

def _rsi_interpretation(rsi):
    if rsi >= 70:
        return (f"Overbought ({rsi:.1f} ≥ 70)", 'fail')
    elif rsi <= 30:
        return (f"Oversold ({rsi:.1f} ≤ 30)", 'pass')
    elif 40 <= rsi <= 60:
        return (f"Neutral zone ({rsi:.1f})", 'pass')
    else:
        return (f"Moderate ({rsi:.1f})", 'pass')

def _bb_interpretation(bb_pos):
    if bb_pos >= 0.9:
        return (f"Near upper band ({bb_pos:.2f})", 'fail')
    elif bb_pos <= 0.1:
        return (f"Near lower band ({bb_pos:.2f})", 'pass')
    elif 0.3 <= bb_pos <= 0.7:
        return (f"Mid-range ({bb_pos:.2f})", 'pass')
    else:
        return (f"Moderate ({bb_pos:.2f})", 'pass')

def _get_signal_conditions(r):
    if r['signal'] == 'WATCH':
        return [{'description': 'Mixed signals — does not meet BUY or SELL thresholds', 'passed': True}]
    return evaluate_conditions(
        r['trend_score'], r['rsi'], r['macd_hist_pct'], r['macd_slope_pct'], r['bb_position'], r['rvol']
    )[r['signal']]

def render_analyst_card(result):
    """AI analyst view beside the chart. Runs only on request, because each AI view costs money."""
    ticker = result['ticker']
    reports = st.session_state.setdefault('analyst_reports', {})

    st.markdown("#### 🧠 AI Analyst")
    if st.button(f"Analyze {ticker}", key=f"analyst_{ticker}", type="primary", width='stretch'):
        with st.spinner("Reading the chart, fundamentals and news..."):
            reports[ticker] = ai_analyst.analyze(result)

    report = reports.get(ticker)
    if not report:
        st.caption("Get a BUY, SELL or WAIT view with a bullish thesis, key risks and catalysts.")
        return

    badge = {'BUY': 'buy', 'SELL': 'sell', 'WAIT': 'watch'}[report.verdict]
    source = f"AI view · {report.model}" if report.source == 'ai' else 'Rules-based view, not AI'
    risks = ''.join(f'<li>{html.escape(risk)}</li>' for risk in report.key_risks)
    heading = 'margin: 1rem 0 0.25rem; font-size: 0.75rem; font-weight: 600; color: var(--text-muted);'
    body = 'font-size: 0.875rem; line-height: 1.5; color: var(--text-secondary);'
    # One line, so Markdown never reads the indentation as a code block.
    st.markdown(
        '<div class="qs-metric-card">'
        f'<span class="qs-badge qs-badge--{badge}">{report.verdict}</span>'
        f'<div style="margin-top: 0.5rem; font-size: 0.75rem; color: var(--text-muted);">{html.escape(source)}</div>'
        f'<div style="{heading}">Bullish Thesis</div><div style="{body}">{html.escape(report.bullish_thesis)}</div>'
        f'<div style="{heading}">Key Risks</div><ul style="{body} padding-left: 1.1rem; margin: 0;">{risks}</ul>'
        f'<div style="{heading}">Catalyst Summary</div><div style="{body}">{html.escape(report.catalyst_summary)}</div>'
        '</div>', unsafe_allow_html=True)
    if report.note:
        st.caption(report.note)
    st.caption(report.disclaimer)

def render_chart_tab(ticker, results, bars=63):
    """Render professional interactive charts with dark theme matching the app"""
    result = next((r for r in results if r['ticker'] == ticker), None)
    if not result or 'df_daily' not in result:
        st.markdown("""
        <div style="text-align: center; padding: 3rem; color: var(--text-muted);">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="48" height="48" style="margin-bottom: 1rem; opacity: 0.5;">
                <path d="M3 3v18h18M19 9l-7 7-7-7"/>
            </svg>
            <p style="font-size: 1rem; font-weight: 500;">No chart data available</p>
            <p style="font-size: 0.875rem; margin-top: 0.5rem;">Run a fresh scan to load chart data for {ticker}</p>
        </div>
        """.format(ticker=ticker), unsafe_allow_html=True)
        return

    df = result['df_daily'].copy()
    df = df.tail(bars)

    # Professional dark theme colors matching the app
    bg_color = '#0B0F14'
    grid_color = '#263445'
    text_color = '#94A3B8'
    bullish = '#22C55E'
    bearish = '#EF4444'
    sma20_color = '#F59E0B'
    sma50_color = '#3B82F6'
    sma200_color = '#A855F7'
    rsi_color = '#F59E0B'
    macd_color = '#3B82F6'
    signal_color = '#F59E0B'

    fig = make_subplots(
        rows=4, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=[0.55, 0.15, 0.15, 0.15],
        subplot_titles=(
            f"{ticker} — Price & Moving Averages",
            "RSI (14)",
            "MACD (12, 26, 9)",
            "Volume"
        )
    )

    # Candlesticks
    fig.add_trace(go.Candlestick(
        x=df.index, open=df['Open'], high=df['High'],
        low=df['Low'], close=df['Close'],
        name='Price',
        increasing_line_color=bullish,
        decreasing_line_color=bearish,
        increasing_fillcolor=bullish,
        decreasing_fillcolor=bearish,
        whiskerwidth=0.8
    ), row=1, col=1)

    # Moving averages
    fig.add_trace(go.Scatter(
        x=df.index, y=df['SMA_20'], name='SMA 20',
        line=dict(color=sma20_color, width=1.5), legendgroup='ma'
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=df.index, y=df['SMA_50'], name='SMA 50',
        line=dict(color=sma50_color, width=1.5), legendgroup='ma'
    ), row=1, col=1)

    fig.add_trace(go.Scatter(
        x=df.index, y=df['SMA_200'], name='SMA 200',
        line=dict(color=sma200_color, width=1.5), legendgroup='ma'
    ), row=1, col=1)

    # Bollinger Bands
    fig.add_trace(go.Scatter(
        x=df.index, y=df['BB_Upper'], name='BB Upper',
        line=dict(color='rgba(148,163,184,0.3)', width=1, dash='dot'),
        showlegend=False, legendgroup='bb'
    ), row=1, col=1)
    fig.add_trace(go.Scatter(
        x=df.index, y=df['BB_Lower'], name='BB Lower',
        line=dict(color='rgba(148,163,184,0.3)', width=1, dash='dot'),
        fill='tonexty', fillcolor='rgba(148,163,184,0.05)',
        showlegend=False, legendgroup='bb'
    ), row=1, col=1)

    # Trade levels: only BUY and SELL have a stop and a target
    levels = [('Entry', result['entry'], '#F1F5F9')]
    if result['signal'] in ('BUY', 'SELL'):
        levels += [('Stop (2x ATR)', result['stop'], bearish), ('Target (3x ATR)', result['target'], bullish)]
    for label, level, color in levels:
        fig.add_hline(y=level, line_dash="dash", line_color=color, line_width=1.2, row=1, col=1,
                      annotation_text=f"{label} ${level:.2f}", annotation_position="top left",
                      annotation_font=dict(color=color, size=11))

    # RSI
    fig.add_trace(go.Scatter(
        x=df.index, y=df['RSI_14'], name='RSI 14',
        line=dict(color=rsi_color, width=1.5), showlegend=False
    ), row=2, col=1)
    fig.add_hline(y=70, line_dash="dash", line_color=bearish, line_width=1, row=2, col=1, annotation_text="70", annotation_position="right")
    fig.add_hline(y=30, line_dash="dash", line_color=bullish, line_width=1, row=2, col=1, annotation_text="30", annotation_position="right")
    fig.add_hline(y=50, line_dash="dot", line_color=grid_color, line_width=1, row=2, col=1)

    # MACD
    fig.add_trace(go.Bar(
        x=df.index, y=df['MACD_Hist'], name='MACD Hist',
        marker_color=np.where(df['MACD_Hist'] >= 0, bullish, bearish),
        opacity=0.7, showlegend=False
    ), row=3, col=1)
    fig.add_trace(go.Scatter(
        x=df.index, y=df['MACD'], name='MACD',
        line=dict(color=macd_color, width=1.5), showlegend=False
    ), row=3, col=1)
    fig.add_trace(go.Scatter(
        x=df.index, y=df['MACD_Signal'], name='Signal',
        line=dict(color=signal_color, width=1), showlegend=False
    ), row=3, col=1)

    # Volume
    colors = np.where(df['Close'] >= df['Open'], 
                      'rgba(34,197,94,0.7)',
                      'rgba(239,68,68,0.7)')
    fig.add_trace(go.Bar(
        x=df.index, y=df['Volume'], name='Volume',
        marker_color=colors, opacity=0.7, showlegend=False
    ), row=4, col=1)
    # Volume average line
    fig.add_trace(go.Scatter(
        x=df.index, y=df['Vol_Avg_20'], name='Avg Volume (20)',
        line=dict(color='#64748B', width=1, dash='dash'), showlegend=False
    ), row=4, col=1)

    # Layout
    fig.update_layout(
        template='plotly_dark',
        height=900,
        showlegend=True,
        legend=dict(
            orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1,
            bgcolor='rgba(21,29,39,0.9)', bordercolor='#263445', borderwidth=1,
            font=dict(size=11, color=text_color)
        ),
        xaxis_rangeslider_visible=False,
        margin=dict(l=60, r=30, t=60, b=40),
        plot_bgcolor=bg_color,
        paper_bgcolor=bg_color,
        font=dict(color=text_color, family='Inter'),
        hovermode='x unified',
        hoverlabel=dict(bgcolor='#1B2532', bordercolor='#263445', font_size=12, font_family='JetBrains Mono')
    )

    # Axis styling
    fig.update_xaxes(
        showgrid=True, gridcolor=grid_color, gridwidth=1,
        zeroline=False, showline=False, tickfont=dict(size=11, color=text_color)
    )
    fig.update_yaxes(
        showgrid=True, gridcolor=grid_color, gridwidth=1,
        zeroline=False, showline=False, tickfont=dict(size=11, color=text_color, family='JetBrains Mono'),
        title_font=dict(size=11, color=text_color)
    )
    
    fig.update_yaxes(title_text="Price ($)", row=1, col=1)
    fig.update_yaxes(title_text="RSI", row=2, col=1, range=[0, 100])
    fig.update_yaxes(title_text="MACD", row=3, col=1)
    fig.update_yaxes(title_text="Volume", row=4, col=1)

    chart_col, analyst_col = st.columns([3, 1])
    with chart_col:
        st.plotly_chart(fig, width='stretch', config={
            'displayModeBar': True,
            'displaylogo': False,
            'modeBarButtonsToRemove': ['lasso2d', 'select2d'],
            'toImageButtonOptions': {'format': 'png', 'filename': f'{ticker}_chart', 'height': 900, 'width': 1600, 'scale': 2}
        })
    with analyst_col:
        render_analyst_card(result)

    # Key metrics below chart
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
    """Render professional signal history with filters and charts"""
    df = load_signal_log()
    if df.empty:
        st.markdown(textwrap.dedent("""
        <div style="text-align: center; padding: 3rem; color: var(--text-muted);">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" width="48" height="48" style="margin-bottom: 1rem; opacity: 0.5;">
                <circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>
            </svg>
            <p style="font-size: 1rem; font-weight: 500;">No signal history yet</p>
            <p style="font-size: 0.875rem; margin-top: 0.5rem;">Run a market scan to generate your first signals</p>
        </div>
        """), unsafe_allow_html=True)
        return

    st.markdown(f"### Signal History <span style='color: var(--text-muted); font-weight: 400; font-size: 0.875rem;'>{len(df)} total entries</span>", unsafe_allow_html=True)

    # Filters
    col1, col2, col3, col4 = st.columns([2, 1, 1, 1])
    with col1:
        search = st.text_input("🔍 Search", placeholder="Search tickers...", label_visibility="collapsed", key="history_search")
    with col2:
        tickers = ['All'] + sorted(df['ticker'].unique().tolist())
        selected_ticker = st.selectbox("Ticker", tickers, label_visibility="collapsed", key="history_ticker_filter")
    with col3:
        signals = ['All'] + sorted(df['signal'].unique().tolist())
        selected_signal = st.selectbox("Signal", signals, label_visibility="collapsed", key="history_signal_filter")
    with col4:
        strength_min = st.slider("Min Strength", 0, 100, 0, label_visibility="collapsed", key="history_strength_filter")

    filtered = df.copy()
    if search:
        filtered = filtered[filtered['ticker'].str.contains(search.upper(), na=False)]
    if selected_ticker != 'All':
        filtered = filtered[filtered['ticker'] == selected_ticker]
    if selected_signal != 'All':
        filtered = filtered[filtered['signal'] == selected_signal]
    if 'strength' in filtered.columns:
        filtered = filtered[filtered['strength'] >= strength_min]

    # Format for display
    display_cols = ['timestamp', 'ticker', 'price', 'signal', 'rsi', 'trend_score',
                    'entry', 'stop', 'target', 'rr_ratio']
    if 'strength' in filtered.columns:
        display_cols.insert(4, 'strength')
    if 'backtest_buy_wr' in filtered.columns:
        display_cols.extend(['backtest_buy_wr', 'backtest_buy_count', 'backtest_buy_avg_ret'])
    
    display_df = filtered[display_cols].copy()
    display_df['timestamp'] = display_df['timestamp'].dt.strftime('%Y-%m-%d %H:%M')

    # Render as styled HTML table
    headers = [
        ("Time", "Time"),
        ("Ticker", "Ticker"),
        ("Price", "Price"),
        ("Signal", "Signal"),
        ("Strength", "Strength") if 'strength' in display_df.columns else None,
        ("RSI", "RSI"),
        ("Trend", "Trend"),
        ("Entry", "Entry"),
        ("Stop", "Stop"),
        ("Target", "Target"),
        ("R:R", "R:R"),
    ]
    headers = [h for h in headers if h is not None]

    header_html = "".join(f'<th class="{cls.lower().replace(" ", "-")}">{label}</th>' for label, cls in headers)
    
    rows_html = ""
    for _, row in display_df.iterrows():
        signal_class = f"qs-badge--{str(row['signal']).lower()}"
        signal_badge = f'<span class="qs-badge {signal_class}">{row["signal"]}</span>'
        
        strength_html = ""
        if 'strength' in row:
            strength_html = f'<td class="col-numeric font-mono">{row["strength"]:.0f}</td>'
        
        rows_html += f"""
        <tr>
            <td class="font-mono">{row['timestamp']}</td>
            <td class="col-ticker font-display">{row['ticker']}</td>
            <td class="col-price col-numeric font-mono">${row['price']:.2f}</td>
            <td class="col-signal">{signal_badge}</td>
            {strength_html}
            <td class="col-numeric font-mono">{row['rsi']:.1f}</td>
            <td class="col-numeric font-mono">{row['trend_score']}/3</td>
            <td class="col-price col-numeric font-mono">${row['entry']:.2f}</td>
            <td class="col-price col-numeric font-mono">${row['stop']:.2f}</td>
            <td class="col-price col-numeric font-mono">${row['target']:.2f}</td>
            <td class="col-numeric font-mono">{row['rr_ratio']:.2f}:1</td>
        </tr>
        """

    table_html = f"""
    <div class="qs-table-container" style="max-height: 500px; overflow-y: auto;">
        <table class="qs-table">
            <thead><tr>{header_html}</tr></thead>
            <tbody>{rows_html}</tbody>
        </table>
    </div>
    """
    # Strip indentation so Markdown does not show the HTML as a code block
    table_html = "\n".join(line.strip() for line in table_html.splitlines() if line.strip())
    st.markdown(table_html, unsafe_allow_html=True)

    # Signal history chart for selected ticker
    if selected_ticker != 'All':
        ticker_df = df[df['ticker'] == selected_ticker].copy()
        if len(ticker_df) > 1:
            ticker_df = ticker_df.sort_values('timestamp')
            fig = go.Figure()
            colors = ['#22C55E' if s == 'BUY' else '#EF4444' if s == 'SELL' else '#F59E0B' for s in ticker_df['signal']]
            fig.add_trace(go.Scatter(
                x=ticker_df['timestamp'], y=ticker_df['price'],
                mode='lines+markers', name='Price',
                line=dict(color='#3B82F6', width=2),
                marker=dict(size=10, color=colors, line=dict(width=2, color='#0B0F14')),
                hovertemplate='%{x}<br>Price: $%{y:.2f}<br>Signal: %{customdata}<extra></extra>',
                customdata=ticker_df['signal']
            ))
            fig.update_layout(
                template='plotly_dark', height=350,
                title=f"{selected_ticker} — Signal History",
                plot_bgcolor='#0B0F14', paper_bgcolor='#0B0F14',
                font=dict(color='#94A3B8', family='Inter'),
                margin=dict(l=50, r=30, t=50, b=40),
                xaxis=dict(showgrid=True, gridcolor='#263445'),
                yaxis=dict(showgrid=True, gridcolor='#263445', tickprefix='$'),
                hoverlabel=dict(bgcolor='#1B2532', bordercolor='#263445', font_family='JetBrains Mono')
            )
            st.plotly_chart(fig, width='stretch')

def render_backtest_analytics(results):
    """Render dedicated backtesting analytics section"""
    st.markdown("### Backtesting Analytics")
    st.caption("90-day walk-forward backtest: returns are in the signal's direction, so a falling price is a win for SELL. Not a guarantee of future performance.")
    
    # Aggregate backtest data across all tickers
    total_buy_signals = 0
    total_sell_signals = 0
    total_watch_signals = 0
    
    for r in results:
        bt = r['backtest']
        if bt:
            total_buy_signals += bt['BUY']['count']
            total_sell_signals += bt['SELL']['count']
            total_watch_signals += bt['WATCH']['count']
    
    # Summary cards
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(textwrap.dedent("""
        <div class="qs-metric-card">
            <div class="qs-metric-card__icon qs-metric-card__icon--buy">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><path d="M18 15l-6-6-6 6"/></svg>
            </div>
            <div class="qs-metric-card__value font-display">{:,}</div>
            <div class="qs-metric-card__label">Total BUY Signals</div>
            <div class="qs-metric-card__subtitle">Across all tickers (90-day window)</div>
        </div>
        """.format(total_buy_signals)), unsafe_allow_html=True)
    with col2:
        st.markdown(textwrap.dedent("""
        <div class="qs-metric-card">
            <div class="qs-metric-card__icon qs-metric-card__icon--sell">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><path d="M6 9l6 6 6-6"/></svg>
            </div>
            <div class="qs-metric-card__value font-display">{:,}</div>
            <div class="qs-metric-card__label">Total SELL Signals</div>
            <div class="qs-metric-card__subtitle">Across all tickers (90-day window)</div>
        </div>
        """.format(total_sell_signals)), unsafe_allow_html=True)
    with col3:
        st.markdown(textwrap.dedent("""
        <div class="qs-metric-card">
            <div class="qs-metric-card__icon qs-metric-card__icon--watch">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/></svg>
            </div>
            <div class="qs-metric-card__value font-display">{:,}</div>
            <div class="qs-metric-card__label">Total WATCH Signals</div>
            <div class="qs-metric-card__subtitle">Across all tickers (90-day window)</div>
        </div>
        """.format(total_watch_signals)), unsafe_allow_html=True)
    with col4:
        avg_wr = np.mean([r['backtest']['BUY']['win_rate'] for r in results if r['backtest'] and r['backtest']['BUY']['count'] > 0]) if any(r['backtest'] and r['backtest']['BUY']['count'] > 0 for r in results) else 0
        st.markdown(textwrap.dedent("""
        <div class="qs-metric-card">
            <div class="qs-metric-card__icon qs-metric-card__icon--strength">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="20" height="20"><path d="M13 2L3 14h9l-1 8 10-12h-9l1-8z"/></svg>
            </div>
            <div class="qs-metric-card__value font-display">{:.0f}%</div>
            <div class="qs-metric-card__label">Avg BUY Win Rate</div>
            <div class="qs-metric-card__subtitle">Mean across universe</div>
        </div>
        """.format(avg_wr)), unsafe_allow_html=True)

    # Win rate comparison chart
    st.markdown("#### Win Rate by Signal Type (Per Ticker)")
    
    chart_data = []
    for r in results:
        bt = r['backtest']
        if bt:
            chart_data.append({
                'Ticker': r['ticker'],
                'BUY Win Rate': bt['BUY']['win_rate'],
                'SELL Win Rate': bt['SELL']['win_rate'],
                'WATCH Win Rate': bt['WATCH']['win_rate'],
                'BUY Count': bt['BUY']['count'],
                'SELL Count': bt['SELL']['count'],
                'BUY Avg Return': bt['BUY']['avg_return'],
                'SELL Avg Return': bt['SELL']['avg_return'],
            })
    
    if chart_data:
        chart_df = pd.DataFrame(chart_data)
        
        # Win rate bar chart
        fig_wr = go.Figure()
        fig_wr.add_trace(go.Bar(
            x=chart_df['Ticker'], y=chart_df['BUY Win Rate'],
            name='BUY', marker_color='#22C55E', opacity=0.85,
            hovertemplate='%{x}<br>BUY Win Rate: %{y:.1f}%<br>Count: %{customdata}<extra></extra>',
            customdata=chart_df['BUY Count']
        ))
        fig_wr.add_trace(go.Bar(
            x=chart_df['Ticker'], y=chart_df['SELL Win Rate'],
            name='SELL', marker_color='#EF4444', opacity=0.85,
            hovertemplate='%{x}<br>SELL Win Rate: %{y:.1f}%<br>Count: %{customdata}<extra></extra>',
            customdata=chart_df['SELL Count']
        ))
        fig_wr.add_trace(go.Bar(
            x=chart_df['Ticker'], y=chart_df['WATCH Win Rate'],
            name='WATCH', marker_color='#F59E0B', opacity=0.85,
            hovertemplate='%{x}<br>WATCH Win Rate: %{y:.1f}%<extra></extra>'
        ))
        fig_wr.update_layout(
            template='plotly_dark', height=400, barmode='group',
            plot_bgcolor='#0B0F14', paper_bgcolor='#0B0F14',
            font=dict(color='#94A3B8', family='Inter'),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=50, r=30, t=30, b=50),
            xaxis=dict(showgrid=False, tickfont=dict(size=11)),
            yaxis=dict(showgrid=True, gridcolor='#263445', title="Win Rate (%)", tickfont=dict(size=11, family='JetBrains Mono')),
            hoverlabel=dict(bgcolor='#1B2532', bordercolor='#263445', font_family='JetBrains Mono')
        )
        st.plotly_chart(fig_wr, width='stretch')
        
        # Average return chart
        fig_ret = go.Figure()
        fig_ret.add_trace(go.Bar(
            x=chart_df['Ticker'], y=chart_df['BUY Avg Return'],
            name='BUY Avg Return', marker_color='#22C55E', opacity=0.85,
            hovertemplate='%{x}<br>BUY Avg Return: %{y:.2f}%<extra></extra>'
        ))
        fig_ret.add_trace(go.Bar(
            x=chart_df['Ticker'], y=chart_df['SELL Avg Return'],
            name='SELL Avg Return', marker_color='#EF4444', opacity=0.85,
            hovertemplate='%{x}<br>SELL Avg Return: %{y:.2f}%<extra></extra>'
        ))
        fig_ret.update_layout(
            template='plotly_dark', height=350, barmode='group',
            plot_bgcolor='#0B0F14', paper_bgcolor='#0B0F14',
            font=dict(color='#94A3B8', family='Inter'),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            margin=dict(l=50, r=30, t=30, b=50),
            xaxis=dict(showgrid=False, tickfont=dict(size=11)),
            yaxis=dict(showgrid=True, gridcolor='#263445', title="Avg Return (%)", tickfont=dict(size=11, family='JetBrains Mono')),
            hoverlabel=dict(bgcolor='#1B2532', bordercolor='#263445', font_family='JetBrains Mono')
        )
        st.plotly_chart(fig_ret, width='stretch')
        
        # Signal distribution
        st.markdown("#### Signal Distribution")
        total_signals = total_buy_signals + total_sell_signals + total_watch_signals

        fig_dist = go.Figure(data=[go.Pie(
            labels=['BUY', 'SELL', 'WATCH'],
            values=[sum(d['BUY Count'] for d in chart_data), sum(d['SELL Count'] for d in chart_data), total_watch_signals],
            hole=0.6,
            marker=dict(colors=['#22C55E', '#EF4444', '#F59E0B'], line=dict(color='#0B0F14', width=2)),
            textinfo='label+percent',
            textfont=dict(size=12, color='#F1F5F9', family='Space Grotesk'),
            hovertemplate='%{label}<br>Count: %{value}<br>%{percent}<extra></extra>'
        )])
        fig_dist.update_layout(
            template='plotly_dark', height=300, showlegend=False,
            plot_bgcolor='#0B0F14', paper_bgcolor='#0B0F14',
            font=dict(color='#94A3B8', family='Inter'),
            margin=dict(l=20, r=20, t=20, b=20),
            annotations=[dict(text=f'{total_signals:,}', x=0.5, y=0.5, font_size=24, font_family='Space Grotesk', font_weight=700, showarrow=False, font_color='#F1F5F9')]
        )
        st.plotly_chart(fig_dist, width='stretch')
    else:
        st.info("Insufficient backtest data for visualizations. Run a scan with more historical data.")

def main():
    # Initialize session state for tab tracking
    if 'active_tab' not in st.session_state:
        st.session_state.active_tab = 'overview'
    if 'scan_triggered' not in st.session_state:
        st.session_state.scan_triggered = False
    if 'toast' not in st.session_state:
        st.session_state.toast = None

    # Initialize filter state for overview
    if 'overview_search' not in st.session_state:
        st.session_state.overview_search = ""
    if 'overview_signal' not in st.session_state:
        st.session_state.overview_signal = "All"
    if 'overview_sort' not in st.session_state:
        st.session_state.overview_sort = "Strength"

    # Render navigation
    render_nav(st.session_state.active_tab)
    
    # Sidebar controls
    with st.sidebar:
        st.markdown("## ⚙️ Controls")
        
        scan_disabled = st.session_state.scan_triggered
        if st.button("🔄 Run Fresh Market Scan", type="primary", width='stretch', disabled=scan_disabled, key="sidebar_run_scan"):
            st.session_state.scan_triggered = True
            st.cache_data.clear()
            st.session_state.toast = {'type': 'info', 'message': 'Running market scan...'}
            st.rerun()
        
        if st.session_state.scan_triggered:
            st.markdown(textwrap.dedent("""
            <div class="qs-loading">
                <div class="qs-spinner"></div>
                <span>Scanning market...</span>
            </div>
            """), unsafe_allow_html=True)
        
        st.markdown("---")
        st.markdown("### Custom Tickers")
        custom_input = st.text_input(
            "Add tickers (comma-separated)",
            placeholder="e.g., SPY, QQQ, IWM",
            help="Enter additional tickers to scan alongside the default watchlist",
            label_visibility="collapsed",
            key="sidebar_custom_tickers"
        )
        
        custom_tickers = []
        if custom_input:
            custom_tickers = [t.strip().upper() for t in custom_input.split(',') if t.strip()]
        
        all_tickers = DEFAULT_TICKERS + custom_tickers
        all_tickers = list(dict.fromkeys(all_tickers))
        
        st.markdown(f"**Scanning {len(all_tickers)} tickers:**")
        st.caption(", ".join(all_tickers))
        
        st.markdown("---")
        st.markdown("### Backtest Exit")
        exit_mode = st.radio(
            "Backtest exit",
            scanner_core.EXIT_MODES,
            format_func={'fixed': 'After 5 trading days', 'stop_target': 'Stop or target first, else 5 days'}.get,
            label_visibility="collapsed",
            key="sidebar_exit_mode"
        )

        st.markdown("---")
        st.markdown("### Signal Legend")
        st.markdown(textwrap.dedent("""
        <div style="font-size: 0.8125rem; line-height: 1.8; color: var(--text-secondary);">
            <div style="display: flex; align-items: center; gap: 0.5rem;">
                <span class="qs-badge qs-badge--buy" style="font-size: 0.625rem;">BUY</span>
                <span>Trend aligned, momentum positive, volume confirmed</span>
            </div>
            <div style="display: flex; align-items: center; gap: 0.5rem; margin-top: 0.5rem;">
                <span class="qs-badge qs-badge--sell" style="font-size: 0.625rem;">SELL</span>
                <span>Trend broken, overbought, momentum negative</span>
            </div>
            <div style="display: flex; align-items: center; gap: 0.5rem; margin-top: 0.5rem;">
                <span class="qs-badge qs-badge--watch" style="font-size: 0.625rem;">WATCH</span>
                <span>Mixed signals, wait for clearer setup</span>
            </div>
        </div>
        """), unsafe_allow_html=True)

    # Run scan
    with st.spinner("Running market scan...") if not st.session_state.scan_triggered else st.container():
        results = run_full_scan(tuple(all_tickers), exit_mode)

    # Reset scan trigger after successful scan
    if st.session_state.scan_triggered:
        st.session_state.scan_triggered = False
        st.session_state.toast = {'type': 'success', 'message': f'Scan complete — {len(results)} tickers analyzed'}

    # Show toast if present
    if st.session_state.toast:
        toast = st.session_state.toast
        st.markdown(textwrap.dedent(f"""
        <div class="qs-toast qs-toast--{toast['type']}">
            {toast['message']}
        </div>
        <script>
            setTimeout(() => {{
                const toast = document.querySelector('.qs-toast');
                if (toast) toast.style.display = 'none';
            }}, 4000);
        </script>
        """), unsafe_allow_html=True)
        st.session_state.toast = None

    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "📈 Technical Charts", "📜 Signal History", "📈 Backtesting"])

    with tab1:
        render_market_status()
        render_metric_cards(results)
        
        st.markdown("### Market Overview — Ranked by Signal Strength")
        
        # Filter form above the table
        with st.form(key="overview_filter_form"):
            fcol1, fcol2, fcol3, fcol4, fcol5 = st.columns([2, 1, 1, 1, 1])
            with fcol1:
                search_text = st.text_input(
                    "🔍 Search tickers",
                    value=st.session_state.overview_search,
                    placeholder="Type to filter...",
                    label_visibility="collapsed",
                    key="overview_search_input"
                )
            with fcol2:
                signal_filter = st.selectbox(
                    "Signal",
                    ["All", "BUY", "SELL", "WATCH"],
                    index=["All", "BUY", "SELL", "WATCH"].index(st.session_state.overview_signal),
                    label_visibility="collapsed",
                    key="overview_signal_select"
                )
            with fcol3:
                sort_by = st.selectbox(
                    "Sort by",
                    ["Strength", "Ticker", "Price", "RSI", "RVOL"],
                    index=["Strength", "Ticker", "Price", "RSI", "RVOL"].index(st.session_state.overview_sort),
                    label_visibility="collapsed",
                    key="overview_sort_select"
                )
            with fcol4:
                apply_clicked = st.form_submit_button("Apply Filters", width='stretch')
            with fcol5:
                reset_clicked = st.form_submit_button("Reset", width='stretch')
        
        # Handle form actions
        if apply_clicked:
            st.session_state.overview_search = search_text
            st.session_state.overview_signal = signal_filter
            st.session_state.overview_sort = sort_by
            st.rerun()
        if reset_clicked:
            st.session_state.overview_search = ""
            st.session_state.overview_signal = "All"
            st.session_state.overview_sort = "Strength"
            st.rerun()

        # Render table with current filter state
        render_overview_table(
            results,
            search_text=st.session_state.overview_search,
            signal_filter=st.session_state.overview_signal,
            sort_by=st.session_state.overview_sort
        )

    with tab2:
        st.markdown("### Interactive Technical Charts")
        
        # Chart controls
        col1, col2, col3 = st.columns([2, 1, 1])
        with col1:
            ticker_options = [r['ticker'] for r in results]
            selected = st.selectbox("Select Stock", ticker_options, index=0, label_visibility="collapsed", key="charts_stock_selector")
        with col2:
            period = st.selectbox("Period", ["3M", "6M", "1Y", "All"], index=0, label_visibility="collapsed", key="charts_period_selector")
        with col3:
            st.markdown('<div style="height: 28px;"></div>', unsafe_allow_html=True)  # spacer
            if st.button("🔄 Refresh", width='stretch', key="charts_refresh"):
                st.cache_data.clear()
                st.rerun()
        
        if selected:
            bars = {"3M": 63, "6M": 126, "1Y": 252, "All": 504}[period]
            render_chart_tab(selected, results, bars)

    with tab3:
        render_signal_history()

    with tab4:
        render_backtest_analytics(results)

    # Footer
    st.markdown(textwrap.dedent("""
    <footer class="qs-footer">
        <div class="qs-footer__text">
            <strong>Quant Stock Scanner</strong> — Quantitative equity analysis platform<br>
            Data from Yahoo Finance, with Finnhub, FMP and Alpha Vantage when configured · Technical indicators computed locally
        </div>
        <div class="qs-footer__text" style="margin-top: 0.5rem; font-size: 0.6875rem;">
            <strong>Disclaimer:</strong> This tool provides quantitative analysis based on historical data and technical indicators.
            It does not constitute personalized financial advice. Past performance is not indicative of future results.
            Always conduct your own research and consult a qualified financial advisor before making investment decisions.
        </div>
        <div class="qs-footer__links">
            <a href="#">GitHub Repository</a>
            <a href="#">Documentation</a>
            <a href="#">Methodology</a>
            <a href="#">API Reference</a>
        </div>
    </footer>
    """), unsafe_allow_html=True)

    # Update last updated timestamp in sidebar
    st.sidebar.markdown("---")
    st.sidebar.caption(f"Last updated: {datetime.now(pytz.timezone('America/New_York')).strftime('%Y-%m-%d %H:%M:%S %z')}")

if __name__ == '__main__':
    main()