"""Official NY Fed primary dealer financing data, weekly stocks in USD billions."""
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
import json
from urllib.parse import urlencode
from urllib.request import urlopen
import pandas as pd

NYFED = "https://markets.newyorkfed.org/api"
PD_BASE = NYFED + "/pd/get/SBN2024/timeseries/"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv"
MARKETS = {
    "Uncleared bilateral": ("UBGUTSET", "UBSUTSET"),
    "Cleared bilateral": ("CBGUTSET", "CBSUTSET"),
    "Tri-party": ("TRIGUTSET",),
    "GCF": ("GCFUTSET",),
}
SIDES = {"Repo": "PDSORA", "Reverse repo": "PDSIRRA"}
SERIES = {f"{prefix}-{suffix}" for prefix in SIDES.values()
          for suffixes in MARKETS.values() for suffix in suffixes}


def get_text(url, params=None):
    if params:
        url += "?" + urlencode(params)
    with urlopen(url, timeout=30) as response:
        return response.read().decode("utf-8")


def fetch_dealer_series(series_id):
    payload = json.loads(get_text(PD_BASE + series_id + ".json"))
    rows = pd.DataFrame(payload["pd"]["timeseries"])
    if rows.empty or not rows.keyid.eq(series_id).all():
        raise ValueError("Unexpected series: " + series_id)
    dates = pd.DatetimeIndex(pd.to_datetime(rows.asofdate), name="date")
    if dates.has_duplicates:
        raise ValueError("Duplicate observation dates: " + series_id)
    values = pd.to_numeric(rows.value, errors="coerce").to_numpy() / 1000
    return pd.Series(values, index=dates, name=series_id).sort_index()


def aggregate(raw):
    """Do not turn missing reporting components into zero."""
    raw = raw.reindex(columns=sorted(SERIES)).sort_index()
    out = pd.DataFrame(index=raw.index)
    for side, prefix in SIDES.items():
        for market, suffixes in MARKETS.items():
            ids = [f"{prefix}-{s}" for s in suffixes]
            out[f"{side} | {market}"] = raw[ids].sum(axis=1, min_count=len(ids))
        cols = [f"{side} | {market}" for market in MARKETS]
        out[side] = out[cols].sum(axis=1, min_count=len(cols))
    for market in MARKETS:
        out[f"Net | {market}"] = out[f"Repo | {market}"] - out[f"Reverse repo | {market}"]
    out["Net repo"] = out.Repo - out["Reverse repo"]
    out["Repo / reverse repo"] = out.Repo / out["Reverse repo"].where(out["Reverse repo"] > 0)
    # Exact seven-day comparisons; a missing week is not a one-week change.
    previous = out[["Repo", "Reverse repo", "Net repo"]].reindex(out.index - pd.Timedelta(days=7))
    previous.index = out.index
    for name in previous:
        out[f"Weekly change | {name}"] = out[name] - previous[name]
    return out


def fetch_financing():
    with ThreadPoolExecutor(max_workers=6) as pool:
        data = list(pool.map(fetch_dealer_series, sorted(SERIES)))
    return aggregate(pd.concat(data, axis=1))


def fetch_context(dates):
    """Match official SOFR and IORB to actual dealer observation dates only."""
    dates = pd.DatetimeIndex(dates)
    if dates.empty:
        raise ValueError("No reporting dates selected")
    start, end = dates.min(), dates.max()

    def sofr():
        rows = []
        cursor = start
        while cursor <= end:
            stop = min(cursor + pd.Timedelta(days=179), end)
            raw = json.loads(get_text(NYFED + "/rates/secured/sofr/search.json",
                                      {"startDate": cursor.date().isoformat(), "endDate": stop.date().isoformat()}))
            rows.extend(raw["refRates"])
            cursor = stop + pd.Timedelta(days=1)
        frame = pd.DataFrame(rows)
        return pd.Series(pd.to_numeric(frame.percentRate, errors="coerce").to_numpy(),
                         index=pd.to_datetime(frame.effectiveDate), name="SOFR")

    def iorb():
        frame = pd.read_csv(StringIO(get_text(FRED, {"id":"IORB", "cosd":start.date().isoformat(),
                                                      "coed":end.date().isoformat()})))
        return pd.Series(pd.to_numeric(frame.IORB, errors="coerce").to_numpy(),
                         index=pd.to_datetime(frame.iloc[:, 0]), name="IORB")

    with ThreadPoolExecutor(max_workers=3) as pool:
        a = pool.submit(sofr)
        b = pool.submit(iorb)
        c = pool.submit(fetch_dealer_series, "PDPOSGST-TOT")
        rates = pd.concat([a.result(), b.result()], axis=1)
        positions = c.result().rename("Net Treasury positions")
    spread = ((rates.SOFR - rates.IORB) * 100).round(8).rename("SOFR − IORB (bps)")
    return pd.concat([positions, spread], axis=1).reindex(dates)
