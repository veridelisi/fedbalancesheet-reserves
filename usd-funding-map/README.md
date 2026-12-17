# USD Funding Map

A responsive Streamlit research dashboard for selected Federal Reserve liabilities and overnight funding rates. The dark interface includes a balance map, market rates, matched-date spreads and historical charts.

## Run locally

Use Python 3.11 or 3.12.

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Create a GitHub repository and upload the **contents** of this folder, including the hidden `.streamlit` directory.
2. In Streamlit Community Cloud, create an app from the repository and select `app.py` as the entry point.
3. Select Python 3.12 if prompted and deploy. No FRED API key is required for the public CSV endpoint.

## Data and interpretation

- Source: FRED public CSV downloads. Data is cached for six hours.
- H.4.1 Wednesday balances are converted from millions to billions. ON RRP is already in billions.
- The diagram represents selected liability balances. Connections do not show observed transfers, and the balances do not reconcile to the full Fed balance sheet.
- Dates are filtered using approximate calendar-day publication lags. The latest FRED vintage is used, so historical revisions and actual release times are not reconstructed. IORB begins in July 2021.
- Rate spreads use matching observation dates. A basis point equals 0.01 percentage point.
- Change z-scores use up to 104 prior weekly or 252 prior daily changes, excluding the latest change. These are descriptive statistics.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Files

- `app.py` — dashboard and styling
- `funding_data.py` — series definitions and calculations
- `requirements.txt` — Python dependencies
- `.streamlit/config.toml` — dark theme
- `tests/` — offline calculation tests
