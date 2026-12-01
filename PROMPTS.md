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

### Short replies during the GitHub setup (2026-11-30)

While installing and logging in to the GitHub CLI, I also sent these short replies, word for word:

```
y
```

```
done!
```

```
done
```

(The terminal commands `brew install gh` and `gh auth login ...` were typed into the terminal, not sent as prompts.)

## Prompt 4 (2026-11-30)

```
The dashboard is now live at https://india-rupee-dashboard.streamlit.app/ . Add that link to the README and the GitHub repo description.

Next, document the data checks. Create VERIFICATION.md and link it from the README.

For each of the 8 series, take the latest observation on the dashboard and check it against the original publisher's own human-readable release or table, not the same API file the dashboard downloads, so the check is independent:
- INR per USD: Federal Reserve H.10 release page
- REER: BIS data portal page for India's broad REER
- Repo rate: RBI's October 2026 monetary policy press release
- CPI inflation: MOSPI's CPI press release for the latest month
- India and US 10-year yields: OECD Data Explorer for India and Federal Reserve H.15 for the US, then redo the subtraction
- FX reserves: IMF data portal or RBI Weekly Statistical Supplement for the same month
- Real GDP growth: MOSPI's quarterly GDP press release of 30 November 2026
- Current account: RBI's balance of payments press release for April to June 2026

For every calculated series (rate gap, current account % of GDP, and any growth or inflation rate you calculate yourself), show the inputs and redo the calculation by hand in the table.

Table columns: series, observation date, dashboard value, source value, source link, match (yes/no), notes (for example rounding differences). If anything does not match beyond rounding, stop and tell me before changing anything.

Then give me a checklist of exactly which pages I should open and screenshot myself as evidence: the link, and which number to look for on each page.

Also add a "Refresh evidence" section to VERIFICATION.md listing every refresh run so far (time in UTC and US Central, manual or scheduled, result, link to the GitHub Actions run). Include the partial run where the FRED download timed out, explain that the previous data was kept, and describe the fix that followed. Point out that INR per USD moved from 92.91 (23 Nov) to 92.99 (27 Nov) between runs. Tell me which screenshots to take of the Actions tab and of the dashboard's refresh log section.

Commit and push when done.
```

## Prompt 5 (2026-11-30)

```
Don't switch yet. First find out why the two reserve figures differ:

1. Tell me exactly which RBI figure you compared against: the publication name and the exact date it refers to.
2. The dashboard's number is an end-of-month figure from the IMF reserves template. Compare it like for like with RBI's own monthly "International Reserves and Foreign Currency Liquidity" template for end-September 2026, published on the RBI website, which uses the same definition and the same date.
3. Break both numbers into their parts (foreign currency assets, gold, SDRs, reserve position in the IMF) and show where the gap comes from.

If the like-for-like check matches, keep the current series, use the RBI monthly template as the verification source, and add a note under the chart that RBI's weekly figures can differ from month-end values because of the date and changes in gold prices. If it still doesn't match, explain why, recommend which figure to use, and wait for me.

For the Fed Data Download Program retiring on 1 July 2027: add it to the README as a known limitation. No change needed now.

Then continue with VERIFICATION.md, the refresh evidence, the screenshot checklist, and commit and push as planned.
```

## Prompt 6 (2026-11-30)

```
Yes, switch FX reserves to TRGNV, the IMF series that values gold the way RBI does.

- Update the chart's source label and the note under the chart: explain in plain words that RBI values its gold below the market price (about 90% of it), so this series matches RBI's published reserves, and that the IMF's full market-value series is about US$ 12 bn higher at end-September 2026.
- Look briefly for RBI's own documentation of how it values gold for reserves reporting. If you find it, cite it. If not, keep the "about 90%" wording and mark the reason as unconfirmed.
- Re-run fetch_data.py, confirm the dashboard now shows about US$ 737.8 bn for September 2026, and finish the reserves row in VERIFICATION.md (keep the breakdown table there, since it documents why we switched).
- Commit and push, trigger the GitHub Actions workflow once more, and confirm the live app at https://india-rupee-dashboard.streamlit.app/ shows the new reserves figure and an updated "Last successful refresh" time.
```

## Prompt 7 (2026-11-30)

```
Now create my submission document as a Word file in this folder, named Country_Dashboard_Submission_Manasa_Nandini_Manimozhi.docx. Put my full name, Manasa Nandini Manimozhi, on the title page and in the footer. Course: International Finance, Kellogg School of Management, Fall 2026.

First, check whether the scheduled GitHub Actions run at 13:17 UTC on 1 December 2026 has happened. If it has, add it to VERIFICATION.md and the refresh evidence, then commit and push.

Sections:
1. Dashboard: my question, the live link (https://india-rupee-dashboard.streamlit.app/), the GitHub link, a full screenshot of the dashboard, and a short draft paragraph (5 to 6 sentences, plain language, balanced) on what the indicators currently suggest about the rupee. Mention that some series lag by weeks or months. I will edit this paragraph myself.
2. Data: one table for all 8 indicators with units, frequency, original publisher and link, latest observation date, and any transformation. State the exchange rate quotation conventions (INR per USD: higher = weaker rupee; REER: higher = stronger rupee) and the sample period. Add short notes on the CPI and GDP base-year changes and on the FX reserves gold valuation.
3. Automation: how the daily refresh works in plain words, including the schedule, the refresh log, keeping old data when a download fails, and the difference between "last successful refresh" and "latest observation date".
4. Verification: the check table and hand calculations from VERIFICATION.md, with each source screenshot from the screenshots folder placed next to its row and labelled with its number.
5. Refresh evidence: the runs table, the partial run and the fix, the INR move from 92.91 to 92.99, and the Actions and dashboard screenshots.
6. Prompts: every prompt from PROMPTS.md word for word and in order, including this one. Say that I used Claude Code to build the dashboard.
7. Known limitations: from the README.

Keep the writing plain and short, about 6 to 8 pages before the prompts appendix. If any screenshot on the checklist is missing from the screenshots folder, tell me which ones instead of leaving a gap. When done, open the document so I can check it.
```
