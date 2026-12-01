"""India rupee dashboard (Streamlit).

Reads only the files in data/ written by fetch_data.py. It never calls a data source,
so it loads fast and keeps working if a source is down.

Run locally:  streamlit run app.py
"""

from __future__ import annotations

import json
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent / "data"
DEFAULT_START = date(2015, 1, 1)

# Colors (validated reference categorical palette, slots 1 and 2) and a neutral for annotations
BLUE = "#2a78d6"
ORANGE = "#eb6834"
NEUTRAL = "#8a8985"
BAND = "rgba(138,137,133,0.14)"

# --------------------------------------------------------------------------- chart text
# Everything shown under each chart lives here so it is easy to check and edit.
SERIES = {
    "fx_inr_usd": {
        "title": "Exchange rate: Indian rupees per 1 US dollar",
        "direction": "Higher = rupee weaker.",
        "why": "This is the headline answer to the question: a rising line means each dollar costs more rupees.",
        "units": "INR per 1 USD. A higher number means a weaker rupee.",
        "frequency": "Daily (business days)",
        "sources": [("Federal Reserve Board, H.10 (noon buying rates in New York)",
                     "https://www.federalreserve.gov/releases/h10/")],
        "transform": "None. Rates as published. Days with no New York quote (US holidays) are left out.",
        "kind": "daily",
        "metric": "INR per USD",
        "fmt": "{:.2f}",
        "change": "level_pct",
        "change_unit": "INR",
    },
    "reer": {
        "title": "Real effective exchange rate (REER), broad index",
        "direction": "Higher = rupee stronger in real terms.",
        "why": "Adjusts the rupee for inflation against 64 trading partners. A high reading means Indian goods are getting "
               "pricier abroad, which over time tends to pull the rupee back down.",
        "units": "Index, 2020 = 100. Higher = rupee stronger in real terms (the opposite direction to INR per USD).",
        "frequency": "Monthly (average)",
        "sources": [("Bank for International Settlements (BIS), effective exchange rate indices",
                     "https://data.bis.org/topics/EER/BIS%2CWS_EER%2C1.0/M.R.B.IN")],
        "transform": "None. CPI-based broad index (64 economies) as published by BIS, base 2020 = 100.",
        "kind": "monthly",
        "metric": "REER (2020 = 100)",
        "fmt": "{:.1f}",
        "change": "pct",
    },
    "policy_rate": {
        "title": "RBI policy repo rate",
        "direction": None,
        "why": "Higher Indian rates make rupee assets pay more, which supports the rupee. Cuts do the opposite.",
        "units": "Percent per year",
        "frequency": "Daily (changes only at RBI policy decisions)",
        "sources": [("Reserve Bank of India, compiled in BIS central bank policy rates",
                     "https://data.bis.org/topics/CBPOL/BIS%2CWS_CBPOL%2C1.0/D.IN")],
        "transform": "None. Repo rate as published by BIS; weekends and holidays dropped. BIS updates this with a lag of a few weeks.",
        "kind": "daily",
        "metric": "RBI repo rate",
        "fmt": "{:.2f}%",
        "change": "pp",
    },
    "cpi_inflation": {
        "title": "CPI inflation (All India, combined)",
        "direction": None,
        "why": "Inflation above the US erodes the rupee's purchasing power, so persistently higher Indian inflation "
               "tends to mean a weaker rupee over time.",
        "units": "Year-on-year % change",
        "frequency": "Monthly",
        "sources": [("Ministry of Statistics and Programme Implementation (MOSPI), eSankhyiki API",
                     "https://esankhyiki.mospi.gov.in/"),
                    ("MOSPI CPI page", "https://www.mospi.gov.in/cpi")],
        "transform": "None. Year-on-year rates as published by MOSPI. January 2014 to December 2025 come from the "
                     "2012 = 100 series; January 2026 onward come from the new 2024 = 100 series. No rate is "
                     "calculated across the two bases. Shaded band and dashed line: RBI target 4%, tolerance band "
                     "2% to 6%.",
        "kind": "monthly",
        "metric": "CPI inflation",
        "fmt": "{:.2f}%",
        "change": "pp",
    },
    "rate_gap": {
        "title": "Interest rate gap: India 10-year minus US 10-year government bond yield",
        "direction": None,
        "why": "A wider gap pays investors more to hold rupee bonds instead of US Treasuries. When it narrows, "
               "foreign money has less reason to stay, which can weaken the rupee.",
        "units": "Percentage points",
        "frequency": "Monthly",
        "sources": [("India 10-year yield: OECD Main Economic Indicators (data from Reserve Bank of India)",
                     "https://data-explorer.oecd.org/vis?df[ds]=dsDisseminateFinalDMZ&df[id]=DSD_STES%40DF_FINMARK&df[ag]=OECD.SDD.STES"),
                    ("US 10-year Treasury: Federal Reserve Board, H.15", "https://www.federalreserve.gov/releases/h15/")],
        "transform": "India 10-year yield (monthly, OECD) minus US 10-year Treasury yield (monthly average of the "
                     "Fed's daily H.15 10-year constant-maturity yield, the same figure FRED publishes as GS10). "
                     "Hover to see both yields.",
        "kind": "monthly",
        "metric": "India minus US 10y yield",
        "fmt": "{:.2f} pp",
        "change": "pp",
    },
    "fx_reserves": {
        "title": "Foreign exchange reserves",
        "direction": None,
        "why": "Reserves are the RBI's ammunition to sell dollars and slow a rupee fall. A steady drop can mean the RBI "
               "is defending the currency.",
        "units": "US$ billions",
        "frequency": "Monthly (end of month)",
        "sources": [("International Monetary Fund, International Liquidity (IL) dataset, total reserves with gold "
                     "valued as RBI values it (data reported by Reserve Bank of India)",
                     "https://data.imf.org/en/datasets/IMF.STA:IL"),
                    ("Matches RBI's monthly reserves template",
                     "https://www.rbi.org.in/scripts/Bs_sddsviewhtmldetails.aspx?pg=IMF31102026.html")],
        "transform": "Converted from US dollars to US$ billions. Total official reserves: foreign currency assets, "
                     "gold, SDRs and the reserve position in the IMF.",
        "note": "RBI values its gold below the market price, at 90% of the London (LBMA) gold price according to "
                "[RBI's accounting policy](https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx?Id=1442). "
                "This series uses the same valuation, so it matches the reserves RBI publishes (US$ 737.8 bn at "
                "end-September 2026). The IMF also publishes a version with gold at full market price, which was "
                "about US$ 12 bn higher at end-September 2026. Gold is still revalued as its price moves, so reserves "
                "can rise or fall with gold prices (and with the dollar value of non-dollar assets) even when the RBI "
                "does nothing. RBI's weekly figures are for a Friday, not the month end, so they can differ from "
                "this month-end value.",
        "kind": "monthly",
        "metric": "FX reserves",
        "fmt": "${:,.1f} bn",
        "change": "level_pct",
        "change_unit": "bn",
    },
    "gdp_growth": {
        "title": "Real GDP growth",
        "direction": None,
        "why": "Faster growth draws in foreign investment, which supports the rupee. A slowdown makes India a less "
               "attractive place to put money.",
        "units": "Year-on-year % change",
        "frequency": "Quarterly (Indian fiscal quarters; Q1 = April to June)",
        "sources": [("Ministry of Statistics and Programme Implementation (MOSPI), National Accounts, eSankhyiki API",
                     "https://esankhyiki.mospi.gov.in/")],
        "transform": "Year-on-year % change in real GDP (constant prices), comparing each quarter with the same quarter "
                     "a year earlier inside one base-year series. Up to Jan-Mar 2023: 2011-12 base. From Apr-Jun 2023: "
                     "2022-23 base. No growth rate compares a quarter from one base with a quarter from the other.",
        "kind": "quarterly",
        "metric": "Real GDP growth",
        "fmt": "{:.1f}%",
        "change": "pp",
    },
    "current_account": {
        "title": "Current account balance",
        "direction": None,
        "why": "A deficit means India needs more dollars than it earns from trade, services and remittances, so it "
               "relies on foreign capital. Bigger deficits put more pressure on the rupee.",
        "units": "% of GDP (negative = deficit)",
        "frequency": "Quarterly (calendar quarters, shown as Indian fiscal quarters in hover)",
        "sources": [("Current account in US$: International Monetary Fund, Balance of Payments (data reported by "
                     "Reserve Bank of India)", "https://data.imf.org/en/datasets/IMF.STA:BOP"),
                    ("Nominal GDP: MOSPI National Accounts", "https://esankhyiki.mospi.gov.in/"),
                    ("INR per USD: Federal Reserve Board, H.10", "https://www.federalreserve.gov/releases/h10/"),
                    ("Check against RBI's own figures: RBI BoP press releases",
                     "https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=63493")],
        "transform": "Calculated. Current account (US$) divided by nominal GDP for the same quarter, converted from "
                     "rupees to dollars at that quarter's average H.10 INR per USD rate, times 100. Orange line: "
                     "sum of the last 4 quarters of the current account divided by the sum of the last 4 quarters of GDP. "
                     "GDP uses the 2011-12 base before Apr-Jun 2022 and the 2022-23 base after. RBI publishes this "
                     "ratio rounded to one decimal; recent quarters match it within 0.1 percentage point.",
        "kind": "quarterly",
        "metric": "Current account, % of GDP",
        "fmt": "{:+.2f}%",
        "change": "pp",
    },
}

EVENTS = [  # shown on the exchange rate chart
    ("2016-11-08", "Demonetisation"),
    ("2020-03-11", "COVID declared pandemic"),
    ("2022-03-16", "Fed starts hiking"),
]


# --------------------------------------------------------------------------- data

def _mtime_key() -> float:
    return max((p.stat().st_mtime for p in DATA_DIR.glob("*")), default=0.0)


@st.cache_data(show_spinner=False)  # data_version (file mtime) is part of the cache key
def load_all(data_version: float) -> tuple[dict, dict]:
    meta = json.loads((DATA_DIR / "metadata.json").read_text()) if (DATA_DIR / "metadata.json").exists() else {}
    frames = {}
    for sid in SERIES:
        path = DATA_DIR / f"{sid}.csv"
        if path.exists():
            frames[sid] = pd.read_csv(path, parse_dates=["date"]).sort_values("date").reset_index(drop=True)
    return frames, meta


def fiscal_label(d: pd.Timestamp) -> str:
    """Quarter starting at d, written as months plus Indian fiscal quarter."""
    months = {1: "Jan-Mar", 4: "Apr-Jun", 7: "Jul-Sep", 10: "Oct-Dec"}[d.month]
    fq = {4: 1, 7: 2, 10: 3, 1: 4}[d.month]
    fy = d.year if d.month >= 4 else d.year - 1
    return f"{months} {d.year} (Q{fq} FY{fy}-{str(fy + 1)[2:]})"


def date_label(d: pd.Timestamp, kind: str) -> str:
    if kind == "daily":
        return d.strftime("%-d %b %Y")
    if kind == "monthly":
        return d.strftime("%b %Y")
    return fiscal_label(d)


def year_earlier(df: pd.DataFrame) -> tuple[pd.Timestamp, float] | None:
    s = df.dropna(subset=["value"]).set_index("date")["value"]
    target = s.index[-1] - pd.DateOffset(years=1)
    earlier = s[s.index <= target]
    if earlier.empty or (target - earlier.index[-1]).days > 10:
        return None
    return earlier.index[-1], float(earlier.iloc[-1])


def last_change(df: pd.DataFrame) -> tuple[pd.Timestamp, float] | None:
    """Date and size of the most recent change in a step series (e.g. the policy rate)."""
    s = df.dropna(subset=["value"]).set_index("date")["value"]
    diffs = s.diff()
    changed = diffs[diffs.abs() > 1e-9]
    if changed.empty:
        return None
    return changed.index[-1], float(changed.iloc[-1])


def cpi_base_note(df: pd.DataFrame) -> str:
    """Explain when the year-earlier CPI figure comes from a different base than the latest one."""
    d = df.dropna(subset=["value"]).set_index("date")
    prev = year_earlier(df)
    if prev is None or "base" not in d:
        return ""
    latest_base, prev_base = d["base"].iloc[-1], d.loc[prev[0], "base"]
    if latest_base == prev_base:
        return ""
    return (f"The year-earlier figure ({prev[0].strftime('%b %Y')}: {prev[1]:.2f}%) comes from the old "
            f"{prev_base.replace('=', ' = ')} CPI series; the latest is from the {latest_base.replace('=', ' = ')} series.")


def fmt_change(info: dict, latest: float, prev: float) -> str | None:
    """Change versus one year earlier, or None if unchanged."""
    diff = latest - prev
    if abs(diff) < 0.005:
        return None
    kind = info["change"]
    pct = (latest / prev - 1) * 100
    if kind == "pp":
        return f"{diff:+.2f} pp"
    if kind == "pct":
        return f"{pct:+.1f}%"
    if info.get("change_unit") == "bn":
        return f"{diff:+,.1f} bn ({pct:+.1f}%)"
    return f"{diff:+.2f} {info.get('change_unit', '')} ({pct:+.1f}%)"


# --------------------------------------------------------------------------- charts

def base_layout(fig: go.Figure, y_title: str, height: int = 340, legend: bool = False) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=8, r=8, t=28 if legend else 8, b=8),
        hovermode="x unified", showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0),
        yaxis=dict(title=y_title, gridcolor="rgba(128,128,128,0.18)", zeroline=False),
        xaxis=dict(showgrid=False),
    )
    return fig


def vline(fig: go.Figure, x, text: str, dash: str = "dash", y: float = 1.0) -> None:
    # add_shape + add_annotation (not add_vline) so it works with date axes in every Plotly version
    fig.add_shape(type="line", x0=x, x1=x, xref="x", y0=0, y1=1, yref="paper",
                  line=dict(color=NEUTRAL, width=1.5, dash=dash))
    fig.add_annotation(x=x, y=y, xref="x", yref="paper", text=text, showarrow=False,
                       xanchor="left", yanchor="top", xshift=4, font=dict(size=11, color=NEUTRAL), align="left")


def hline(fig: go.Figure, y: float) -> None:
    fig.add_shape(type="line", x0=0, x1=1, xref="paper", y0=y, y1=y, yref="y",
                  line=dict(color=NEUTRAL, width=1))


def chart(sid: str, df: pd.DataFrame, meta: dict, start, end, show_events: bool) -> go.Figure:
    d = df[(df["date"] >= pd.Timestamp(start)) & (df["date"] <= pd.Timestamp(end))]
    fig = go.Figure()

    if sid == "fx_inr_usd":
        fig.add_trace(go.Scatter(x=d["date"], y=d["value"], mode="lines", line=dict(color=BLUE, width=2),
                                 name="INR per USD", hovertemplate="%{y:.2f} INR per USD<extra></extra>"))
        if show_events:
            for i, (x, label) in enumerate(EVENTS):
                if pd.Timestamp(start) <= pd.Timestamp(x) <= pd.Timestamp(end):
                    vline(fig, x, label, dash="dot", y=1.0 - 0.08 * i)
        return base_layout(fig, "INR per 1 USD")

    if sid == "reer":
        hline(fig, 100)
        fig.add_trace(go.Scatter(x=d["date"], y=d["value"], mode="lines", line=dict(color=BLUE, width=2),
                                 name="REER", hovertemplate="%{y:.1f} (2020 = 100)<extra></extra>"))
        return base_layout(fig, "Index, 2020 = 100")

    if sid == "policy_rate":
        fig.add_trace(go.Scatter(x=d["date"], y=d["value"], mode="lines", line=dict(color=BLUE, width=2, shape="hv"),
                                 name="Repo rate", hovertemplate="%{y:.2f}%<extra></extra>"))
        return base_layout(fig, "% per year")

    if sid == "cpi_inflation":
        fig.add_shape(type="rect", x0=0, x1=1, xref="paper", y0=2, y1=6, yref="y", fillcolor=BAND, line_width=0,
                      layer="below")
        fig.add_shape(type="line", x0=0, x1=1, xref="paper", y0=4, y1=4, yref="y",
                      line=dict(color="#52514e", width=1.5, dash="dash"))
        # Label for the band and target line, above the plot so it never sits on the data
        fig.add_annotation(x=0, y=1.0, xref="paper", yref="paper", xanchor="left", yanchor="bottom",
                           showarrow=False, font=dict(size=12, color="#52514e"),
                           text="RBI target 4%, tolerance band 2% to 6%")
        custom = d["base"].map(lambda b: f"base {b.replace('=', ' = ')}" if b != "IMF" else "IMF backup")
        fig.add_trace(go.Scatter(x=d["date"], y=d["value"], mode="lines", line=dict(color=BLUE, width=2),
                                 name="CPI inflation", customdata=custom,
                                 hovertemplate="%{y:.2f}% (%{customdata})<extra></extra>"))
        switch = meta.get("base_switch")
        if switch and pd.Timestamp(start) <= pd.Timestamp(switch) <= pd.Timestamp(end):
            vline(fig, switch, "New CPI base<br>2024 = 100", y=1.0)
        fig = base_layout(fig, "% year on year")
        fig.update_layout(margin=dict(t=30))
        return fig

    if sid == "rate_gap":
        hline(fig, 0)
        fig.add_trace(go.Scatter(
            x=d["date"], y=d["value"], mode="lines", line=dict(color=BLUE, width=2), name="Gap",
            customdata=d[["india_10y", "us_10y"]].values,
            hovertemplate="Gap %{y:.2f} pp<br>India 10y %{customdata[0]:.2f}%<br>US 10y %{customdata[1]:.2f}%<extra></extra>"))
        return base_layout(fig, "Percentage points")

    if sid == "fx_reserves":
        fig.add_trace(go.Scatter(x=d["date"], y=d["value"], mode="lines", line=dict(color=BLUE, width=2),
                                 name="Reserves", hovertemplate="$%{y:,.1f} bn<extra></extra>"))
        return base_layout(fig, "US$ billions")

    if sid == "gdp_growth":
        labels = d["date"].map(fiscal_label)
        fig.add_trace(go.Bar(x=d["date"], y=d["value"], marker=dict(color=BLUE), name="Real GDP growth",
                             customdata=list(zip(labels, d["base"])),
                             hovertemplate="%{customdata[0]}: %{y:.1f}% (%{customdata[1]} base)<extra></extra>"))
        hline(fig, 0)
        switch = meta.get("base_switch")
        if switch and pd.Timestamp(start) <= pd.Timestamp(switch) <= pd.Timestamp(end):
            # put the line between the last old-base bar and the first new-base bar
            x = pd.Timestamp(switch) - pd.Timedelta(days=45)
            vline(fig, x, "Source switches to<br>2022-23 base", y=0.12)
        fig.update_layout(bargap=0.15)
        return base_layout(fig, "% year on year")

    if sid == "current_account":
        labels = d["date"].map(fiscal_label)
        fig.add_trace(go.Bar(x=d["date"], y=d["value"], marker=dict(color=BLUE), name="Quarter",
                             customdata=list(zip(labels, d["ca_usd_bn"])),
                             hovertemplate="%{customdata[0]}: %{y:+.2f}% of GDP (US$ %{customdata[1]:+.1f} bn)<extra></extra>"))
        fig.add_trace(go.Scatter(x=d["date"], y=d["rolling_4q"], mode="lines", line=dict(color=ORANGE, width=2),
                                 name="Last 4 quarters", hovertemplate="4-quarter: %{y:+.2f}% of GDP<extra></extra>"))
        hline(fig, 0)
        fig.update_layout(bargap=0.15)
        return base_layout(fig, "% of GDP", legend=True)

    raise KeyError(sid)


def footnote(sid: str, info: dict, df: pd.DataFrame, meta: dict) -> str:
    latest = df.dropna(subset=["value"])["date"].iloc[-1]
    sources = "; ".join(f"[{name}]({url})" for name, url in info["sources"])
    source_used = meta.get("source_used", "")
    # Say how the Fed data was actually obtained on the last successful refresh
    if sid == "fx_inr_usd":
        sources += ("; accessed via [FRED (DEXINUS)](https://fred.stlouisfed.org/series/DEXINUS)" if "FRED" in source_used
                    else "; downloaded from the [H.10 historical data page for India]"
                         "(https://www.federalreserve.gov/releases/h10/hist/dat00_in.htm) (backup: FRED DEXINUS)")
    if sid == "rate_gap":
        sources += ("; US yield accessed via [FRED (GS10)](https://fred.stlouisfed.org/series/GS10)" if "FRED" in source_used
                    else "; US yield downloaded from the Fed's Data Download Program (backup: FRED GS10)")
    if sid == "cpi_inflation" and source_used.startswith("IMF"):
        sources = ("**Backup in use:** [International Monetary Fund, CPI dataset](https://data.imf.org/en/datasets/IMF.STA:CPI) "
                   "(MOSPI download failed on the last refresh). Primary: " + sources)
    lines = [
        f"**Units:** {info['units']}",
        f"**Frequency:** {info['frequency']}",
        f"**Latest observation:** {date_label(latest, info['kind'])}",
        f"**Source:** {sources}",
        f"**Transformation:** {info['transform']}",
    ]
    if sid == "cpi_inflation":
        lines.append("**Base change:** MOSPI moved CPI to a new base (2024 = 100) from January 2026, with new weights "
                     "and item basket. The dashed line marks the switch. Rates on either side come from different "
                     "index series, so treat small jumps around the line with care.")
        base_note = cpi_base_note(df)
        if base_note:
            lines.append(f"**Year-earlier comparison:** {base_note}")
    if info.get("note"):
        lines.append(f"**Note:** {info['note']}")
    # Escape "$" so Streamlit markdown does not read "US$ ... US$" as LaTeX math
    return "  \n".join(lines).replace("$", "\\$")


# --------------------------------------------------------------------------- page

st.set_page_config(page_title="India Rupee Dashboard", page_icon="₹", layout="wide")

frames, meta = load_all(_mtime_key())
series_meta = meta.get("series", {})

st.title("India: what is driving the rupee?")
st.markdown("**Question:** Is the Indian rupee likely to keep weakening against the US dollar, and what is driving it?")


def show_time(iso: str | None) -> str:
    if not iso:
        return "never"
    t = datetime.fromisoformat(iso)
    utc = t.astimezone(ZoneInfo("UTC"))
    ct = t.astimezone(ZoneInfo("America/Chicago"))
    return (f"{utc.strftime('%-d %b %Y, %H:%M')} UTC "
            f"({ct.strftime('%-d %b %Y, %-I:%M %p')} US Central, {ct.strftime('%Z')})")


st.markdown(f"**Last successful refresh:** {show_time(meta.get('last_successful_refresh_utc'))}")
st.caption("This is when the data was last downloaded from the sources. Each series has its own latest observation "
           "date (shown on the cards and under each chart), which is usually earlier because publishers release "
           "with a lag.")

failed = meta.get("last_run_failures") or []
if failed:
    names = ", ".join(SERIES[s]["metric"] for s in failed if s in SERIES)
    st.warning(f"The latest refresh attempt ({show_time(meta.get('last_run_utc'))}) could not download: {names}. "
               "Those charts show the last data that downloaded successfully.")
for sid, m in series_meta.items():
    if m.get("warning"):
        st.info(f"{SERIES.get(sid, {}).get('metric', sid)}: {m['warning']}")

missing = [s for s in SERIES if s not in frames]
if missing:
    st.error(f"No saved data for: {', '.join(missing)}. Run `python fetch_data.py`.")

# Headline numbers
st.subheader("Latest readings")
st.caption("Latest value of each indicator, the date it refers to, and the change versus one year earlier.")
order = list(SERIES)
for row in (order[:4], order[4:]):
    cols = st.columns(4)
    for col, sid in zip(cols, row):
        if sid not in frames:
            continue
        info, df = SERIES[sid], frames[sid].dropna(subset=["value"])
        latest_d, latest_v = df["date"].iloc[-1], float(df["value"].iloc[-1])
        prev = year_earlier(df)
        delta = fmt_change(info, latest_v, prev[1]) if prev else None
        when = date_label(latest_d, info["kind"])
        if sid == "policy_rate":
            # A year-on-year comparison hides moves in between, so show the last actual change instead
            lc = last_change(df)
            delta = f"{lc[1]:+.2f} pp (last change)" if lc else None
            note = f"As of {when}. Last change: {lc[1]:+.2f} pp on {lc[0].strftime('%-d %b %Y')}." if lc \
                else f"As of {when}. No change in the data shown."
            if prev:
                note += f" One year earlier ({date_label(prev[0], info['kind'])}): {prev[1]:.2f}%."
        elif prev is None:
            note = f"As of {when}. No value one year earlier."
        elif delta is None:
            note = f"As of {when}. Unchanged vs {date_label(prev[0], info['kind'])}."
        else:
            note = f"As of {when}. Change vs {date_label(prev[0], info['kind'])}."
        if sid == "cpi_inflation":
            note += " " + cpi_base_note(df)
        with col.container(border=True):
            st.metric(info["metric"], info["fmt"].format(latest_v), delta, delta_color="off",
                      help=info["direction"] or None)
            st.caption(note)

st.caption("Direction check: **INR per USD up = rupee weaker.** **REER up = rupee stronger in real terms.** "
           "The two exchange rate measures move in opposite directions.")

# Date range control (applies to every chart)
st.subheader("Charts")
all_dates = pd.concat([f["date"] for f in frames.values()]) if frames else pd.Series([pd.Timestamp(DEFAULT_START)])
min_d, max_d = all_dates.min().date(), all_dates.max().date()
c1, c2 = st.columns([4, 1])
start, end = c1.slider("Date range (applies to all charts)", min_value=min_d, max_value=max_d,
                       value=(max(DEFAULT_START, min_d), max_d), format="MMM YYYY")
show_events = c2.toggle("Event markers", value=True, help="Demonetisation, COVID, Fed hikes on the exchange rate chart")

for pair in (order[0:2], order[2:4], order[4:6], order[6:8]):
    cols = st.columns(2, gap="large")
    for col, sid in zip(cols, pair):
        if sid not in frames:
            continue
        info, df, m = SERIES[sid], frames[sid], series_meta.get(sid, {})
        with col:
            st.markdown(f"#### {info['title']}")
            if info["direction"]:
                st.markdown(f"**{info['direction']}**")
            st.markdown(f"*Why it matters:* {info['why']}")
            st.plotly_chart(chart(sid, df, m, start, end, show_events), config={"displayModeBar": False})
            st.caption(footnote(sid, info, df, m))
            with st.expander("Show data table"):
                d = df[(df["date"] >= pd.Timestamp(start)) & (df["date"] <= pd.Timestamp(end))]
                st.dataframe(d.sort_values("date", ascending=False), hide_index=True, width="stretch")

# Data status
st.subheader("Data status")
rows = []
for sid, info in SERIES.items():
    m = series_meta.get(sid, {})
    latest = pd.Timestamp(m["latest_date"]) if m.get("latest_date") else None
    rows.append({
        "Series": info["metric"],
        "Latest observation": date_label(latest, info["kind"]) if latest is not None else "",
        "Last downloaded (UTC)": (m.get("last_success_utc") or "")[:16].replace("T", " "),
        "Last attempt": m.get("status", "unknown"),
        "Source used": m.get("source_used", ""),
    })
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
st.caption("Data is refreshed by `fetch_data.py` (run daily by a GitHub Actions workflow). The dashboard only reads "
           "the saved files in `data/`. Primary sources only: central banks, national statistics offices, IMF, BIS, "
           "OECD. FRED is used only as a backup route to Federal Reserve series.")

# Refresh log
st.subheader("Refresh log")
log_path = DATA_DIR / "refresh_log.csv"
if not log_path.exists():
    st.caption("No refresh log yet. It is created by the first run of `fetch_data.py`.")
else:
    log = pd.read_csv(log_path)
    runs = log["run_time_utc"].drop_duplicates().sort_values(ascending=False).head(10)
    recent = log[log["run_time_utc"].isin(runs)]
    summary = []
    for run in runs:
        r = recent[recent["run_time_utc"] == run]
        ok = int((r["status"] == "ok").sum())
        failed_ids = r.loc[r["status"] != "ok", "series"].tolist()
        t = pd.Timestamp(run, tz="UTC")
        summary.append({
            "Run (UTC)": t.strftime("%Y-%m-%d %H:%M"),
            "Run (US Central)": t.tz_convert("America/Chicago").strftime("%Y-%m-%d %-I:%M %p %Z"),
            "Overall status": r["overall_status"].iloc[0],
            "Series OK": f"{ok} of {len(r)}",
            "Failed (previous data kept)": ", ".join(SERIES.get(s, {}).get("metric", s) for s in failed_ids) or "none",
        })
    st.caption("The last 10 runs of `fetch_data.py`, newest first. One row per series per run is stored in "
               "`data/refresh_log.csv`.")
    st.dataframe(pd.DataFrame(summary), hide_index=True, width="stretch")
    with st.expander("Show per-series detail for these runs"):
        detail = recent.sort_values(["run_time_utc", "series"], ascending=[False, True]).copy()
        detail["series"] = detail["series"].map(lambda s: SERIES.get(s, {}).get("metric", s))
        st.dataframe(detail, hide_index=True, width="stretch")
