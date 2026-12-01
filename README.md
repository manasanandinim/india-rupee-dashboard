# India rupee dashboard

**Live dashboard: https://india-rupee-dashboard.streamlit.app/**

Data checks against each publisher's own releases, and evidence of the automatic refresh: [VERIFICATION.md](VERIFICATION.md)

**Question:** Is the Indian rupee likely to keep weakening against the US dollar, and what is driving it?

A Streamlit dashboard tracking eight indicators for India's economy and currency. It updates itself every day.

- `fetch_data.py` downloads every series from its original publisher and saves it to `data/` as CSV, plus `data/metadata.json` (last successful refresh time, and each series' latest observation date and download status).
- `app.py` is the dashboard. It only reads the files in `data/`, so it loads fast and still works if a source is down.
- `.github/workflows/refresh-data.yml` runs `fetch_data.py` every day at **13:17 UTC (7:17 AM US Central in winter, 8:17 AM in summer)** and commits the new data. You can also run it any time from the **Actions** tab (**Refresh data > Run workflow**).
- Every run appends one row per series to `data/refresh_log.csv` (run time, overall status success/partial/failed, and each series' status, row count, latest observation date and latest value). The dashboard shows the last 10 runs.
- A series that fails to download, or returns fewer rows or an older latest date than the saved copy, is **not** overwritten. Its previous data is kept and the failure is logged.

No API keys are needed. FRED is used only as a backup route to Federal Reserve data: it throttles cloud servers such as GitHub Actions, so the Fed's own files are tried first.

## Indicators and sources

| # | Indicator | Original publisher | Endpoint | Frequency |
|---|---|---|---|---|
| 1 | INR per 1 USD | Federal Reserve Board, H.10 (noon buying rates in New York) | `federalreserve.gov/releases/h10/hist/dat00_in.htm` (backup: FRED `DEXINUS`) | Daily |
| 2 | Real effective exchange rate, broad (64 economies) | BIS | `stats.bis.org/api/v2/data/dataflow/BIS/WS_EER/1.0/M.R.B.IN` | Monthly |
| 3 | RBI policy repo rate | RBI, compiled by BIS | `stats.bis.org/api/v2/data/dataflow/BIS/WS_CBPOL/1.0/D.IN` | Daily |
| 4 | CPI inflation, YoY % | MOSPI (eSankhyiki API). Backup: IMF CPI dataset | 2012 base: `api.mospi.gov.in/api/cpi/getCPIIndex`; 2024 base: `api.mospi.gov.in/api/cpi/getCPIData` | Monthly |
| 5 | India 10y minus US 10y yield | OECD (India, data from RBI); Federal Reserve H.15 (US 10-year, monthly average of daily = GS10) | `sdmx.oecd.org/.../DSD_STES@DF_FINMARK,4.0/IND.M.IRLT.PA.....`; Fed Data Download Program H.15 package (backup: FRED `GS10`) | Monthly |
| 6 | FX reserves incl. gold (gold at RBI's valuation), US$ bn | IMF International Liquidity (data reported by RBI); matches RBI's monthly reserves template | `api.imf.org/external/sdmx/2.1/data/IMF.STA,IL/IND.TRGNV_REVS.USD.M` | Monthly |
| 7 | Real GDP growth, YoY % | MOSPI National Accounts (eSankhyiki API), constant prices | `api.mospi.gov.in/api/nas/getNASData` (base 2011-12 and 2022-23, indicator 5) | Quarterly |
| 8 | Current account, % of GDP | IMF BOP (CA in US$) / MOSPI nominal GDP at the quarter's average H.10 rate | `api.imf.org/.../IMF.STA,BOP/IND.NETCD_T.CAB.USD.Q` | Quarterly |

### Methodology notes

- **CPI base change.** MOSPI moved to a new CPI (2024 = 100) from January 2026. The dashboard uses MOSPI's *published* year-on-year rates: the 2012 = 100 series to December 2025, the 2024 = 100 series from January 2026. No rate is calculated across the two bases. The 2024-base endpoint (`getCPIData`) is the one MOSPI's own eSankhyiki portal uses, but it is not in MOSPI's public API documentation, so it could change without notice. If it fails, `fetch_data.py` falls back to the IMF CPI dataset and the dashboard says so.
- **GDP base change.** Growth rates are calculated only within one base-year series: the 2011-12 base up to Jan-Mar 2023, and the 2022-23 base from Apr-Jun 2023 (the first quarter where a full year of new-base data exists). The chart marks the switch with a dashed line.
- **Current account % of GDP** is calculated (no publisher offers it as a downloadable quarterly series). The result was checked against RBI's press releases:

  | Quarter | This dashboard | RBI published | Difference |
  |---|---|---|---|
  | Apr-Jun 2026 (Q1 FY27) | -0.45% | -0.5% | 0.05 pp |
  | Jan-Mar 2026 (Q4 FY26) | +0.63% | +0.7% | 0.07 pp |
  | Oct-Dec 2025 (Q3 FY26, revised) | -1.57% | -1.5% | 0.07 pp |

  RBI rounds to one decimal, so differences under 0.05 pp cannot be resolved. For Jan-Mar 2026 the IMF current account figure (US$ 6.5 bn) is lower than RBI's June press release (US$ 7.1 bn), probably a later revision.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python fetch_data.py
streamlit run app.py
```

## Deploy on Streamlit Community Cloud

1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub (the account that owns this repo). Authorize Streamlit when asked.
2. Click **Create app**, then **Deploy a public app from GitHub**.
3. Repository: `manasanandinim/india-rupee-dashboard`. Branch: `main`. Main file path: `app.py`.
4. Optional: set a custom URL (e.g. `india-rupee-dashboard`) under **App URL**.
5. **Advanced settings**: Python 3.11 or 3.12. No secrets are needed.
6. Click **Deploy**. The first build takes a few minutes.

**How new data reaches the live app.** The workflow commits the refreshed `data/` files to `main`. Streamlit Community Cloud watches the branch and pulls each new commit, and the app reloads its data whenever the files change, so visitors see the new data on their next page load. If the app has been asleep (no visitors for a while), it wakes on the next visit and starts from the latest commit.

If a source fails on a given day, the workflow still commits whatever succeeded. The failed series keeps its previous data, and the dashboard shows a warning naming it.

## Known limitations

- **Federal Reserve Data Download Program retires on 1 July 2027.** The US 10-year Treasury yield (used in the India minus US rate gap) is downloaded from the Fed's Data Download Program (H.15 package). After that date `fetch_data.py` falls back to FRED (`GS10`), but FRED often times out from GitHub Actions servers, so the rate gap may stop updating. Before July 2027 the US yield needs a new route (for example the US Treasury's daily yield curve download). The INR per USD rate comes from the H.10 release's historical data page, not the Data Download Program. No change has been made yet.
- **FRED throttles cloud servers.** It is only a backup route for Federal Reserve data for this reason (see the partial refresh on 1 Dec 2026 in [VERIFICATION.md](VERIFICATION.md)).
- **MOSPI's 2024-base CPI endpoint is undocumented.** `getCPIData` is what MOSPI's own eSankhyiki portal uses but is not in its public API documentation. If it changes, the IMF CPI dataset is used as a backup and the dashboard says so.
- **The repo rate comes from BIS, a few weeks behind RBI.** A policy change shows up after BIS updates its data.
