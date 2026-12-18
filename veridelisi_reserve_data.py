"""Shared reserve calculations for the FDIC dashboard and Funding Map."""
from datetime import datetime
import re
import time

import numpy as np
import pandas as pd
import requests
import streamlit as st

BASE_URL = "https://banks.data.fdic.gov/api"

def fdic_get(endpoint: str, params: dict) -> dict:
    """Call FDIC BankFind API and return JSON (or raise with raw error)."""
    url = f"{BASE_URL}/{endpoint}"
    r = requests.get(url, params=params, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"STATUS: {r.status_code}\nRAW RESPONSE:\n{r.text}")
    return r.json()

def fetch_all(endpoint: str, params: dict, sleep_s: float = 0.08) -> pd.DataFrame:
    """
    Fetch all rows using offset+limit pagination.
    FDIC returns rows under json['data'][i]['data'].
    """
    limit = int(params.get("limit", 10000))
    offset = 0
    rows = []

    while True:
        p = dict(params)
        p["offset"] = offset
        js = fdic_get(endpoint, p)

        batch = js.get("data", [])
        if not batch:
            break

        rows.extend([x.get("data", {}) for x in batch])

        if len(batch) < limit:
            break

        offset += limit
        time.sleep(sleep_s)

    return pd.DataFrame(rows)

@st.cache_data(ttl=6 * 60 * 60, show_spinner=False)
def load_fdic_reserves(rep_dte: str) -> pd.DataFrame:
    """
    Returns bank-level reserves dataset used for aggregation (FDIC values are in thousand USD):
      CERT, NAME, REPDTE, CHFRB, CHBALI, reserve_used, reserve_source
    """
    # 1) Institution names (ACTIVE banks)
    inst_params = {
        "filters": "ACTIVE:1",
        "fields": "CERT,NAME",
        "limit": 10000,
        "format": "json",
    }
    df_inst = fetch_all("institutions", inst_params)
    if df_inst.empty:
        return pd.DataFrame(columns=["CERT","NAME","REPDTE","CHFRB","CHBALI","reserve_used","reserve_source"])

    df_inst["CERT"] = pd.to_numeric(df_inst["CERT"], errors="coerce")

    # 2) Financials: CHFRB first-choice; if missing, use CHBALI as fallback
    fin_params = {
        "filters": f"ACTIVE:1 AND REPDTE:{rep_dte}",
        "fields": "CERT,REPDTE,CHFRB,CHBALI",
        "limit": 10000,
        "format": "json",
    }
    df_fin = fetch_all("financials", fin_params)
    if df_fin.empty:
        return pd.DataFrame(columns=["CERT","NAME","REPDTE","CHFRB","CHBALI","reserve_used","reserve_source"])

    df_fin["CERT"] = pd.to_numeric(df_fin["CERT"], errors="coerce")
    df_fin["CHFRB"] = pd.to_numeric(df_fin.get("CHFRB"), errors="coerce")   # keep NaN if missing
    df_fin["CHBALI"] = pd.to_numeric(df_fin.get("CHBALI"), errors="coerce") # keep NaN if missing

    # 3) Merge bank names onto financials
    df = df_fin.merge(df_inst[["CERT", "NAME"]], on="CERT", how="left")

    # 4) Reserve logic:
    # - Use CHFRB when available
    # - Otherwise use CHBALI
    df["reserve_used"] = df["CHFRB"].where(df["CHFRB"].notna(), df["CHBALI"])
    df["reserve_source"] = np.where(df["CHFRB"].notna(), "CHFRB", "CHBALI")

    # If BOTH are missing (rare), treat as 0
    df["reserve_used"] = pd.to_numeric(df["reserve_used"], errors="coerce").fillna(0)

    out = df[["CERT", "NAME", "REPDTE", "CHFRB", "CHBALI", "reserve_used", "reserve_source"]].copy()
    out.sort_values("reserve_used", ascending=False, inplace=True)
    out.reset_index(drop=True, inplace=True)
    return out

FED_TABLE_430_URL = "https://www.federalreserve.gov/data/assetliab/current.htm"

@st.cache_data(ttl=6 * 60 * 60, show_spinner=False)
def fetch_foreign_bank_branches_snapshot():
    """Table 4.30 total, in million USD, and its report date."""
    response = requests.get(FED_TABLE_430_URL, timeout=30)
    response.raise_for_status()
    html = response.text
    pattern = (r'Balances with Federal Reserve Banks'
               r'.{0,500}?'
               r'<td[^>]*class="shadedata"[^>]*>\s*([\d,]+)\s*</td>')
    value = re.search(pattern, html, re.I | re.S)
    if not value:
        raise RuntimeError("Table 4.30 reserve balance was not found.")
    report = re.search(r'<div class="tablesubhead">\s*([^<]+)', html, re.I)
    return float(value.group(1).replace(",", "")), report.group(1).strip() if report else None

def fetch_foreign_bank_branches_reserves_musd() -> float:
    return fetch_foreign_bank_branches_snapshot()[0]

# Candidate quarter-end dates
def generate_candidate_dates():
    today = datetime.today()
    year = today.year

    quarters = ["1231", "0930", "0630", "0331"]

    candidates = []

    # current year + previous year
    for y in [year, year - 1]:
        for q in quarters:
            candidates.append(f"{y}{q}")

    # newest first
    candidates.sort(reverse=True)

    return candidates


# Check whether FDIC data exists
@st.cache_data(ttl=3600)
def find_latest_available_repdte():

    candidates = [d for d in generate_candidate_dates() if d <= datetime.today().strftime("%Y%m%d")]

    for repdte in candidates:

        url = (
            f"https://banks.data.fdic.gov/api/financials"
            f"?filters=REPDTE:{repdte}"
            f"&limit=1"
            f"&format=json"
        )

        try:
            r = requests.get(url, timeout=10)

            if r.status_code == 200:
                data = r.json()

                # if records exist
                if data.get("data"):
                    return repdte

        except Exception:
            pass

    raise RuntimeError("No recent FDIC reporting quarter could be verified.")



def load_reserve_snapshot():
    """Use the same two sources and units as Distribution of Bank Reserves."""
    repdte = find_latest_available_repdte()
    banks = load_fdic_reserves(repdte)
    if banks.empty:
        raise RuntimeError("No FDIC reserve data returned.")
    foreign_musd, foreign_date = fetch_foreign_bank_branches_snapshot()
    domestic_trillion = float(banks["reserve_used"].sum()) / 1e9
    foreign_trillion = foreign_musd / 1e6
    return {
        "domestic": domestic_trillion,
        "foreign": foreign_trillion,
        "total": domestic_trillion + foreign_trillion,
        "fdic_date": repdte,
        "foreign_date": foreign_date,
    }
