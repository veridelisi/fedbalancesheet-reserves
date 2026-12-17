"""USD funding map, v1.  Run:  pip install streamlit pandas requests  ->  streamlit run app.py"""
import io
from datetime import date

import pandas as pd
import requests
import streamlit as st

# REGISTRY: add an arrow by adding a row.
# lag = approximate days between the observation date and its publication
REGISTRY = {
    "reserves": dict(label="Bank reserves", fred="WRBWFRBL", kind="usd", lag=1, clock="weekly", src="Banks"),
    "tga":      dict(label="Treasury General Account", fred="WDTGAL", kind="usd", lag=1, clock="weekly", src="US Treasury"),
    "foreign":  dict(label="Foreign repo pool", fred="WLRRAFOIAL", kind="usd", lag=1, clock="weekly", src="Foreign official"),
    "onrrp":    dict(label="ON RRP", fred="RRPONTSYD", kind="usd", lag=0, clock="daily", src="MMFs and others"),
    "sofr":     dict(label="SOFR", fred="SOFR", kind="rate", lag=1, clock="daily"),
    "effr":     dict(label="EFFR", fred="EFFR", kind="rate", lag=1, clock="daily"),
}


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def load(series_id, kind):
    r = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv",
                     params={"id": series_id}, timeout=30)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), na_values=".")
    s = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").values,
                  index=pd.to_datetime(df.iloc[:, 0])).dropna()
    # FRED mixes millions and billions across these series; show all in $bn
    if kind == "usd" and s.max() > 100_000:
        s = s / 1000
    return s


def snapshot(s, cfg, asof):
    known = s[s.index + pd.Timedelta(days=cfg["lag"]) <= asof]
    if known.empty:
        return None
    diff = known.diff().dropna()
    hist = diff.iloc[:-1].tail(104 if cfg["clock"] == "weekly" else 252)
    z = None
    if len(hist) > 20 and hist.std() > 0:
        z = (diff.iloc[-1] - hist.mean()) / hist.std()
    return dict(value=known.iloc[-1], change=diff.iloc[-1] if len(diff) else None,
                z=z, obs=known.index[-1], age=(asof - known.index[-1]).days, hist=known)


st.set_page_config(page_title="USD Funding Map", layout="wide")
st.title("USD funding map: active numbers")

data, errors = {}, {}
for key, cfg in REGISTRY.items():
    try:
        data[key] = load(cfg["fred"], cfg["kind"])
    except Exception as e:
        errors[key] = f"{cfg['fred']}: {e}"
for msg in errors.values():
    st.warning(f"Could not load {msg}")
if not data:
    st.stop()

presets = {"Repo spike (17 Sep 2019)": date(2019, 9, 20),
           "Covid (Mar 2020)": date(2020, 3, 27),
           "RRP peak era (Dec 2022)": date(2022, 12, 30),
           "Today": date.today()}
choice = st.sidebar.radio("Episode", list(presets))
day = st.sidebar.slider("As of", date(2015, 1, 1), date.today(), presets[choice],
                        format="YYYY-MM-DD", key=f"day_{choice}")
asof = pd.Timestamp(day)
snaps = {k: snapshot(s, REGISTRY[k], asof) for k, s in data.items()}

dot = ['digraph G { rankdir=LR; node [shape=box style=rounded fontname=Helvetica];',
       'edge [fontname=Helvetica fontsize=10]; fed [label="Federal Reserve\\nliabilities"];']
for k, sn in snaps.items():
    cfg = REGISTRY[k]
    if "src" not in cfg:
        continue
    if sn is None:
        dot.append(f'"{cfg["src"]}" -> fed [label="{cfg["label"]}\\nno data" color=gray style=dashed];')
        continue
    ch = sn["change"] or 0
    color = "seagreen" if ch > 0 else "firebrick" if ch < 0 else "gray"
    width = 1 + min(sn["value"] / 500, 8)
    dot.append(f'"{cfg["src"]}" -> fed [label="{cfg["label"]}\\n${sn["value"]:,.0f}bn ({ch:+,.0f})'
               f'\\n{sn["age"]}d old" color={color} penwidth={width:.1f}];')
dot.append("}")
st.graphviz_chart("\n".join(dot))
st.caption("Width = level. Green = up since previous print, red = down. "
           "Arrows point to the Fed because these are all Fed liabilities.")

cols = st.columns(3)
for i, (k, sn) in enumerate(snaps.items()):
    cfg = REGISTRY[k]
    with cols[i % 3]:
        if sn is None:
            st.metric(cfg["label"], "no data")
            continue
        usd = cfg["kind"] == "usd"
        val = f'${sn["value"]:,.1f}bn' if usd else f"{sn['value']:.2f}%"
        delta = None
        if sn["change"] is not None:
            delta = f"{sn['change']:+,.1f}bn" if usd else f"{sn['change'] * 100:+.0f} bp"
        st.metric(cfg["label"], val, delta)
        z = "n/a" if sn["z"] is None else f"{sn['z']:+.1f}"
        st.caption(f"{cfg['clock']} | obs {sn['obs'].date()} | z of change: {z} | {cfg['fred']}")

st.subheader("History known on that date")
pick = st.selectbox("Series", [k for k, v in snaps.items() if v],
                    format_func=lambda k: REGISTRY[k]["label"])
if pick:
    st.line_chart(snaps[pick]["hist"].loc[asof - pd.DateOffset(years=1):])

st.caption("Data: FRED, latest vintage. Publication lags are approximate and later revisions are not removed. "
           "Different clocks are displayed side by side and never netted.")
