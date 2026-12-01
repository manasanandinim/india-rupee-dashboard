# Verification

How the dashboard's numbers were checked, and evidence that the automatic refresh works.

Checked on 30 November 2026 (US Central) / 1 December 2026 (UTC), against the data committed by refresh run [46553348210](https://github.com/manasanandinim/india-rupee-dashboard/actions/runs/46553348210). FX reserves were rechecked after the switch described in 1c, against run [46558049037](https://github.com/manasanandinim/india-rupee-dashboard/actions/runs/46558049037). The live app showed US$ 737.8 bn afterwards.

## 1. Data checks

**Method.** For each series, the latest observation on the dashboard was compared with the original publisher's own human-readable release or table, **not** the API file the dashboard downloads. Calculated series are recomputed by hand from published inputs.

| Series | Observation date | Dashboard value | Source value | Source | Match | Notes |
|---|---|---|---|---|---|---|
| INR per USD | 27 Nov 2026 | 92.99 | 92.9900 | [Federal Reserve H.10 release, 30 Nov 2026](https://www.federalreserve.gov/releases/h10/current/) | Yes | India row, "Nov. 27" column. The same release shows 92.9100 for 23 Nov. |
| REER, broad (2020 = 100) | Oct 2026 | 91.28 | 91.280 | [BIS Data Portal, India broad REER, table view](https://data.bis.org/topics/EER/BIS%2CWS_EER%2C1.0/M.R.B.IN?view=observations) | Yes | Row "2026-10-31". |
| RBI repo rate | 19 Oct 2026 (last change 7 Oct 2026) | 5.50%, last change +0.25 pp on 7 Oct 2026 | "increase the policy repo rate ... by 25 bps to 5.50 per cent" | [RBI, Governor's Statement, 7 Oct 2026](https://rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=63744) | Yes | Paragraph 3. The dashboard's data comes via BIS, which records the change on 7 Oct 2026. |
| CPI inflation (All India, combined) | Oct 2026 | 6.09% | 6.09% (index 110.05) | [MOSPI CPI press release for October 2026, 12 Nov 2026 (PDF)](https://www.mospi.gov.in/uploads/latestReleases/latest_release_1794478693814_7c90e80f-9e64-4aa4-b44a-1dc727b0fed9_Press_Release_of_CPI_for_October_2026_.pdf) | Yes | Page 1 table, "October, 2026 (Provisional)", Combined. Published rate, not calculated by the dashboard. |
| India 10-year yield | Oct 2026 | 7.38% | 7.38 | [OECD Data Explorer, India long-term interest rates](https://data-explorer.oecd.org/vis?df[ds]=dsDisseminateFinalDMZ&df[id]=DSD_STES%40DF_FINMARK&df[ag]=OECD.SDD.STES&dq=IND.M.IRLT.PA.....&pd=2026-06%2C2026-10&vw=tb) | Yes | Column "2026-Oct". |
| US 10-year Treasury yield | Oct 2026 | 5.13% | 5.131% (calculated, see 1b) | [US Treasury, daily par yield curve rates, October 2026](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve&field_tdr_date_value_month=202610) | Yes | The [Fed H.15 release page](https://www.federalreserve.gov/releases/h15/) only shows the current week (10-year 4.94% on 27 Nov), so October's average was rebuilt from the Treasury's daily table. Treasury produces the constant-maturity yields that H.15 republishes. |
| **Rate gap (India minus US)** | Oct 2026 | 2.25 pp | 2.249 pp (calculated, see 1b) | OECD and US Treasury, above | Yes | Rounding. |
| FX reserves (gold at RBI's valuation) | Sep 2026 (end of month) | 737.80 US$ bn (737,796.49 mn) | 737,784.10 US$ mn | [RBI, International Reserves / Foreign Currency Liquidity template, September 2026](https://www.rbi.org.in/scripts/Bs_sddsviewhtmldetails.aspx?pg=IMF31102026.html) | Yes | Difference US$ 12.39 mn (0.002%), from how SDRs are converted to dollars. Matches after switching to the IMF series that values gold as RBI does (`TRGNV`). The first check, against the IMF full market-value series (`TRGMV`, 749.95 bn), did **not** match. See 1c for why the series was switched. The same 737.78 bn appears in RBI's [Half Yearly Report on Management of Foreign Exchange Reserves, Apr-Sep 2026](https://rbi.org.in/scripts/PublicationsView.aspx?Id=24125) (25 Nov 2026). |
| **Real GDP growth** | Jul-Sep 2026 (Q2 FY2026-27) | 7.92% | 7.9% (inputs and recalculation in 1b) | [MOSPI press note on GDP estimates for Q2 2026-27, 30 Nov 2026 (PDF)](https://www.mospi.gov.in/uploads/latestReleases/latest_release_1796034726977_7aa38d5e-44ef-4eda-9a1c-43e6f4666502_Press_Note_on_GDP_Estimates_for_Q2_2026-27.pdf) | Yes | MOSPI rounds to one decimal. Statement 1, GDP row. |
| **Current account, % of GDP** | Apr-Jun 2026 (Q1 FY2026-27) | -0.45% | -0.5% (inputs and recalculation in 1b) | [RBI, Developments in India's Balance of Payments, Q1 2026-27, 1 Sep 2026](https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=63493) | Yes | RBI rounds to one decimal: -0.452 rounds to -0.5. Difference 0.05 pp. |

### 1b. Calculated series, redone by hand

**Rate gap, October 2026**

| Input | Value | Source |
|---|---|---|
| India 10-year yield, Oct 2026 | 7.38% | OECD Data Explorer |
| US 10-year yield, 21 trading days in Oct 2026 | 5.24, 5.28, 5.31, 5.27, 5.28, 5.22, 5.24, 5.21, 5.19, 5.10, 5.09, 5.15, 5.12, 5.13, 4.96, 5.00, 5.00, 4.99, 5.05, 4.98, 4.94 | US Treasury daily table |
| Sum of the 21 days | 107.75 | |
| US monthly average | 107.75 / 21 = **5.131%** (dashboard: 5.13) | |
| Gap | 7.38 - 5.131 = **2.249 pp** (dashboard: 2.25) | |

**Real GDP growth, July to September 2026**

| Input | Value | Source |
|---|---|---|
| Real GDP (constant prices), Q2 2026-27 | ₹81,38,585 crore | MOSPI press note, Statement 1 |
| Real GDP (constant prices), Q2 2025-26 | ₹75,41,258 crore | same |
| Growth | 81,38,585 / 75,41,258 - 1 = 0.07921 = **7.92%** | MOSPI: 7.9% |

Both quarters are on the 2022-23 base, so no growth rate crosses base years.

**Current account, % of GDP, April to June 2026**

| Input | Value | Source |
|---|---|---|
| Current account balance | -US$ 4,219.16 mn | IMF Balance of Payments (dashboard input). RBI release: "US$ 4.2 billion" deficit |
| Nominal GDP (current prices), Q1 2026-27 | ₹88,26,871 crore | MOSPI press note, 30 Nov 2026, Statement at current prices |
| Average INR per USD, Apr-Jun 2026 | 5,961.40 / 63 trading days = 94.6254 | Federal Reserve H.10 daily rates |
| GDP in US$ | 88,26,871 crore x 10^7 / 94.6254 = US$ 932.82 bn | |
| Ratio | -4.21916 / 932.82 x 100 = **-0.452%** (dashboard: -0.45) | RBI: -0.5% |

Earlier quarters were also compared with RBI's press releases: Jan-Mar 2026 dashboard +0.63% vs RBI +0.7%, Oct-Dec 2025 dashboard -1.57% vs RBI's revised -1.5%. Both are within 0.1 pp.

**CPI inflation** is not calculated by the dashboard. It shows MOSPI's published year-on-year rates. The year-earlier figure (October 2025, 0.25%) comes from the old 2012 = 100 series.

### 1c. FX reserves: why the first check failed, and the switch

Both figures refer to **end-September 2026** and use the same IMF template definition (official reserve assets). The only difference is the value put on India's gold.

| Component (US$ mn) | RBI monthly template, Sep 2026 | IMF data, gold at RBI's valuation (`TRGNV`) | IMF data used by the dashboard (`TRGMV`) |
|---|---|---|---|
| Foreign currency assets | 608,260.56 | 608,260.56 | 608,260.56 |
| Reserve position in the IMF | 4,802.79 | 4,802.90 | 4,802.90 |
| SDRs | 18,644.10 | 18,656.38 | 18,656.38 |
| Gold | 106,076.65 (28.3093 mn troy oz) | 106,076.65 | **118,228.18** (by subtraction) |
| **Total official reserve assets** | **737,784.10** | **737,796.49** | **749,948.02** |

- **Gap:** 749,948.02 - 737,784.10 = **US$ 12,163.92 mn**.
  - Gold: 118,228.18 - 106,076.65 = 12,151.53 mn (99.9% of the gap).
  - SDRs and IMF reserve position: 12.39 mn, a small difference in how each converts SDR amounts to dollars.
- **Gold price implied by each figure:** RBI's US$ 106,076.65 mn for 28.3093 mn troy ounces is US$ 3,747 per ounce. The IMF market-value series implies US$ 4,176 per ounce. RBI's value is 89.7% of the market value.
- **The IMF's other version matches RBI:** the IMF series with gold at RBI's valuation (`TRGNV`, US$ 737,796.49 mn) is within US$ 12 mn of RBI's template.
- **Why RBI's gold is lower:** RBI's accounting policy says gold "is revalued on a daily basis at ninety (90) per cent of the London Bullion Market Association (LBMA) gold price in US dollar" ([RBI Annual Report 2024-25, Chapter XII, The Reserve Bank's Accounts, policy 2.3(a)](https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx?Id=1442); the 2023-24 report has the same wording). That policy is for RBI's balance sheet. That the reserves template uses the same valuation is inferred: RBI's gold is 89.7% of the IMF market value, consistent with 90% of the LBMA price on a slightly different date.
- **Decision (30 Nov 2026):** the dashboard switched from `TRGMV` to `TRGNV` so it matches the reserves RBI publishes. The chart note explains the valuation and that the full market-value series was about US$ 12 bn higher at end-September 2026.
- **Weekly vs month-end:** RBI's Weekly Statistical Supplement reports reserves for a Friday (for example US$ 785.7 bn on 4 Sep 2026). Weekly figures can differ from the month-end value because of the date and movements in gold prices and exchange rates.

## 2. Evidence to screenshot

Open each page, find the number, and take the screenshot.

| # | Page | What to capture |
|---|---|---|
| 1 | https://www.federalreserve.gov/releases/h10/current/ | Release date "November 30, 2026" and the INDIA row: **92.9100** under Nov. 23, **92.9900** under Nov. 27 |
| 2 | https://data.bis.org/topics/EER/BIS%2CWS_EER%2C1.0/M.R.B.IN?view=observations | Title "Real effective exchange rate, India / Broad basket" and row **2026-10-31: 91.280** |
| 3 | https://rbi.org.in/scripts/BS_PressReleaseDisplay.aspx?prid=63744 | Date "Oct 07, 2026" and paragraph 3: "by 25 bps to **5.50 per cent**" |
| 4 | [MOSPI CPI release, October 2026 (PDF)](https://www.mospi.gov.in/uploads/latestReleases/latest_release_1794478693814_7c90e80f-9e64-4aa4-b44a-1dc727b0fed9_Press_Release_of_CPI_for_October_2026_.pdf) | Page 1 table, October 2026 (Provisional), Combined: inflation **6.09**, index **110.05** |
| 5 | [OECD Data Explorer, India long-term rates](https://data-explorer.oecd.org/vis?df[ds]=dsDisseminateFinalDMZ&df[id]=DSD_STES%40DF_FINMARK&df[ag]=OECD.SDD.STES&dq=IND.M.IRLT.PA.....&pd=2026-06%2C2026-10&vw=tb) | Reference area India, Long-term interest rates, **2026-Oct: 7.38** |
| 6 | [US Treasury daily yields, October 2026](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve&field_tdr_date_value_month=202610) | The **10 Yr** column, 10/01/2026 (5.24) to 10/30/2026 (4.94), 21 rows. Two screenshots if it does not fit |
| 7 | https://www.rbi.org.in/scripts/Bs_sddsviewhtmldetails.aspx?pg=IMF31102026.html | "September 2026" header, **A. Official reserve assets 737784.10**, and the gold line **1,06,076.65** (compare with the dashboard's **$737.8 bn**) |
| 7b | https://www.rbi.org.in/Scripts/AnnualReportPublications.aspx?Id=1442 | Section 2.3 a) Gold: "revalued on a daily basis at **ninety (90) per cent** of the London Bullion Market Association (LBMA) gold price" |
| 8 | [MOSPI GDP press note, Q2 2026-27 (PDF)](https://www.mospi.gov.in/uploads/latestReleases/latest_release_1796034726977_7aa38d5e-44ef-4eda-9a1c-43e6f4666502_Press_Note_on_GDP_Estimates_for_Q2_2026-27.pdf) | Page 1 key highlight "**7.9%** in Q2 of FY 2026-27"; Statement 1 GDP row at constant prices **75,41,258** and **81,38,585**; the current-price GDP row **88,26,871** (Q1 2026-27) |
| 9 | https://www.rbi.org.in/Scripts/BS_PressReleaseDisplay.aspx?prid=63493 | Date "Sep 01, 2026" and "current account deficit stood at **US$ 4.2 billion (0.5 per cent of GDP)** in Q1:2026-27" |
| 10 | https://india-rupee-dashboard.streamlit.app/ | The "Latest readings" cards, showing every value checked above |

## 3. Refresh evidence

Every refresh run so far. US Central times are CST (UTC-6).

| # | Run time (UTC) | US Central | Type | Result | Link |
|---|---|---|---|---|---|
| 1 | 1 Dec 2026, 00:34 | 30 Nov, 6:34 PM | Manual, local (my laptop, first build) | Success, 8 of 8. Before the refresh log existed | none (local) |
| 2 | 1 Dec 2026, 00:41 | 30 Nov, 6:41 PM | Manual, local | Success, 8 of 8. Before the refresh log existed | none (local) |
| 3 | 1 Dec 2026, 00:49 | 30 Nov, 6:49 PM | Manual, local | Success, 8 of 8. First rows in `refresh_log.csv` | none (local) |
| 4 | 1 Dec 2026, 01:09 | 30 Nov, 7:09 PM | Manual (`workflow_dispatch`), GitHub Actions | **Partial: 6 of 8.** INR per USD and rate gap failed | [run 46551014184](https://github.com/manasanandinim/india-rupee-dashboard/actions/runs/46551014184) |
| 5 | about 1 Dec 2026, 01:24 | 30 Nov, about 7:24 PM | Manual, local test of the fix | Success, 8 of 8. Results discarded, not committed or logged | none (local) |
| 6 | 1 Dec 2026, 01:26 | 30 Nov, 7:26 PM | Manual (`workflow_dispatch`), GitHub Actions | **Success: 8 of 8**, 40 seconds | [run 46553348210](https://github.com/manasanandinim/india-rupee-dashboard/actions/runs/46553348210) |
| 7 | 1 Dec 2026, 02:01 | 30 Nov, 8:01 PM | Manual, local test of the FX reserves switch | Success, 8 of 8. Reserves 737.80 bn. Results discarded, not committed or logged | none (local) |
| 8 | 1 Dec 2026, 02:03 | 30 Nov, 8:03 PM | Manual (`workflow_dispatch`), GitHub Actions | **Success: 8 of 8**, first run with reserves at RBI's gold valuation (737.80 bn) | [run 46558049037](https://github.com/manasanandinim/india-rupee-dashboard/actions/runs/46558049037) |

No scheduled run has happened yet. The first is due at 13:17 UTC on 1 December 2026 (7:17 AM US Central).

**The partial run (run 4).**
- **What failed:** FRED did not respond to GitHub's servers. Each request timed out after 120 seconds, three times, for both FRED series. That made the INR per USD rate and the US 10-year yield (needed for the rate gap) fail, and the run took 13 minutes.
- **Nothing was lost:** `fetch_data.py` never overwrites a series with a failed download. The previous CSVs were kept, the run was logged as `partial` with the error for each failed series, and the workflow still committed the six series that succeeded (commit `6d47a2d`).
- **Why GitHub showed a green tick:** the workflow only fails when all eight series fail, so a partial refresh shows as passed with a warning annotation: "Partial refresh. Failed series (previous data kept): fx_inr_usd, rate_gap".

**The fix (commit `9d56cf4`).**
- **New routes:** both Federal Reserve series are now downloaded from the Fed's own website. INR per USD comes from the H.10 historical data page for India. The US 10-year yield comes from the H.15 package, averaged by month.
- **Checks on the new routes:** they matched FRED on every overlapping day, and the H.15 monthly averages equal GS10 within 0.01 in all 179 months.
- **FRED's role now:** a backup only, with a 30-second timeout and two tries.
- **Result:** run 6 succeeded for all eight series in 40 seconds.

**INR per USD moved between the runs.** After run 4 the latest value was still **92.91 on 23 Nov 2026**, kept from before because FRED's copy only went that far. Run 6 read the Fed's own page, which already had later days, and the latest value became **92.99 on 27 Nov 2026**. The H.10 release of 30 Nov 2026 shows both values (check 1 above).

### Screenshots to take for the refresh evidence

1. **Actions overview:** https://github.com/manasanandinim/india-rupee-dashboard/actions/workflows/refresh-data.yml showing both "Refresh data" runs (manually run, 1 Dec) with their status and times.
2. **Run 4, partial:** https://github.com/manasanandinim/india-rupee-dashboard/actions/runs/46551014184 showing the yellow warning annotation "Partial refresh. Failed series (previous data kept): fx_inr_usd, rate_gap". Then click the job, expand **Download all series**, and capture the `FAILED (previous data kept)` lines and `Done: partial. 6 ok, 2 failed`.
3. **Runs 6 and 8, success:** https://github.com/manasanandinim/india-rupee-dashboard/actions/runs/46553348210. Expand **Download all series** and capture `ok: 4227 obs, latest 2026-11-27 = 92.99` and `Done: success. 8 ok, 0 failed`. Also expand **Commit updated data and log** to show the push. For run 8 (https://github.com/manasanandinim/india-rupee-dashboard/actions/runs/46558049037) capture `ok: 201 obs, latest 2026-09-01 = 737.7965` under fx_reserves.
4. **Commit history:** https://github.com/manasanandinim/india-rupee-dashboard/commits/main showing the bot's "Data refresh ..." commits by github-actions[bot].
5. **Dashboard refresh log:** on https://india-rupee-dashboard.streamlit.app/ scroll to **Refresh log**. Capture the summary table (runs at 00:49 success, 01:09 partial, 01:26 success, 02:03 success). Then open **Show per-series detail for these runs** and capture the two `failed` rows from the 01:09 run with their error text.
6. **Dashboard header:** the "Last successful refresh" line at the top of the dashboard.
