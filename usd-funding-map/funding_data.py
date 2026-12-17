"""Data and calculations for USD Funding Map."""
from dataclasses import dataclass
from io import StringIO
from zoneinfo import ZoneInfo
from datetime import datetime

import pandas as pd
import requests


@dataclass(frozen=True)
class SeriesConfig:
    label: str
    fred: str
    unit: str
    divisor: float
    clock: str
    lag: int
    group: str
    description: str


REGISTRY = {
    "reserves": SeriesConfig("Bank reserves", "WRBWFRBL", "$bn", 1000, "weekly", 1, "Banks",
                            "Reserve balances at Federal Reserve Banks, Wednesday level."),
    "tga": SeriesConfig("Treasury General Account", "WDTGAL", "$bn", 1000, "weekly", 1, "U.S. Treasury",
                       "Treasury's deposit account at the Fed, Wednesday level."),
    "foreign": SeriesConfig("Foreign reverse repo", "WLRRAFOIAL", "$bn", 1000, "weekly", 1, "Foreign official",
                            "Reverse repos with foreign official and international accounts, Wednesday level."),
    "onrrp": SeriesConfig("ON RRP", "RRPONTSYD", "$bn", 1, "daily", 0, "Money markets",
                          "Overnight reverse repo operations, daily amount accepted."),
    "sofr": SeriesConfig("SOFR", "SOFR", "%", 1, "daily", 1, "Secured",
                         "Secured overnight financing rate."),
    "effr": SeriesConfig("EFFR", "EFFR", "%", 1, "daily", 1, "Unsecured",
                         "Effective federal funds rate."),
    "iorb": SeriesConfig("IORB", "IORB", "%", 1, "daily", 0, "Policy rate",
                         "Interest on reserve balances. Available since July 2021."),
}

EPISODES = {
    "Latest": None,
    "Repo stress · Sep 2019": "2019-09-20",
    "Covid shock · Mar 2020": "2020-03-27",
    "RRP peak era · Dec 2022": "2022-12-30",
}


def market_today():
    return datetime.now(ZoneInfo("America/New_York")).date()


def fetch_series(cfg):
    response = requests.get(
        "https://fred.stlouisfed.org/graph/fredgraph.csv",
        params={"id": cfg.fred}, timeout=30,
    )
    response.raise_for_status()
    return parse_series(response.text, cfg)


def parse_series(csv_text, cfg):
    frame = pd.read_csv(StringIO(csv_text), na_values=".")
    if cfg.fred not in frame.columns:
        raise ValueError(f"Unexpected FRED response for {cfg.fred}")
    dates = pd.to_datetime(frame.iloc[:, 0], errors="coerce")
    values = pd.to_numeric(frame[cfg.fred], errors="coerce") / cfg.divisor
    result = pd.Series(values.to_numpy(), index=pd.DatetimeIndex(dates), name=cfg.fred)
    result = result[~result.index.isna()].dropna().sort_index()
    result = result[~result.index.duplicated(keep="last")]
    if result.empty:
        raise ValueError(f"No observations for {cfg.fred}")
    return result


def available_series(series, cfg, asof):
    cutoff = pd.Timestamp(asof) - pd.Timedelta(days=cfg.lag)
    return series.loc[series.index <= cutoff]


def snapshot(series, cfg, asof):
    known = available_series(series, cfg, asof)
    if known.empty:
        return None
    changes = known.diff().dropna()
    # Exclude the latest change from its own reference distribution.
    history = changes.iloc[:-1].tail(104 if cfg.clock == "weekly" else 252)
    z = None
    if len(changes) and len(history) > 20 and history.std() > 0:
        z = (changes.iloc[-1] - history.mean()) / history.std()
    return {
        "value": float(known.iloc[-1]),
        "change": float(changes.iloc[-1]) if len(changes) else None,
        "z": float(z) if z is not None else None,
        "obs": known.index[-1],
        "age": (pd.Timestamp(asof) - known.index[-1]).days,
        "hist": known,
    }


def spread_series(snaps, left, right):
    if not snaps.get(left) or not snaps.get(right):
        return pd.Series(dtype=float)
    # Match observation dates; do not forward-fill a missing rate.
    aligned = pd.concat([snaps[left]["hist"], snaps[right]["hist"]], axis=1, join="inner").dropna()
    return (aligned.iloc[:, 0] - aligned.iloc[:, 1]) * 100
