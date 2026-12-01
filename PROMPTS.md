# Prompts

Every prompt given to Claude Code in this project, word for word.

## Prompt 1 (2026-11-30)

```
I'm an MBA student in an International Finance course. I need to build a country dashboard that monitors India's economy and updates automatically. Work in this folder.

My question: Is the Indian rupee likely to keep weakening against the US dollar, and what is driving it?

WHAT TO BUILD
- A Streamlit dashboard in Python that I will deploy on Streamlit Community Cloud from a public GitHub repo.
- A separate script, fetch_data.py, that downloads every series from its source, saves each one to data/ as a CSV, and writes data/metadata.json with the time of the last successful refresh and each series' latest observation date. The dashboard should only read these saved files, so it loads fast and still works if a source is temporarily down.

INDICATORS
Use primary sources only: central banks, national statistical agencies, or international organizations (IMF, BIS, OECD, World Bank). FRED is acceptable only when it republishes an official series, and in that case name the original publisher. Do not use Trading Economics, Investing.com, news sites, or social media.
1. Exchange rate, INR per 1 USD, daily (RBI reference rate or Federal Reserve H.10)
2. Real effective exchange rate, broad index (BIS)
3. RBI policy repo rate, % (RBI or BIS central bank policy rates)
4. CPI inflation, year-on-year %, monthly (MOSPI or IMF)
5. Interest rate gap: India 10-year government bond yield minus US 10-year Treasury yield, in percentage points
6. Foreign exchange reserves, USD billions (RBI or IMF)
7. Real GDP growth, year-on-year %, quarterly (MOSPI, IMF, or OECD)
8. Current account balance, % of GDP (RBI or IMF)
If a series has no reliable source that can be downloaded automatically, tell me and suggest the closest alternative. Do not quietly switch to a weaker source.

WHAT EACH CHART MUST SHOW
Under every chart: units, data frequency, source (with a link to the original page), latest observation date, and any transformation in plain words (for example "year-on-year % change calculated from the CPI index level" or "rebased so 2015 = 100").
For the exchange rate, state the quotation convention clearly: "INR per 1 USD. A higher number means a weaker rupee."
Add a one-line plain-English caption on each chart explaining why it matters for the rupee.
Default sample period: January 2015 to the latest data, with a date range slider. This covers demonetisation, COVID, the 2022 Fed rate hikes, and recent rupee moves.

TOP OF THE DASHBOARD
- Title and my question
- "Last successful refresh: [date and time in UTC and US Central time]", shown separately from the latest observation dates of the data
- A row of headline numbers: latest value of each indicator and its change versus one year earlier

BEFORE YOU WRITE ANY CODE
Test that each source's download link or API actually works right now. Then show me a plan with a table of the series: name, original publisher, exact URL or API endpoint, units, frequency, first date available, latest date available. Wait for my OK before building.

If any API needs a key, tell me how to get one and read it from an environment variable. Never hard-code keys.

Also, since I have to submit my prompts, save every prompt I give you in this project word for word to PROMPTS.md, with the date.
```

## Prompt 2 (2026-11-30)

```
The plan looks good. Go ahead and build it, with these changes:

1. CPI inflation: MOSPI switched to a new CPI base (2024 = 100) starting January 2026. Check that your calculated year-on-year inflation for recent months matches MOSPI's published figures (September 2026 should be 5.54% and August 2026 should be 4.83%). If it does not match, use MOSPI's published year-on-year rates for the new series instead of calculating across the two bases. MOSPI released October 2026 CPI on November 12, so if the IMF dataset is still at September, use MOSPI's own eSankhyiki API as the main source and keep IMF as the backup. Add a note on the chart about the base change.

2. Real GDP growth: you are joining MOSPI's new base year (2022-23) series with older IMF history. Confirm the MOSPI call returns constant-price (real) GDP, not current-price GDP. Never calculate a growth rate that compares a quarter from one base with a quarter from the other. Mark where the source switches with a dashed vertical line and a short note.

3. Rate gap: use the monthly average US 10-year yield (GS10), not the daily one, so both yields are monthly averages before subtracting.

4. Exchange rate labels: the REER moves in the opposite direction from INR per USD. On the REER chart, write "Higher = rupee stronger in real terms." On the INR per USD chart, write "Higher = rupee weaker." Name the source as "Federal Reserve Board, H.10 (noon buying rates in New York), accessed via FRED" and link to the Fed's H.10 page.

5. Current account: when converting GDP from rupees to dollars, use the average INR per USD rate for that same quarter. Then compare your result with RBI's own published current account balance as % of GDP for at least the last two quarters, and tell me if they differ by more than 0.1 percentage points.

6. FX reserves: add a caption note that the total includes gold at market value, so it can rise or fall with gold prices even when the RBI does nothing.

When it's built, run it locally and open it in my browser. Then give me a short summary: each chart's latest value and latest observation date, anything that failed, and anything you had to assume.
```

## Prompt 3 (2026-11-30)

```
Yes, set up git, but first make these small fixes, then do the rest:

FIXES
a. Repo rate card: instead of "Unchanged vs Oct 2025", show the size and date of the last change (for example "Last change: +0.25 pp on 7 Oct 2026"), because the rate was cut in December 2025 and raised in October 2026.
b. CPI card and chart: add a note that the year-earlier inflation figure comes from the old 2012-base CPI series.
c. CPI chart: label the band as "RBI target 4%, tolerance band 2% to 6%" and draw the 4% target line.

GITHUB
Create a public repo called india-rupee-dashboard under my GitHub account (manasanandinim). Use the GitHub CLI if it's installed and logged in; if not, walk me through it. Make sure no keys, .env files, or local cache files get committed. Then push.

AUTOMATIC REFRESH (GitHub Actions)
- Run fetch_data.py once a day at a fixed time (not exactly on the hour; tell me the time in US Central), and also let me run it manually from the Actions tab.
- Every run appends one row per series to data/refresh_log.csv: run time in UTC, overall status (success, partial, or failed), and for each series its status, number of rows, latest observation date, and latest value.
- If a series fails, keep its previous data and record the failure. Never wipe good data.
- Commit the updated data and the log back to the repo after each run.

DASHBOARD
Add a "Refresh log" section at the bottom showing the last 10 runs from refresh_log.csv.

TEST IT
Trigger the workflow manually once now, wait for it to finish, and show me the run link, whether it succeeded, and the new rows in refresh_log.csv.

DEPLOY
Then give me step-by-step instructions to deploy the app on Streamlit Community Cloud from this repo, and confirm that the live app will show new data each time the workflow commits.
```
