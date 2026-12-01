"""Download every dashboard series from its original publisher and save it to data/.

Run:  python fetch_data.py

Each series is written to data/<series_id>.csv. data/metadata.json records the time of
the last successful refresh and, for each series, its latest observation date and the
status of the most recent download attempt.

If a source fails, the previous CSV for that series is left untouched, so the dashboard
keeps working with the last good data. No API keys are needed for any source.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import traceback
from datetime import datetime, timezone
from io import StringIO
from pathlib import Path

import pandas as pd
import requests

DATA_DIR = Path(__file__).resolve().parent / "data"
META_PATH = DATA_DIR / "metadata.json"
START = pd.Timestamp("2010-01-01")  # stored history; the dashboard defaults to 2015 onward
TIMEOUT = 120
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; india-rupee-dashboard/1.0)"}

IMF_BASE = "https://api.imf.org/external/sdmx/2.1/data/IMF.STA,{flow}/{key}"
IMF_CSV = {"Accept": "application/vnd.sdmx.data+csv;version=1.0.0"}
MOSPI_BASE = "https://api.mospi.gov.in/api"
MONTHS = {m: i for i, m in enumerate(
    ["January", "February", "March", "April", "May", "June", "July", "August",
     "September", "October", "November", "December"], start=1)}
# Indian fiscal quarters -> (calendar year offset, first month of the quarter)
FY_QUARTER = {"Q1": (0, 4), "Q2": (0, 7), "Q3": (0, 10), "Q4": (1, 1)}


# --------------------------------------------------------------------------- helpers

def http_get(url: str, params: dict | None = None, headers: dict | None = None,
             tries: int = 3, timeout: int = TIMEOUT) -> requests.Response:
    h = dict(HEADERS)
    h.update(headers or {})
    last_err: Exception | None = None
    for attempt in range(tries):
        try:
            r = requests.get(url, params=params, headers=h, timeout=timeout)
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            last_err = e
            time.sleep(3 * (attempt + 1))
    raise RuntimeError(f"Download failed after {tries} tries: {url} ({last_err})")


def require(df: pd.DataFrame, name: str, min_rows: int = 10) -> pd.DataFrame:
    if df is None or len(df) < min_rows:
        raise ValueError(f"{name}: only {0 if df is None else len(df)} rows returned")
    return df


def fred(series_id: str) -> pd.DataFrame:
    """FRED CSV download. Backup only: FRED throttles cloud servers such as GitHub Actions,
    so keep the timeout short and the Federal Reserve's own files are tried first."""
    r = http_get("https://fred.stlouisfed.org/graph/fredgraph.csv", params={"id": series_id},
                 tries=2, timeout=30)
    df = pd.read_csv(StringIO(r.text), na_values=".")
    df.columns = ["date", "value"]
    df["date"] = pd.to_datetime(df["date"])
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return require(df.dropna(), f"FRED {series_id}")


def fed_h10_inr() -> pd.DataFrame:
    """INR per USD from the Federal Reserve's H.10 historical data page for India."""
    r = http_get("https://www.federalreserve.gov/releases/h10/hist/dat00_in.htm")
    pairs = re.findall(r'<th[^>]*>\s*(\d{1,2}-[A-Z]{3}-\d{2})\s*</th>\s*<td[^>]*>\s*([^<\s]+)\s*</td>', r.text)
    df = pd.DataFrame(pairs, columns=["date", "value"])
    df["date"] = pd.to_datetime(df["date"], format="%d-%b-%y")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")  # "ND" (no data) -> NaN
    return require(df.dropna().sort_values("date").reset_index(drop=True), "Fed H.10 INR")


H15_PACKAGE = ("https://www.federalreserve.gov/datadownload/Output.aspx?rel=H15&series=bf17364827e38702b42a58cf8eaa3f78"
               "&lastobs=&from=&to=&filetype=csv&label=include&layout=seriescolumn&type=package")


def fed_h15_10y_monthly() -> pd.DataFrame:
    """US 10-year Treasury constant maturity yield: monthly average of the Fed's daily H.15 series
    (RIFLGFCY10_N.B). This is how the Fed builds its monthly series (FRED GS10); checked equal
    to GS10 within 0.01 over 2011-2026. An incomplete latest month is dropped."""
    raw = pd.read_csv(StringIO(http_get(H15_PACKAGE).text), header=None, low_memory=False)
    ids = raw.iloc[:6].astype(str).apply(lambda c: c.str.strip())
    col = [i for i in range(raw.shape[1]) if (ids[i] == "H15/H15/RIFLGFCY10_N.B").any()]
    if not col:
        raise ValueError("10-year series RIFLGFCY10_N.B not found in H.15 package")
    body = raw.iloc[6:]
    daily = pd.DataFrame({"date": pd.to_datetime(body[0], errors="coerce"),
                          "value": pd.to_numeric(body[col[0]], errors="coerce")}).dropna()
    monthly = daily.set_index("date")["value"].resample("MS").mean().round(2).reset_index()
    # Keep the latest month only once its last business day is in the data (a complete month)
    last = daily["date"].max()
    if last < last.to_period("M").start_time + pd.offsets.BMonthEnd(0):
        monthly = monthly[monthly["date"] < last.to_period("M").start_time]
    return require(monthly, "Fed H.15 10y monthly")


def bis(flow: str, key: str, start: str) -> pd.DataFrame:
    r = http_get(f"https://stats.bis.org/api/v2/data/dataflow/BIS/{flow}/1.0/{key}",
                 params={"format": "csv", "startPeriod": start})
    raw = pd.read_csv(StringIO(r.text), low_memory=False)
    df = pd.DataFrame({"date": pd.to_datetime(raw["TIME_PERIOD"]),
                       "value": pd.to_numeric(raw["OBS_VALUE"], errors="coerce")})
    return require(df.dropna().sort_values("date"), f"BIS {flow} {key}")


def imf_period(p: str) -> pd.Timestamp:
    p = str(p)
    if "-M" in p:
        return pd.Timestamp(p.replace("-M", "-") + "-01")
    if "-Q" in p:
        return pd.Period(p.replace("-", ""), freq="Q").start_time
    return pd.Timestamp(p)


def imf(flow: str, key: str) -> pd.DataFrame:
    r = http_get(IMF_BASE.format(flow=flow, key=key), headers=IMF_CSV)
    raw = pd.read_csv(StringIO(r.text), low_memory=False)
    raw = raw[raw["COUNTRY"] == "IND"]
    df = pd.DataFrame({"date": raw["TIME_PERIOD"].map(imf_period),
                       "value": pd.to_numeric(raw["OBS_VALUE"], errors="coerce")})
    return require(df.dropna().sort_values("date").reset_index(drop=True), f"IMF {flow} {key}")


def mospi(path: str, params: dict) -> list[dict]:
    """MOSPI eSankhyiki API with paging. limit above ~200 returns nothing, so page at 100."""
    rows: list[dict] = []
    page = 1
    while True:
        p = dict(params, Format="JSON", limit=100, page=page)
        j = http_get(f"{MOSPI_BASE}/{path}", params=p).json()
        rows.extend(j.get("data") or [])
        total_pages = int((j.get("meta_data") or {}).get("totalPages") or 1)
        if page >= total_pages:
            break
        page += 1
    return rows


def years(first: int) -> str:
    return ",".join(str(y) for y in range(first, datetime.now(timezone.utc).year + 1))


def from_start(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["date"] >= START].reset_index(drop=True)


# --------------------------------------------------------------------------- series

def get_fx() -> tuple[pd.DataFrame, dict]:
    # Federal Reserve H.10, noon buying rates in New York. Fed's own file first, FRED as backup.
    try:
        return from_start(fed_h10_inr()), {"source_used": "Federal Reserve Board H.10 (federalreserve.gov)"}
    except Exception as e:
        print(f"  Fed H.10 page failed ({e}); trying FRED DEXINUS", file=sys.stderr)
        return from_start(fred("DEXINUS")), {"source_used": "Federal Reserve Board H.10 via FRED (DEXINUS), backup"}


def get_reer() -> tuple[pd.DataFrame, dict]:
    df = bis("WS_EER", "M.R.B.IN", START.strftime("%Y-%m"))
    return df, {"source_used": "BIS effective exchange rates (WS_EER, M.R.B.IN)"}


def get_policy_rate() -> tuple[pd.DataFrame, dict]:
    df = bis("WS_CBPOL", "D.IN", START.strftime("%Y-%m-%d"))
    return df, {"source_used": "BIS central bank policy rates (WS_CBPOL, D.IN)"}


def cpi_from_mospi() -> pd.DataFrame:
    # Old series: base 2012 = 100, All India, Combined (rural + urban), General index
    old = pd.DataFrame(mospi("cpi/getCPIIndex", {
        "base_year": "2012", "series": "Current", "year": years(START.year - 1),
        "state_code": 99, "sector_code": 3, "group_code": 0}))
    old = old[(old["state"] == "All India") & (old["sector"] == "Combined")
              & (old["subgroup"] == "General-Overall")]
    old = pd.DataFrame({
        "date": pd.to_datetime(old["year"].astype(str) + "-" + old["month"].map(MONTHS).astype(str) + "-01"),
        "value": pd.to_numeric(old["inflation"], errors="coerce"),
        "index": pd.to_numeric(old["index"], errors="coerce"),
        "base": "2012=100"})

    # New series: base 2024 = 100 (MOSPI switched in January 2026). This endpoint is not in
    # MOSPI's public Swagger file but is the one its eSankhyiki portal uses.
    new = pd.DataFrame(mospi("cpi/getCPIData", {
        "base_year": "2024", "series": "Current", "year": years(2025),
        "state_code": 1, "sector_code": 3, "division_code": 0}))
    new = new[(new["state"] == "All India") & (new["sector"] == "Combined")
              & (new["division"] == "CPI (General)") & new["group"].isna()]
    new = pd.DataFrame({
        "date": pd.to_datetime(new["year"].astype(str) + "-" + new["month"].map(MONTHS).astype(str) + "-01"),
        "value": pd.to_numeric(new["inflation"], errors="coerce"),
        "index": pd.to_numeric(new["index"], errors="coerce"),
        "base": "2024=100"})

    # Use MOSPI's *published* year-on-year rates on each base. Never compute a rate that
    # divides a 2024-base index by a 2012-base index.
    new = new.dropna(subset=["value"])
    if new.empty:
        raise ValueError("MOSPI 2024-base CPI returned no published inflation rates")
    switch = new["date"].min()
    old = old[(old["date"] < switch)].dropna(subset=["value"])
    df = pd.concat([old, new]).drop_duplicates("date", keep="last").sort_values("date")
    df = df[df["date"] >= START].reset_index(drop=True)
    return require(df, "MOSPI CPI", 100)


def get_cpi() -> tuple[pd.DataFrame, dict]:
    try:
        df = cpi_from_mospi()
        switch = df.loc[df["base"] == "2024=100", "date"].min()
        return df, {"source_used": "MOSPI", "base_switch": switch.strftime("%Y-%m-%d")}
    except Exception as e:  # backup: IMF CPI dataset (also compiled from MOSPI data)
        print(f"  MOSPI CPI failed ({e}); falling back to IMF CPI", file=sys.stderr)
        df = imf("CPI", "IND.CPI._T.YOY_PCH_PA_PT.M")
        df = df[df["date"] >= START].reset_index(drop=True)
        df["index"] = None
        df["base"] = "IMF"
        return df, {"source_used": "IMF (backup)", "base_switch": "2026-01-01",
                    "warning": f"MOSPI download failed, IMF backup used: {e}"}


def get_rate_gap() -> tuple[pd.DataFrame, dict]:
    r = http_get(
        "https://sdmx.oecd.org/public/rest/data/OECD.SDD.STES,DSD_STES@DF_FINMARK,4.0/IND.M.IRLT.PA.....",
        params={"startPeriod": START.strftime("%Y-%m"), "dimensionAtObservation": "AllDimensions"},
        headers={"Accept": "application/vnd.sdmx.data+csv; charset=utf-8"})
    raw = pd.read_csv(StringIO(r.text))
    india = pd.DataFrame({"date": pd.to_datetime(raw["TIME_PERIOD"]),
                          "india_10y": pd.to_numeric(raw["OBS_VALUE"], errors="coerce")}).dropna()
    try:  # Fed H.15 daily 10-year, averaged by month (= FRED GS10)
        us, us_src = fed_h15_10y_monthly(), "Federal Reserve H.15 (federalreserve.gov, monthly average of daily)"
    except Exception as e:
        print(f"  Fed H.15 package failed ({e}); trying FRED GS10", file=sys.stderr)
        us, us_src = fred("GS10"), "Federal Reserve H.15 via FRED (GS10), backup"
    us = us.rename(columns={"value": "us_10y"})
    df = india.merge(us, on="date", how="inner").sort_values("date")
    df["value"] = df["india_10y"] - df["us_10y"]
    df = df[df["date"] >= START][["date", "value", "india_10y", "us_10y"]].reset_index(drop=True)
    return require(df, "rate gap"), {"source_used": f"OECD (India 10y) and {us_src}"}


def get_reserves() -> tuple[pd.DataFrame, dict]:
    # Total official reserve assets with gold at national valuation (TRGNV), i.e. valued the way RBI values it
    # (90% of the LBMA price). This matches RBI's own monthly reserves template. The IMF's full market-value
    # series (TRGMV) was about US$ 12 bn higher at end-September 2026; see VERIFICATION.md.
    df = imf("IL", "IND.TRGNV_REVS.USD.M")
    df["value"] = df["value"] / 1e9
    if not (100 < df["value"].iloc[-1] < 3000):
        raise ValueError(f"Reserves value looks wrong: {df['value'].iloc[-1]} bn")
    df = df[df["date"] >= START].reset_index(drop=True)
    return df, {"source_used": "IMF International Liquidity (IL) dataset, TRGNV_REVS (gold at RBI valuation)"}


def mospi_gdp(base_year: str) -> pd.DataFrame:
    raw = pd.DataFrame(mospi("nas/getNASData", {
        "base_year": base_year, "series": "Current", "frequency_code": "Quarterly", "indicator_code": 5}))
    raw = raw[raw["indicator"] == "Gross Domestic Product"]
    if set(raw["unit"].unique()) != {"₹ Crore"}:
        raise ValueError(f"Unexpected GDP unit: {raw['unit'].unique()}")
    off = raw["quarter"].map(FY_QUARTER)
    dates = [pd.Timestamp(int(fy[:4]) + o[0], o[1], 1) for fy, o in zip(raw["year"], off)]
    df = pd.DataFrame({"date": dates,
                       "real_crore": pd.to_numeric(raw["constant_price"], errors="coerce"),   # constant prices
                       "nominal_crore": pd.to_numeric(raw["current_price"], errors="coerce"),
                       "base": base_year})
    return require(df.drop_duplicates("date", keep="last").sort_values("date").reset_index(drop=True),
                   f"MOSPI GDP {base_year}", 8)


def yoy_same_base(df: pd.DataFrame, col: str) -> pd.Series:
    """Year-on-year % change comparing each quarter with the same quarter a year earlier,
    using only quarters from the same base-year series."""
    prev = df.set_index("date")[col]
    lag = df["date"].map(lambda d: prev.get(d - pd.DateOffset(years=1)))
    return (df[col] / lag - 1) * 100


def get_gdp_frames() -> tuple[pd.DataFrame, pd.DataFrame]:
    return mospi_gdp("2011-12"), mospi_gdp("2022-23")


def get_gdp(old: pd.DataFrame, new: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    old = old.assign(value=yoy_same_base(old, "real_crore"))
    new = new.assign(value=yoy_same_base(new, "real_crore"))
    new = new.dropna(subset=["value"])
    switch = new["date"].min()  # first quarter with a growth rate computable inside the new base
    old = old[old["date"] < switch].dropna(subset=["value"])
    df = pd.concat([old, new])[["date", "value", "real_crore", "base"]].sort_values("date")
    df = df[df["date"] >= START].reset_index(drop=True)
    return require(df, "GDP growth"), {"source_used": "MOSPI National Accounts (quarterly GDP, constant prices)",
                                       "base_switch": switch.strftime("%Y-%m-%d")}


def get_current_account(old: pd.DataFrame, new: pd.DataFrame, fx: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    ca = imf("BOP", "IND.NETCD_T.CAB.USD.Q").rename(columns={"value": "ca_usd"})
    # Nominal GDP in rupees: old base before the new series starts, new base after.
    nominal = pd.concat([old[old["date"] < new["date"].min()], new])[["date", "nominal_crore", "base"]]
    # Average INR per USD over the same calendar quarter (Federal Reserve H.10)
    fxq = fx.set_index("date")["value"].resample("QS").mean().rename("fx_avg").reset_index()
    df = ca.merge(nominal, on="date").merge(fxq, on="date").sort_values("date")
    df["gdp_usd"] = df["nominal_crore"] * 1e7 / df["fx_avg"]
    df["value"] = df["ca_usd"] / df["gdp_usd"] * 100
    # 4-quarter sum of CA over 4-quarter sum of GDP, only when the 4 quarters are consecutive
    roll_ca = df["ca_usd"].rolling(4).sum()
    roll_gdp = df["gdp_usd"].rolling(4).sum()
    consecutive = (df["date"] - df["date"].shift(3)).dt.days.between(270, 280)
    df["rolling_4q"] = (roll_ca / roll_gdp * 100).where(consecutive)
    df["ca_usd_bn"] = df["ca_usd"] / 1e9
    df["gdp_usd_bn"] = df["gdp_usd"] / 1e9
    df = df[df["date"] >= START][["date", "value", "rolling_4q", "ca_usd_bn", "gdp_usd_bn", "fx_avg", "base"]]
    return require(df.reset_index(drop=True), "current account"), {
        "source_used": "IMF BOP (current account, USD) / MOSPI nominal GDP converted at quarterly average H.10 rate"}


# --------------------------------------------------------------------------- main

def latest_info(df: pd.DataFrame) -> dict:
    df = df.dropna(subset=["value"])
    return {"first_date": df["date"].min().strftime("%Y-%m-%d"),
            "latest_date": df["date"].max().strftime("%Y-%m-%d"),
            "latest_value": round(float(df["value"].iloc[-1]), 4),
            "n_obs": int(len(df))}


SERIES_IDS = ["fx_inr_usd", "reer", "policy_rate", "cpi_inflation", "rate_gap", "fx_reserves",
              "gdp_growth", "current_account"]
LOG_PATH = DATA_DIR / "refresh_log.csv"
LOG_COLUMNS = ["run_time_utc", "overall_status", "series", "status", "n_rows", "latest_date",
               "latest_value", "error"]


def check_not_worse(sid: str, new: pd.DataFrame) -> None:
    """Refuse to overwrite saved data with a download that is shorter or older than what we have.
    This protects good data from a source that returns a truncated or stale response."""
    path = DATA_DIR / f"{sid}.csv"
    if not path.exists():
        return
    old = pd.read_csv(path, parse_dates=["date"]).dropna(subset=["value"])
    new = new.dropna(subset=["value"])
    if old.empty:
        return
    if new["date"].max() < old["date"].max():
        raise ValueError(f"new download ends {new['date'].max():%Y-%m-%d}, earlier than saved data "
                         f"({old['date'].max():%Y-%m-%d}); kept saved data")
    if len(new) < 0.9 * len(old):
        raise ValueError(f"new download has {len(new)} rows vs {len(old)} saved; kept saved data")


def write_csv_atomic(df: pd.DataFrame, path: Path) -> None:
    tmp = path.with_suffix(".csv.tmp")
    df.to_csv(tmp, index=False, date_format="%Y-%m-%d")
    os.replace(tmp, path)


def append_refresh_log(run_time: datetime, overall: str, series_meta: dict) -> None:
    """One row per series per run. For a failed series, rows/latest describe the data kept from before."""
    rows = []
    for sid in SERIES_IDS:
        m = series_meta.get(sid, {})
        rows.append({
            "run_time_utc": run_time.strftime("%Y-%m-%d %H:%M:%S"),
            "overall_status": overall,
            "series": sid,
            "status": m.get("status", "failed"),
            "n_rows": m.get("n_obs"),
            "latest_date": m.get("latest_date"),
            "latest_value": m.get("latest_value"),
            "error": m.get("error") if m.get("status") == "failed" else "",
        })
    log = pd.DataFrame(rows, columns=LOG_COLUMNS)
    log.to_csv(LOG_PATH, mode="a", header=not LOG_PATH.exists(), index=False)


def main() -> int:
    DATA_DIR.mkdir(exist_ok=True)
    meta = json.loads(META_PATH.read_text()) if META_PATH.exists() else {}
    series_meta: dict = meta.get("series", {})
    run_time = datetime.now(timezone.utc).replace(microsecond=0)
    failures: list[str] = []

    def save(sid: str, fn):
        print(f"- {sid}")
        entry = series_meta.get(sid, {})
        try:
            df, extra = fn()
            check_not_worse(sid, df)
            write_csv_atomic(df, DATA_DIR / f"{sid}.csv")
            entry.update(latest_info(df))
            entry.update(extra)
            entry.update({"status": "ok", "last_success_utc": run_time.isoformat(), "error": None})
            if "warning" not in extra:
                entry.pop("warning", None)
            print(f"    ok: {entry['n_obs']} obs, latest {entry['latest_date']} = {entry['latest_value']}")
            return df
        except Exception as e:
            # Keep the previous CSV untouched; only record the failure.
            failures.append(sid)
            entry.update({"status": "failed", "error": f"{type(e).__name__}: {e}",
                          "last_attempt_utc": run_time.isoformat()})
            print(f"    FAILED (previous data kept): {e}", file=sys.stderr)
            traceback.print_exc(limit=1)
            return None
        finally:
            series_meta[sid] = entry

    fx = save("fx_inr_usd", get_fx)
    save("reer", get_reer)
    save("policy_rate", get_policy_rate)
    save("cpi_inflation", get_cpi)
    save("rate_gap", get_rate_gap)
    save("fx_reserves", get_reserves)

    # GDP growth and the current account ratio both need MOSPI's GDP on both bases.
    gdp: dict = {}

    def gdp_growth():
        gdp["old"], gdp["new"] = get_gdp_frames()
        return get_gdp(gdp["old"], gdp["new"])

    def current_account():
        if "old" not in gdp:
            raise RuntimeError("MOSPI GDP download failed, cannot compute CA % of GDP")
        fx_in = fx
        if fx_in is None:  # H.10 failed this run: use the last saved copy
            fx_in = pd.read_csv(DATA_DIR / "fx_inr_usd.csv", parse_dates=["date"])
        return get_current_account(gdp["old"], gdp["new"], fx_in)

    save("gdp_growth", gdp_growth)
    save("current_account", current_account)

    meta["series"] = series_meta
    meta["last_run_utc"] = run_time.isoformat()
    meta["last_run_failures"] = failures
    overall = "success" if not failures else ("failed" if len(failures) == len(SERIES_IDS) else "partial")
    meta["last_run_status"] = overall
    if not failures:
        meta["last_successful_refresh_utc"] = run_time.isoformat()
    META_PATH.write_text(json.dumps(meta, indent=2))
    append_refresh_log(run_time, overall, series_meta)

    print(f"\nDone: {overall}. {len(SERIES_IDS) - len(failures)} ok, {len(failures)} failed: {failures or 'none'}")
    if overall == "partial" and os.environ.get("GITHUB_ACTIONS"):
        print(f"::warning::Partial refresh. Failed series (previous data kept): {', '.join(failures)}")
    # Exit code 1 only when every series failed, so a partial refresh still commits its good data
    return 1 if overall == "failed" else 0


if __name__ == "__main__":
    sys.exit(main())
