"""Primary dealer repo financing dashboard — weekly observation dates."""
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
from dealer_repo_data import MARKETS, fetch_financing, fetch_context

st.set_page_config(page_title="Primary Dealer Repo | VeriDelisi", layout="wide")

# ---------------------------- Top nav (your template) -----------------
cols = st.columns(12)
with cols[0]:
    st.page_link("streamlit_app.py", label="🏠 Home")
with cols[1]:
    st.page_link("pages/01_Reserves.py", label="🌍 Reserves")
with cols[2]:
    st.page_link("pages/01_FDIC.py", label="🏦 FDIC")
with cols[3]:
    st.page_link("pages/01_Repo.py", label="🔄 Repo")
with cols[4]:
    st.page_link("pages/01_Repo2.py", label="♻️ Repo 2")
with cols[5]:
    st.page_link("pages/01_TGA.py", label="🏛️ TGA")
with cols[6]:
    st.page_link("pages/01_PublicBalance.py", label="📊 P.Balance")
with cols[7]:
    st.page_link("pages/01_Interest.py", label="📈 Rates")
with cols[8]:
    st.page_link("pages/01_Desk.py", label="🛰️ Desk")
with cols[9]:
    st.page_link("pages/01_Yield.py", label="🌍 Yield")
with cols[10]:
    st.page_link("pages/01_Eurodollar.py", label="💡 Eurodollar")
with cols[11]:
    st.page_link("pages/01_USD_Funding_Map.py", label="🗺️ Map")

# ---------------------------- STOP Expanded -----------------
st.markdown(
    """
<style>
    [data-testid="stSidebarNav"] {display: none;}
    section[data-testid="stSidebar"][aria-expanded="true"]{display: none;}
</style>
""",
    unsafe_allow_html=True,
)

BLUE, RED, INK = "#2563eb", "#dc5555", "#173b54"
PALETTE = ["#2563eb", "#dc5555", "#009e73", "#b8860b"]
CONFIG = {"displaylogo": False, "scrollZoom": True, "displayModeBar": True}

@st.cache_data(ttl=3600, show_spinner=False)
def load_financing():
    return fetch_financing()

@st.cache_data(ttl=3600, show_spinner=False)
def load_context(dates):
    return fetch_context(pd.DatetimeIndex(dates))

def fmt(value, suffix="B"):
    return "—" if pd.isna(value) else f"${value:,.2f}{suffix}"

def change(value):
    return None if pd.isna(value) else f"{value:+,.2f}B vs prior week"

def style(fig, title, ytitle="USD billions", time_axis=True, height=370):
    fig.update_layout(title=dict(text=title, x=0, font=dict(size=17, color=INK)),
                      template="plotly_white", height=height,
                      margin=dict(l=20,r=20,t=65,b=25), hovermode="x unified" if time_axis else "closest",
                      legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom"),
                      yaxis=dict(title=ytitle, gridcolor="#e7edf2", zerolinecolor="#aab7c4"),
                      dragmode="zoom")
    if time_axis:
        fig.update_xaxes(type="date", showgrid=False, rangeslider=dict(visible=True, thickness=.09))
    return fig

def line_chart(frame, cols, title, ytitle="USD billions"):
    fig=go.Figure()
    for i,col in enumerate(cols):
        fig.add_trace(go.Scatter(x=frame.index, y=frame[col], name=col,
                                 mode="lines+markers", marker=dict(size=4),
                                 line=dict(width=2.2,color=PALETTE[i%len(PALETTE)]),
                                 connectgaps=False,hovertemplate="%{y:,.2f}<extra>%{fullData.name}</extra>"))
    return style(fig,title,ytitle)

def bar_snapshot(row, title):
    fig=go.Figure()
    for side,color in [("Repo",BLUE),("Reverse repo",RED)]:
        vals=[row[f"{side} | {market}"] for market in MARKETS]
        fig.add_trace(go.Bar(x=list(MARKETS),y=vals,name=side,marker_color=color,
                             hovertemplate="%{y:,.2f}B<extra>%{fullData.name}</extra>"))
    fig.update_layout(barmode="group")
    return style(fig,title,time_axis=False)

def net_snapshot(row):
    vals=[row[f"Net | {market}"] for market in MARKETS]
    fig=go.Figure(go.Bar(x=list(MARKETS),y=vals,
        marker_color=[BLUE if pd.notna(v) and v>=0 else RED for v in vals],
        text=[f"{v:+,.1f}" if pd.notna(v) else "" for v in vals],textposition="outside",
        hovertemplate="%{x}: %{y:,.2f}B<extra></extra>"))
    return style(fig,"Net financing by market",time_axis=False)

def show(fig,key):
    st.plotly_chart(fig,use_container_width=True,config=CONFIG,key=key)

st.title("Primary Dealer Repo Operations")
st.caption("[New York Fed primary dealer statistics](https://www.newyorkfed.org/markets/counterparties/primary-dealers-statistics) · Treasury collateral (excluding TIPS) · Weekly outstanding financing positions")
try:
    with st.spinner("Loading official weekly financing data…"):
        df=load_financing()
except Exception:
    st.error("The New York Fed financing series could not be retrieved. Please try refreshing.")
    if st.button("Refresh data"):
        load_financing.clear()
        st.rerun()
    st.stop()

complete=df.dropna(subset=["Repo","Reverse repo"])
if complete.empty:
    st.warning("No complete financing observations are available.")
    st.stop()
latest=complete.index[-1]
snapshot=complete.loc[latest]
obs,refresh=st.columns([4,1])
with obs:
    st.markdown(f"**Latest complete observation:** {latest:%B %d, %Y}")
    st.caption("Reporting dates are weekly; publication normally follows the next week. The exact publication timestamp is not supplied by this series endpoint.")
    if df.index[-1]>latest:
        st.warning(f"Newer observations through {df.index[-1]:%b %d, %Y} are incomplete and excluded from the snapshot.")
with refresh:
    if st.button("↻ Refresh data",use_container_width=True):
        load_financing.clear()
        load_context.clear()
        st.rerun()

st.subheader("Financing overview")
a,b,c,d=st.columns(4)
a.metric("Gross repo",fmt(snapshot.Repo),change(snapshot["Weekly change | Repo"]),delta_color="off")
b.metric("Gross reverse repo",fmt(snapshot["Reverse repo"]),change(snapshot["Weekly change | Reverse repo"]),delta_color="off")
c.metric("Net repo financing",fmt(snapshot["Net repo"]),change(snapshot["Weekly change | Net repo"]),delta_color="off")
ratio=snapshot["Repo / reverse repo"]
d.metric("Repo / reverse repo",f"{ratio:.2f}×" if pd.notna(ratio) else "—")
st.caption("Repo = cash borrowing; reverse repo = cash lending, from the primary dealer perspective. Positive net repo indicates net cash borrowing in the covered financing categories, not the dealer community's total cash position.")

st.divider()
st.subheader("Market composition")
left,right=st.columns(2)
with left: show(bar_snapshot(snapshot,"Repo and reverse repo by venue"),"repo_market_gross")
with right: show(net_snapshot(snapshot),"repo_market_net")
table=pd.DataFrame({"Market":list(MARKETS),
    "Repo ($bn)":[snapshot[f"Repo | {m}"] for m in MARKETS],
    "Reverse repo ($bn)":[snapshot[f"Reverse repo | {m}"] for m in MARKETS],
    "Net repo ($bn)":[snapshot[f"Net | {m}"] for m in MARKETS]})
st.dataframe(table,hide_index=True,use_container_width=True,column_config={col:st.column_config.NumberColumn(format="%.2f") for col in table.columns[1:]})

st.divider()
st.subheader("Historical financing")
preset=st.radio("History",["Since Jan 2025","Last 12 months","Last 6 months","All available","Custom"],
                horizontal=True,label_visibility="collapsed",key="repo_period")
earliest=df.index[0]
starts={"Since Jan 2025":pd.Timestamp("2025-01-01"),"Last 12 months":latest-pd.DateOffset(years=1),
        "Last 6 months":latest-pd.DateOffset(months=6),"All available":earliest}
start=max(earliest,starts.get(preset,earliest))
end=df.index[-1]
if preset=="Custom":
    dates=st.date_input("Observation range",(start.date(),end.date()),min_value=earliest.date(),max_value=end.date())
    if len(dates)!=2:
        st.info("Choose both a start date and an end date.")
        st.stop()
    start,end=map(pd.Timestamp,dates)
view=df.loc[start:end]
if view.empty:
    st.info("No weekly observations in this date range.")
    st.stop()
st.caption(f"{view.index[0]:%b %d, %Y} – {view.index[-1]:%b %d, %Y} · Drag the chart or range slider to zoom; double-click to reset.")

left,right=st.columns(2)
with left: show(line_chart(view,["Repo","Reverse repo"],"Gross financing positions"),"repo_history_gross")
with right: show(line_chart(view,["Net repo"],"Net repo financing"),"repo_history_net")
left,right=st.columns(2)
with left:
    weekly=view["Weekly change | Net repo"]
    fig=go.Figure(go.Bar(x=view.index,y=weekly,marker_color=[BLUE if pd.notna(v) and v>=0 else RED for v in weekly],
                         hovertemplate="%{y:+,.2f}B<extra></extra>"))
    show(style(fig,"Weekly change in net repo"),"repo_weekly_change")
with right:
    show(line_chart(view,["Repo / reverse repo"],"Repo-to-reverse-repo ratio","Ratio"),"repo_ratio")
side=st.radio("Breakdown",["Repo","Reverse repo","Net"],horizontal=True,key="repo_history_side")
venue=view[[f"{side} | {m}" for m in MARKETS]].rename(columns={f"{side} | {m}":m for m in MARKETS})
show(line_chart(venue,list(MARKETS),f"{side} financing by market"),"repo_market_history")

st.subheader("Baseline comparison")
baseline_type=st.radio("Compare latest complete observation with",["One year earlier","January 1, 2025"],horizontal=True)
anchor=latest-pd.DateOffset(years=1) if baseline_type=="One year earlier" else pd.Timestamp("2025-01-01")
eligible=complete.loc[:anchor]
if eligible.empty:
    st.info("No complete observation available on or before the selected baseline.")
else:
    baseline=eligible.iloc[-1]
    st.caption(f"Baseline: {baseline.name:%B %d, %Y} · latest: {latest:%B %d, %Y}")
    measures=["Repo","Reverse repo","Net repo"]
    comparison=pd.DataFrame({"Measure":measures,"Baseline ($bn)":[baseline[m] for m in measures],
        "Latest ($bn)":[snapshot[m] for m in measures],"Change ($bn)":[snapshot[m]-baseline[m] for m in measures]})
    fig=go.Figure(go.Bar(x=comparison.Measure,y=comparison["Change ($bn)"],
        marker_color=[BLUE if v>=0 else RED for v in comparison["Change ($bn)"]],
        text=comparison["Change ($bn)"].round(2),textposition="outside"))
    show(style(fig,"Change since selected baseline",time_axis=False,height=300),"repo_baseline")
    st.dataframe(comparison,hide_index=True,use_container_width=True,
                 column_config={col:st.column_config.NumberColumn(format="%.2f") for col in comparison.columns[1:]})
    with st.expander("Baseline market breakdown"):
        market_comparison=pd.DataFrame({"Market":list(MARKETS)})
        for side in ("Repo","Reverse repo","Net"):
            market_comparison[f"{side} baseline ($bn)"]=[baseline[f"{side} | {m}"] for m in MARKETS]
            market_comparison[f"{side} change ($bn)"]=[snapshot[f"{side} | {m}"]-baseline[f"{side} | {m}"] for m in MARKETS]
        st.dataframe(market_comparison,hide_index=True,use_container_width=True,
                     column_config={col:st.column_config.NumberColumn(format="%.2f") for col in market_comparison.columns[1:]})


st.divider()
st.subheader("Funding pressure indicators")
st.caption("Compare weekly dealer financing and the SOFR–IORB spread on the same reporting dates.")
context_period=st.radio("Comparison period",["2026","Selected history"],horizontal=True,key="repo_context_period")
context_view=df.loc["2026-01-01":"2026-12-31"] if context_period=="2026" else view
if st.checkbox("Load SOFR–IORB and Treasury positions",value=True,key="repo_context"):
    if context_view.empty:
        st.info("No dealer observations are available for this comparison period.")
    else:
        try:
            with st.spinner("Loading official comparison series…"):
                context=load_context(tuple(context_view.index))
            joined=context_view.join(context)
            fig=go.Figure()
            green="#00876c"
            fig.add_trace(go.Scatter(x=joined.index,y=joined["Net repo"],name="Net repo (USD bn)",
                mode="lines+markers",marker=dict(size=5),line=dict(color=BLUE,width=2.4),
                connectgaps=False,hovertemplate="%{y:,.2f}B<extra>Net repo</extra>"))
            fig.add_trace(go.Scatter(x=joined.index,y=joined["Repo / reverse repo"],name="Repo / reverse repo (×)",
                yaxis="y2",mode="lines+markers",marker=dict(size=4),line=dict(color=green,width=2),
                connectgaps=False,hovertemplate="%{y:.3f}×<extra>Repo / reverse repo</extra>"))
            fig.add_trace(go.Scatter(x=joined.index,y=joined["SOFR − IORB (bps)"],name="SOFR − IORB (bps)",
                yaxis="y3",mode="lines+markers",marker=dict(size=5),line=dict(color=RED,width=2.4),
                connectgaps=False,hovertemplate="%{y:+.1f} bps<extra>SOFR − IORB</extra>"))
            style(fig,"Net repo, repo/reverse repo ratio and SOFR–IORB",height=480)
            fig.update_layout(
                margin=dict(l=65,r=110,t=80,b=35),
                legend=dict(orientation="h",y=1.04,x=0,yanchor="bottom"),
                xaxis=dict(domain=[0,.84]),
                yaxis=dict(title=dict(text="Net repo (USD bn)",font=dict(color=BLUE)),
                           tickfont=dict(color=BLUE),fixedrange=False),
                yaxis2=dict(title=dict(text="Ratio (×)",font=dict(color=green)),tickfont=dict(color=green),
                            overlaying="y",anchor="free",position=.84,side="right",
                            showgrid=False,zeroline=False,tickformat=".2f",fixedrange=False),
                yaxis3=dict(title=dict(text="SOFR − IORB (bps)",font=dict(color=RED)),tickfont=dict(color=RED),
                            overlaying="y",anchor="free",position=1,side="right",
                            showgrid=False,zeroline=False,ticksuffix=" bps",fixedrange=False))
            fig.add_shape(type="line",xref="paper",x0=0,x1=.84,yref="y3",y0=0,y1=0,
                          line=dict(color="#aab7c4",width=1,dash="dot"),layer="below")
            show(fig,"repo_context_combined")
            st.caption("Blue = net repo (left axis); green = repo/reverse repo ratio (inner right axis); red = SOFR–IORB (outer right axis). The three axes use different units and scales; compare timing, not visual amplitudes.")
            st.caption("SOFR–IORB is matched on the exact weekly dealer observation date. Holidays and missing values remain missing. These are descriptive comparisons, not causal evidence or point-in-time forecasts.")
            aligned=joined[["Net repo","Repo / reverse repo","SOFR − IORB (bps)"]].dropna()
            if len(aligned)>2:
                r=aligned.corr()["SOFR − IORB (bps)"]
                a,b,c=st.columns(3)
                a.metric("Net repo vs spread (Pearson r)",f'{r["Net repo"]:.3f}' if pd.notna(r["Net repo"]) else "—")
                b.metric("Repo ratio vs spread (Pearson r)",f'{r["Repo / reverse repo"]:.3f}' if pd.notna(r["Repo / reverse repo"]) else "—")
                c.metric("Common matched observations",str(len(aligned)))
            with st.expander("Net Treasury positions comparison"):
                show(line_chart(joined,["Net repo","Net Treasury positions"],"Financing and net Treasury positions"),"repo_context_positions")
            st.download_button("Download financing and comparison series (CSV)",joined.to_csv(index_label="date"),
                               "dealer_repo_funding_context.csv","text/csv",key="repo_context_csv")
        except Exception:
            st.warning("Comparison series are temporarily unavailable. The core financing data and charts remain available.")

st.download_button("Download selected weekly financing data (CSV)",view.to_csv(index_label="date"),
                   "primary_dealer_repo_weekly.csv","text/csv",key="repo_financing_csv")

st.divider()
st.subheader("Methodology")
with st.expander("Data sources, definitions and interpretation",expanded=False):
    st.markdown("""
### Scope and sources
- **Primary source:** [Federal Reserve Bank of New York — Primary Dealer Statistics](https://www.newyorkfed.org/markets/counterparties/primary-dealers-statistics).
- **API:** [NY Fed Markets Data APIs](https://markets.newyorkfed.org/static/docs/markets-api.html). The dashboard reads the twelve selected series directly from the SBN2024 reporting structure (July 2024 onward), not from spreadsheets or scraped charts.
- **Coverage:** U.S. Treasury securities, excluding TIPS, in the reported repo and reverse repo categories. These are aggregated primary dealer financing balances, not total U.S. repo market activity or direct Federal Reserve repo operations. Other collateral classes and other financing instruments are excluded.
- **Frequency:** weekly reporting observation dates, normally Wednesday. The NY Fed normally releases the previous week's data on Thursday; observation dates are not release dates. Values may be revised.
- **Units:** the source financing amounts are reported in USD millions; divided by 1,000 to display USD billions.

### Market segments and calculations
| Market | Repo (securities out) | Reverse repo (securities in) |
|---|---|---|
| Uncleared bilateral | PDSORA-UBGUTSET + PDSORA-UBSUTSET | PDSIRRA-UBGUTSET + PDSIRRA-UBSUTSET |
| Cleared bilateral | PDSORA-CBGUTSET + PDSORA-CBSUTSET | PDSIRRA-CBGUTSET + PDSIRRA-CBSUTSET |
| Tri-party | PDSORA-TRIGUTSET | PDSIRRA-TRIGUTSET |
| GCF | PDSORA-GCFUTSET | PDSIRRA-GCFUTSET |

- **Repo:** cash borrowing against securities from the dealer perspective.
- **Reverse repo:** cash lending against securities from the dealer perspective.
- **Gross repo / reverse repo:** the sum of the four respective market categories, combining general and specified collateral where separately reported.
- **Net repo:** gross repo minus gross reverse repo. Positive values indicate net cash borrowing within the covered categories; negative values indicate net cash lending. This difference is not the dealer's total funding requirement or outright securities inventory.
- **Net repo by market:** repo minus reverse repo in each venue; the four values sum to the covered net repo total when all components are available.
- **Weekly change:** current observation minus the observation exactly seven calendar days before; unavailable if either is missing.
- **Repo-to-reverse-repo ratio:** gross repo divided by gross reverse repo. Undefined if gross reverse repo is zero or missing.
- **Baseline comparison:** the latest complete weekly observation compared with the nearest complete observation on or before the chosen anchor. The actual baseline date is displayed.

### Funding pressure indicators
- **Primary dealer net Treasury positions:** NY Fed series PDPOSGST-TOT. Net outright positions in Treasury securities excluding TIPS; includes when-issued positions. Not equivalent to gross holdings or collateral pledged.
- **SOFR:** [NY Fed secured reference rates API](https://www.newyorkfed.org/markets/reference-rates/sofr), daily volume-weighted median Treasury repo rate.
- **IORB:** [FRED IORB](https://fred.stlouisfed.org/series/IORB), the administered interest rate on reserve balances.
- **SOFR − IORB:** (SOFR percent minus IORB percent) multiplied by 100, in basis points, matched to the exact dealer observation date. No interpolation or forward-fill. The matched dates are not a real-time information set because dealer statistics are released with a lag. The 2026 comparison defaults to the calendar year; each series uses its own labeled axis. Pearson correlations are calculated on common, non-missing observations only. They are descriptive and do not control for policy regimes or serial dependence.

### Interpretation and limitations
The outstanding stock of dealer financing is different from daily repo transaction volume. Gross repo can rise alongside gross reverse repo when dealers expand matched-book intermediation. A rise in net repo can indicate greater net funding through the covered markets, but cannot separately identify cash supply, cash demand, collateral scarcity, dealer balance-sheet constraints or causal effects on rates. The same security or financing chain may appear across different dealer balance sheets. Gross repo and reverse repo therefore should not be added and interpreted as unique market volume. Missing reporting components remain missing rather than being treated as zero; the latest snapshot uses the most recent date with all twelve components. Charts are descriptive, aggregate and subject to reporting revisions.
""")

st.markdown("---")
st.markdown("""<div style="text-align:center;color:#64748b;font-size:.95rem;padding:20px 0;">
<a href="https://veridelisi.substack.com/">Veri Delisi</a> 🚀<br>
<em>Engin Yılmaz • Amherst • September 2025</em></div>""",unsafe_allow_html=True)
