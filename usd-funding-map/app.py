"""USD Funding Map — responsive Streamlit research dashboard."""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from html import escape

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from funding_data import (
    REGISTRY, EPISODES, market_today, fetch_series, snapshot, spread_series,
)

st.set_page_config(page_title="USD Funding Map", page_icon="💵", layout="wide",
                   initial_sidebar_state="collapsed")

st.html("""
<style>
:root { --bg:#111414; --panel:#191d1d; --line:#353d3b; --muted:#a3afab;
        --ink:#e8eee9; --green:#77d8aa; --red:#fa7975; --amber:#e7bb70; }
.stApp, [data-testid="stAppViewContainer"] { background:var(--bg); color:var(--ink); }
[data-testid="stWidgetLabel"], [data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"] {color:var(--ink);}
[data-testid="stCaptionContainer"] {color:var(--muted);}
[data-baseweb="select"] > div, [data-baseweb="input"] > div {background-color:var(--panel);color:var(--ink);}
[data-baseweb="select"] span, [data-baseweb="input"] input {color:var(--ink);}
[data-testid="stHeader"] { background:rgba(17,20,20,.88); }
[data-testid="stMainBlockContainer"] { max-width:1600px; padding:2.3rem 3.2rem 3rem; }
h1,h2,h3,.mono,.eyebrow,.section-tag,.node-value,.tag,.delta,.rate-value {
 font-family:ui-monospace,SFMono-Regular,Consolas,"Liberation Mono",monospace !important;
}
.eyebrow,.section-tag,.tag {font-size:.70rem; letter-spacing:.15em; text-transform:uppercase;}
.eyebrow {color:var(--green); display:flex; align-items:center; gap:9px;}
.live-dot {width:8px;height:8px;background:var(--green);border-radius:50%;box-shadow:0 0 12px #77d8aa66;}
.hero {border-bottom:1px solid var(--line); padding:12px 0 20px; margin-bottom:12px;}
.hero h1 {font-size:clamp(2rem,4.2vw,4.3rem); letter-spacing:-.055em; line-height:1.05;
 margin:12px 0 9px; color:var(--ink); font-weight:750;}
.hero p {color:var(--muted);font-size:1rem;margin:0;max-width:850px;}
.section-head {display:flex; align-items:baseline; gap:12px; border-bottom:1px solid var(--line);
 padding:9px 0; margin:13px 0 12px;}
.section-tag {color:var(--green); white-space:nowrap;}
.section-head strong {font-family:ui-monospace,Consolas,monospace;font-size:1.12rem;color:var(--ink);}
.section-head small {color:var(--muted);font-size:.78rem;margin-left:auto;text-align:right;}
.map-panel {background:var(--panel);border:1px solid var(--line);padding:20px;border-radius:8px;}
.map-hub {border:1px solid #63766e;background:#202a26;border-radius:5px;padding:11px 15px;
 text-align:center;font-family:ui-monospace,Consolas,monospace;font-weight:700;letter-spacing:.06em;}
.map-hub small {display:block;color:var(--muted);font-family:inherit;font-weight:400;font-size:.72rem;margin-top:3px;}
.connector {height:22px;border-bottom:1px solid #52635b;position:relative;margin:0 12.5% 12px;}
.connector:before {content:"";position:absolute;left:50%;top:0;height:22px;border-left:1px solid #52635b;}
.nodes {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;}
.node {position:relative;background:#202524;border:1px solid var(--line);border-top:2px solid #65736d;
 border-radius:5px;padding:13px;min-width:0;}
.node:before {content:"";position:absolute;top:-14px;left:50%;height:12px;border-left:1px solid #52635b;}
.node.up {border-top-color:var(--green)} .node.down {border-top-color:var(--red)}
.tag {color:var(--muted);letter-spacing:.09em;font-size:.65rem;}
.node-title {font-weight:650;font-size:.95rem;margin:6px 0;min-height:2.7em;line-height:1.35;}
.node-value {font-size:clamp(1.1rem,2.15vw,2rem);font-weight:700;letter-spacing:-.06em;white-space:nowrap;}
.delta {font-size:.78rem;margin:5px 0;} .up-text{color:var(--green)} .down-text{color:var(--red)}
.flat-text{color:var(--muted)} .meta {font-size:.72rem;color:var(--muted);line-height:1.5;margin-top:7px;}
.legend {display:flex;flex-wrap:wrap;gap:10px 20px;color:var(--muted);font-size:.76rem;margin-top:14px;}
.legend b {font-family:ui-monospace,Consolas,monospace;}
.rate-grid {display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;}
.rate-card {background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:14px;}
.rate-value {font-size:1.65rem;font-weight:700;letter-spacing:-.05em;margin-top:5px;}
.note {color:var(--muted);font-size:.79rem;line-height:1.5;margin:8px 0;}
.spread {border-left:2px solid var(--amber);padding:10px 12px;background:#23231d;margin:10px 0;
 color:var(--ink);font-size:.88rem;border-radius:3px;}
.spread b {color:var(--amber);font-family:ui-monospace,Consolas,monospace;}
.footer {border-top:1px solid var(--line);padding-top:14px;color:var(--muted);font-size:.76rem;}
[data-testid="stWidgetLabel"] p {color:var(--muted);font-size:.8rem;}
@media(max-width:850px) {
 [data-testid="stMainBlockContainer"] {padding:1.5rem 1rem 2rem;}
 .nodes {grid-template-columns:repeat(2,minmax(0,1fr));}
 .connector,.node:before {display:none;} .map-hub {margin-bottom:12px;}
 .node-title {min-height:0;} .section-head small {display:none;}
}
@media(max-width:480px) {
 .rate-grid {grid-template-columns:1fr;} .map-panel {padding:10px;}
 .nodes {gap:6px;} .node {padding:9px;} .node-value {font-size:1.05rem;}
}
</style>
""")

st.html("""
<header class="hero">
 <div class="eyebrow"><span class="live-dot"></span> Monetary plumbing / Research terminal</div>
 <h1>USD Funding Map</h1>
 <p>Explore Federal Reserve balances and overnight funding rates across key market episodes.</p>
</header>
""")

today = market_today()
if "selected_day" not in st.session_state:
    st.session_state.selected_day = today


def apply_episode():
    selected = st.session_state.episode
    value = EPISODES[selected]
    st.session_state.selected_day = date.fromisoformat(value) if value else market_today()


left, right = st.columns([3, 1], gap="medium")
with left:
    st.selectbox("Market episode", list(EPISODES), key="episode", on_change=apply_episode)
with right:
    st.date_input("As of (New York date)", min_value=date(2015, 1, 1), max_value=today,
                  key="selected_day")
asof = st.session_state.selected_day
st.caption(f"VIEW DATE  /  {asof:%d %b %Y}  ·  Observations filtered by estimated publication lag")


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def cached_fetch_all():
    data, errors = {}, {}
    with ThreadPoolExecutor(max_workers=7) as pool:
        futures = {pool.submit(fetch_series, cfg): key for key, cfg in REGISTRY.items()}
        for future in as_completed(futures):
            key = futures[future]
            try:
                data[key] = future.result()
            except Exception as exc:
                errors[key] = str(exc)
    return data, errors


with st.spinner("Loading FRED observations…"):
    data, errors = cached_fetch_all()
if errors:
    st.warning("Some FRED series could not be loaded. Available series are still shown.")
    if st.button("Retry data connection"):
        cached_fetch_all.clear()
        st.rerun()
    with st.expander("Data connection details"):
        for key, error in errors.items():
            st.write(f"{REGISTRY[key].fred}: {error}")
if not data:
    st.error("No FRED data available. Please try again later.")
    st.stop()

snaps = {key: snapshot(data[key], cfg, asof) if key in data else None
         for key, cfg in REGISTRY.items()}


def section(number, title, detail):
    st.html(f'<div class="section-head"><span class="section-tag">{number}</span>'
            f'<strong>{escape(title)}</strong><small>{escape(detail)}</small></div>')


def direction(change):
    return "up" if change is not None and change > 0 else "down" if change is not None and change < 0 else "flat"


def balance_node(key):
    cfg, sn = REGISTRY[key], snaps[key]
    if sn is None:
        return f'<div class="node"><div class="tag">{escape(cfg.group)}</div><div class="node-title">{escape(cfg.label)}</div><div class="meta">No observation available</div></div>'
    change = sn["change"]
    trend = direction(change)
    change_text = f"{change:+,.1f}bn" if change is not None else "n/a"
    z_text = f"{sn['z']:+.1f}" if sn["z"] is not None else "n/a"
    return f"""<div class="node {trend}">
      <div class="tag">{escape(cfg.group)} · {cfg.clock}</div>
      <div class="node-title">{escape(cfg.label)}</div>
      <div class="node-value">${sn['value']:,.1f}bn</div>
      <div class="delta {trend}-text">Δ {change_text}</div>
      <div class="meta">Obs {sn['obs']:%d %b %Y}<br>{sn['age']}d old · z {z_text}<br>{cfg.fred}</div>
    </div>"""


section("01 / Balance sheet", "Fed liability map", "Selected balances · $ billions")
nodes = "".join(balance_node(key) for key in ("reserves", "tga", "foreign", "onrrp"))
st.html(f"""
<div class="map-panel">
 <div class="map-hub">FEDERAL RESERVE
 <small>Selected liability balances</small></div>
 <div class="connector"></div><div class="nodes">{nodes}</div>
 <div class="legend"><span><b class="up-text">●</b> Increase</span>
 <span><b class="down-text">●</b> Decrease</span><span><b>●</b> No change / unavailable</span>
 <span>Δ = change since previous observation</span></div>
</div>
""")
st.caption("Connections indicate accounting relationships. These balances do not identify actual transfers and do not sum to the full Fed balance sheet.")

section("02 / Money markets", "Overnight funding rates", "Rates in percent · changes in basis points")
rate_cards = []
for key in ("sofr", "effr", "iorb"):
    cfg, sn = REGISTRY[key], snaps[key]
    if sn is None:
        rate_cards.append(f'<div class="rate-card"><div class="tag">{cfg.group}</div><b>{cfg.label}</b><div class="meta">No data</div></div>')
        continue
    delta = sn["change"]
    trend = direction(delta)
    delta_text = f"{delta * 100:+.0f} bp" if delta is not None else "n/a"
    rate_cards.append(f"""<div class="rate-card"><div class="tag">{cfg.group} · {cfg.label}</div>
      <div class="rate-value">{sn['value']:.2f}%</div>
      <div class="delta {trend}-text">Δ {delta_text}</div>
      <div class="meta">Obs {sn['obs']:%d %b %Y} · {cfg.fred}</div></div>""")
st.html('<div class="rate-grid">' + "".join(rate_cards) + '</div>')

spreads = {"SOFR − EFFR": spread_series(snaps, "sofr", "effr"),
           "SOFR − IORB": spread_series(snaps, "sofr", "iorb")}
spread_html = ""
for label, series in spreads.items():
    if not series.empty:
        spread_html += f'<div class="spread"><b>{label} &nbsp; {series.iloc[-1]:+.0f} bp</b> · matched obs {series.index[-1]:%d %b %Y}</div>'
if spread_html:
    st.html(spread_html)

section("03 / Research view", "Historical observations", "Data available by selected date, approximately")
chart_keys = [key for key in REGISTRY if snaps[key] is not None]
if chart_keys:
    chosen = st.selectbox("Indicator", chart_keys, format_func=lambda key: REGISTRY[key].label)
    periods = {"3 months": 3, "1 year": 12, "3 years": 36, "All history": None}
    period = st.radio("Chart range", list(periods), index=1, horizontal=True)
    hist = snaps[chosen]["hist"]
    months = periods[period]
    if months:
        hist = hist.loc[hist.index >= pd.Timestamp(asof) - pd.DateOffset(months=months)]
    cfg = REGISTRY[chosen]
    if hist.empty:
        st.info("No observations in this range.")
    else:
        fig = go.Figure(go.Scatter(x=hist.index, y=hist.values, mode="lines",
                                   line=dict(color="#77d8aa", width=2),
                                   fill="tozeroy" if cfg.unit == "$bn" else None,
                                   fillcolor="rgba(119,216,170,0.08)",
                                   hovertemplate="%{x|%d %b %Y}<br>%{y:,.2f}<extra></extra>"))
        fig.update_layout(template="plotly_dark", paper_bgcolor="#191d1d", plot_bgcolor="#191d1d",
                          height=340, margin=dict(l=12, r=12, t=18, b=12),
                          xaxis=dict(showgrid=False), yaxis=dict(title=cfg.unit, gridcolor="#303735"),
                          hovermode="x unified")
        st.plotly_chart(fig, use_container_width=True)
    sn = snaps[chosen]
    z = f"{sn['z']:+.1f}" if sn["z"] is not None else "n/a"
    st.caption(f"{cfg.description}  |  Latest change z-score: {z}  |  Reference: up to "
               f"{104 if cfg.clock == 'weekly' else 252} prior changes.")
    with st.expander("View observations"):
        table = snaps[chosen]["hist"].tail(250).rename(cfg.label).to_frame()
        table.index.name = "Observation date"
        st.dataframe(table.sort_index(ascending=False), use_container_width=True)
        st.download_button("Download CSV", table.to_csv().encode(), file_name=f"{cfg.fred}.csv", mime="text/csv")

st.html("""<div class="footer">SOURCE / FRED · Federal Reserve Bank of St. Louis<br>
Latest data vintage. Publication lags are approximate calendar days. Historical revisions and holiday schedules are not fully accounted for. Daily and weekly observations may have different dates.</div>""")
