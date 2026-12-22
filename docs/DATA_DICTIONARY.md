# Milestone 0 · Persistent Systems · 22 December 2026

## Run locally

From the project folder, with Python 3.13.5 and the packages in requirements.txt, run `python serve.py` and open http://127.0.0.1:8741/. Run live checks refreshes the last audit. Set UPSTOX_ANALYTICS_TOKEN privately in the server environment before startup for read-only requests. No token goes into the notebook or browser. Stop with Ctrl+C. Keep local inputs and .local private pending a rights review.

Run `python -m artha.audit` to refresh from the terminal while the server is idle, `python -m pytest -q` for offline checks and `python -m jupyter nbconvert --execute --to notebook 01_data_exploration.ipynb --output .local/check.ipynb` in the existing Anaconda environment for the notebook. Jupyter and an IPython kernel are additional notebook prerequisites. The notebook runs offline by default and shows the latest provider log when available.

## Observation contract

audit.run() returns observations and a provider audit as pandas frames. Each request is validated independently. A failure rejects that batch and leaves other providers available. The last run replaces .local/audit.json, including failures. No historical cache or revision tracking yet.

| Fields | Interpretation |
|---|---|
| provider, dataset, symbol, period_type, period_end, metric | Composite key. Filter by all dimensions before pivoting. Dates use ISO strings. Annual, quarterly and daily observations remain separate. |
| isin | PERSISTENT.NS uses INE262H01021 per [NSE filing](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_201596_15102026200919_iXBRL_WEB.html). Null for macro and Nifty. |
| original_label, raw_value, unit | Source line and nullable Float64 in source units. Preserve signs and real zeros. Missing source rows are absent. A pivot makes absent combinations visible. |
| value, currency | Nullable Float64. INR million × 1,000,000 and INR crore × 10,000,000. Other mapped units remain shares, INR/share, index points, ratios or percentage points. Unmapped values remain null here. |
| basis, period_start, release_date | Consolidation and known accounting dates. Unknown dates stay blank. Do not treat period ends as publication dates. |
| timestamp, timezone, vintage | Market session timestamp in Asia/Kolkata or macro update vintage when available. World Bank annual labels use December 31 for indexing only. |
| retrieved, method, source, notes | Acquisition date, Manual, Snapshot, HTML or API, source URL and caveats. PDF links include page numbers. |
| rows, fields, periods, first, last, missing, unmapped | Provider audit counts observations, distinct metrics, distinct period ends, date range, null raw cells and rows lacking a scale. Empty requests reveal nothing about actual coverage. |

## Initial field mapping

Revenue from operations excludes other income. Their sum must equal total income. Finance costs and depreciation and amortisation are reported expense magnitudes. Profit before tax includes exceptional items. Subtract total tax expense to obtain net profit. Both identities passed all six years within ₹0.011 million. EBIT and operating PAT are issuer release labels. Never substitute operating PAT for reported PAT or infer missing PBT. Yahoo Total Revenue, Pretax Income, Tax Provision and Net Income are provisional counterparts. Check currency, ownership basis, quarterly versus cumulative flows and signs before financial modelling. Upstox month labels use inferred month ends. Check detailed monetary line units before use.

## Evidence and open issues

- The registry reads 66 Markdown links and adds the issuer for the unlinked IR row. There are 65 distinct URLs including the issuer. Documentation, policies, paid, manual and future sources do not count as successful data requests. Unknown quotas and permissions remain unresolved. Public display and export are blocked by default.
- filings.csv holds 48 manually transcribed figures from the FY22, FY24 and FY26 audited consolidated PDFs, each with a comparative year. release_snapshot.csv holds 20 programmatically extracted observations from the company's Q4 FY26, Q1 FY27 and Q2 FY27 web tables via web search. These are frozen inputs. The refresh button only tries the FY26 annual HTML table alongside the other live providers. A new release requires a reviewed mapping.
- All six overlapping annual revenue, PBT and PAT pairs agreed within ₹55,000, the combined half-unit rounding of 0.1 and 0.01 million. This checks two publications of the same issuer. It does not validate another provider. Quarterly coverage spans March, June and September 2026. September lacks PBT and introduces operating PAT.
- Python outbound connections failed here. Yahoo prices for the stock and ^NSEI failed and six annual/quarterly statement requests returned empty. The issuer HTML and World Bank India nominal GDP and inflation calls failed. No live rows. Yahoo requests five years with auto_adjust=False and separate adjusted close. No guaranteed exchange-raw price basis. Nonzero actions are carried in the history frame.
- No token available. Upstox candles and four statement requests skipped. Only income explicitly requests both frequencies. See [income](https://upstox.com/developer/api-documentation/get-income-statement/), [balance sheet](https://upstox.com/developer/api-documentation/get-balance-sheet/) and [cash flow](https://upstox.com/developer/api-documentation/get-cash-flow/). Actual entitlement, schema and history remain unknown.
- Next run on a connected machine, compare basis and units with the six matched pairs and inspect missing fields, actions, stale dates and restatements. No primary provider selected. Profile, shares history, other tickers, repo and government yield imports remain open. No automated PDF parsing, valuation or public deployment.


## Equity research extension · 22 December 2026

The local root now serves market.html. The original explorer remains at /audit-view. Start with python serve.py. The private .local/market.json contains 19 saved web tables from public search extracts, retrieved December 22. Source URLs are attached to each table. This file is excluded from Git and cannot be regenerated by a live refresh. Keep it private. No permission for redistribution is assumed.

- research.issuer() returns six fiscal years of selected consolidated balance sheet and cash flow fields from statement_detail.csv in INR. Source documents are the same annual pairs as filings.csv, with balance sheet and cash flow page links in the UI. Cash flow categories retain signs. Capex is a positive payment magnitude including intangibles. Current receivables exclude non-current balances. Check for presentation changes before comparing working capital.
- Correction to the first audit — replaced FY21 and FY22 other income, total income, finance costs, depreciation, pretax profit, tax and PAT with values checked against the consolidated results table in the FY22 filing. Income identities alone did not catch the incorrect transcription. Corrected PAT is 4,506.77 and 6,903.86 million INR respectively.
- research.web_frames() returns distinct DataFrames. Yahoo statement values convert INR thousands to INR, excluding the cash flow ratio. Keep TTM separate. Price history uses 17 sessions from Yahoo SG through Dec 10, Stock Analysis through Dec 18, and Yahoo’s dated quote for Dec 21. The final adjusted close remains unknown. Do not calculate long-horizon returns from these mixed feeds. Remaining tables are display strings with nullable entries. B denotes billions, M millions, T trillions and k thousands. Percentages retain their percent signs.
- Statistics, profile, related stocks, forecast tables and target ranges use dated Yahoo web extracts. The reference close is Dec 21, valuation snapshot Dec 18, and cash flow and balance sheet pages are November snapshots. Statistics and summary values can differ. Annual estimates are distinct from quarterly estimates. EPS basis needs confirmation. The 6-month ratings series comes from Stock Analysis, with categories as published. The June 2026 ownership breakdown comes from Persistent. Public subgroups overlap the parent row. No mixed-date shares assumption is suitable for valuation.
- research.compare() checks eight annual fields for FY23–26 in INR crore. It normalizes the expense sign of D&A. Of 32 pairs, 27 match. FY24 differences in assets, operating, investing and financing cash flow, and capex remain visible. See the [FY25 comparative](https://www.persistent.com/wp-content/uploads/2025/04/Consolidated-and-Standalone-Financial-Statements-FY2024-25.pdf#page=15). Operating cash in that publication agrees with Yahoo. Do not infer the reason or splice versions without checking the notes.
- python -m artha.research or Live feeds requests 24 additional yfinance datasets separately. The last run returned 20 connection errors, two TypeErrors for shares and distributions after failed ticker resolution and two empty TTM datasets. A successful response appears separately as vendor data. The original explorer still runs market, statement, issuer and World Bank probes. Neither refresh updates the frozen dated snapshots. Named fund holdings, insider detail, live news, long daily history and full fundamentals remain unverified.
- Tests run with python -m pytest -q. The notebook now displays both statement and provider frames. Next verify the FY24 reclassification notes and run with connectivity before relying on the data for DCF.

### Current trade receivables · 22 December 2026

Corrected FY25 and FY26 current receivables in statement_detail.csv. Billed and unbilled components are from page 12 of https://www.persistent.com/wp-content/uploads/2026/04/Consolidated-Financial-Statements-FY2025-26.pdf. The total is calculated as their sum. The FY26 total also agrees with the current trade receivable amount in https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_151940_21042026191318_iXBRL_WEB.html after converting lakhs to INR. Do not add the components to that total again. FY21–24 preserve published face amounts. Component splits are uncollected and must stay null. Do not assume identical classification across years.

### NSE filing importer · 22 December 2026

`nse.py` imports one NSE integrated Ind AS filing (rendered HTML, no XBRL tags in the page) from a link or a saved file. Run `python -m artha.nse <link or file>`, or use Financials → NSE filing. Page views read stored facts only.

- **Storage.** `.local/filings/` holds the original page named by SHA-256 and `filings.db` (SQLite) with `documents`, `lines` and `facts`. Private and excluded from Git. The same file, or a re-rendered page with the same facts, is stored once per parser version. Revisions become separate documents. Raise `PARSER` in `nse.py` when parsing or mapping changes, then import again.
- **Facts.** `raw_text` is the amount as filed, `raw` the signed number in the filing unit and `value` INR (or INR per share, or ratio). `period_type` comes from the dates. Balance figures are `instant` with no start date. Opening cash is dated the day before the period starts. Blank is null and never zero. NSE prints 0.00 for unused form lines, so a zero may mean not applicable. The debt equity and coverage ratios are examples.
- **Concepts.** `concept` is set for 47 of 153 non-zero lines in FY2026. The rest stay visible as unmapped. Payments such as dividends and lease payments are positive outflows as filed.
- **Checks.** Statement totals, tax, balance sheet equality and cash movement are blocking. A filing that fails or lacks one of these lines is stored as `failed` and never becomes current. Section detail and cross-statement ties are shown but do not block.
- **FY2026 result.** 32 of 32 checks passed. 17 of 18 fields equal the signed PDF figures in filings.csv and statement_detail.csv.
- **Open: capex.** NSE shows purchase of property as (1,339.70) and sale proceeds as (20,858.10) lakh. The PDF capex is 20,858.1 lakh and Yahoo reports sale proceeds of 1,339.7, so the two NSE labels are swapped. `capex_ppe` stays unmapped for this filing. Use the PDF figure.
- **Open: investment property.** 54,718.10 lakh may be right-of-use assets, because the NSE form has no such line. Not yet confirmed against the PDF.
- **Not in this filing.** Billed and unbilled receivables, receivable ageing, debt terms and other notes. These need the PDF.

### NSE importer, parser 2 · 22 December 2026

Stored filings: Persistent FY2026 and FY2025, Coforge FY2026, all consolidated. After changing `PARSER`, run `python -m artha.nse --reparse` to read every stored original again. A validated re-read hides the earlier one. Earlier reads stay in the database.

- **Finding links.** Open https://www.nseindia.com/companies-listing/corporate-integrated-filing?symbol=PERSISTENT in a browser and copy the Details link. The list starts at March 2025 for both companies and marks revisions. NSE also publishes an XBRL .xml beside each page. It is not imported yet. See the XBRL evaluation below.
- **2025 form.** Titles sit inside the tables, amounts are in rupees and dates use other styles. Both layouts are supported.
- **Company lines.** Coforge enters trade payables, right-of-use assets and contract assets as its own lines and leaves the standard payables at zero. The mapped name moves to the company line and the change is listed for review.
- **Persistent FY2025.** 38 of 38 checks passed, 16 of 18 fields equal the PDF series. Receivables on the NSE form (1,847.795 crore) equal the original FY2025 balance sheet. The CSV total comes from the FY2026 report, which added unbilled. Purchase of property is 432.65 crore against PDF capex of 236.691 crore. Use the PDF figure. Closing cash equals the FY2026 opening cash.
- **Coforge FY2026.** 35 of 37 checks passed, none of the failures blocking. The profit split between owners and non-controlling interests adds up to total comprehensive income, so owners' profit is unmapped. The segment table was left empty. Signed figures are now transcribed, see Coforge signed reports below. The signed split is 1,555.7 crore for owners and 189.0 crore for non-controlling interests.

### NSE XBRL evaluation · 22 December 2026

Tested only. Nothing from XBRL is imported yet. Year-end consolidated files FY2019–FY2026 for Persistent and Coforge, plus six Persistent quarterly files.

- **Where.** March 2025 onward: the integrated filing list, XBRL column. June 2018 (Persistent) or March 2018 (Coforge) to December 2024: https://www.nseindia.com/companies-listing/corporate-filings-financial-results?symbol=PERSISTENT
- **Same facts as the page.** Every non-zero page value of the three stored filings is in the XBRL, except two. Those two are page errors: Persistent FY2025 segment finance cost and unallocable expense show the quarter in the year column (18.361 and 619.089 crore). XBRL has the year (67.129 and 2,168.101 crore).
- **Coverage.** Income statement FY2019 on. Cash flow FY2021 on. Full balance sheet FY2023 on. FY2021–22 give total assets only, through NetSegmentAssets. No prior-year comparatives.
- **Quarters.** Revenue, employee cost, PBT, tax and net profit for four quarters equal the year within 0.001 crore, FY2024 and FY2025. Cash flow and balance sheet are half-yearly.
- **Period traps.** Before 2025 the context dates cannot be trusted. FY2023–24 give the year column (FourD) quarter dates. FY2019–22 omit the main contexts. Use DateOfStartOfReportingPeriod and DateOfEndOfReportingPeriod for each contextRef. FY2021 full-year cash flow sits in the quarter context (OneD) for both companies.
- **Against filings.csv and statement_detail.csv.** 82 of the 94 available fields match. Confirmed in the signed PDFs: FY2024 current assets include income tax assets of 38.705 crore, FY2024 financing includes the ESOP trust effect of 34.983 crore, FY2025 receivables equal the original report (the CSV holds the later reclassified comparative), FY2025 capex is 236.691 crore in the original report and 432.65 on NSE, FY2026 capex labels are swapped. FY2023 (five fields) and FY2021 investing differ from CSV values taken from the following year's report, so restatement is likely but not confirmed. FY2022 investing differs by 6.107 crore, unexplained.
- **Company tagging errors remain.** XBRL repeats the capex problem and Coforge's owner split. Right-of-use assets are inside OtherIntangibleAssets in FY2024 and inside PropertyPlantAndEquipment in FY2025 (814.955 crore against 435.088 in the PDF). The mapped `ppe` and `capex_ppe` values for stored filing 3 are therefore not comparable across years.

### NSE XBRL importer · 22 December 2026

XBRL is now the primary NSE source. nse_xbrl.py reads the file, nse.py checks and stores it. The page importer (parser 3) stays as a cross-check. Loaded: FY2019–FY2026 consolidated year-end filings for Persistent and Coforge, 16 files, all validated.

- **Commands.** `python -m artha.nse <xml link> [more links]` or the import box. `python -m artha.nse --reparse` after changing `PARSER` or `XBRL_PARSER`.
- **Mapping.** `LAYOUT` in nse_xbrl.py lists each form line with its tag, so both formats share labels, checks and normalized names. A tag that is absent stays blank. A non-zero tag with no line is reported for review.
- **Periods.** The company's stated reporting period is used. A mismatch with the XBRL context dates is listed for review.
- **FY2021 cash flow** is tagged to the quarter. It is moved to the year only when year-to-date profit before tax plus adjustments equals cash from operations. Otherwise it is left out.
- **Identity.** Files before 2025 have no ISIN. They are matched by NSE symbol to a stored company (NIITTECH is Coforge) and carry its current ISIN. History joins years by symbol, because Coforge's ISIN changed from INE591G01017 to INE591G01025.
- **Year by year.** Figures are as first filed, never restated. `*` marks a difference from the signed PDF and `†` marks a caution. EPS is not adjusted for the share splits (Persistent 10 to 5 rupees, Coforge 10 to 2).
- **Known limits.** Persistent FY2019 states two face values, so it is blank. Coforge FY2025 labels its first column October to March although it appears to hold one quarter, so it is flagged and unchanged. Leased assets have no form line in most years. Bank and insurer forms are rejected. Quarterly files are loaded, see the next section.

### NSE quarterly filings · 22 December 2026

50 more consolidated XBRL files are loaded, June 2018 to September 2026. With the year-ends, that is 34 quarters for each company, Q1 FY19 to Q2 FY27. All pass the blocking checks.

- **Agreement.** Persistent's quarters equal the full year for every listed line except FY2019 other income. All 21 comparable Yahoo quarterly figures and all 8 press release figures match. Coforge's quarters are checked against its signed reports, see below.
- **Half-yearly data.** Balance sheet and cash flow exist for September and March only. September cash flow starts in FY2021 (Persistent) and FY2022 (Coforge). September balance sheets start in FY2023.
- **Calculated (marked ‡).** A first quarter with no filing is the half-year less the second quarter of the same file: Persistent Q1 FY23, Coforge Q1 FY19 and Q1 FY20. October to March cash flow is the full year less the first half. Nothing else is derived, and EPS never is.
- **Restated years.** Coforge's quarters exceed FY2025 revenue by 140.5 crore and fall short of FY2026 by 89.9 crore. Both are explained under Coforge signed reports. Never derive a quarter as year less nine months.
- **Revised filings.** Coforge filed September 2026 twice, once without a quarter column. The later date in the NSE file name wins, whatever the import order. The earlier one stays stored as replaced.
- **Wrong identifiers.** Coforge's December 2025 file gives the symbol NUCLEUS with Coforge's ISIN. The ISIN decides and the file is flagged. Persistent's September 2022, June 2025 and September 2025 files give INE262H01016, not the current INE262H01021. Series are joined by symbol.
- **Coforge Q4 FY25** is dated October to March. It is shown as the quarter because its net profit plus the nine months equals the year.
- **Left blank or flagged.** Coforge September 2024 receivables and cash (amounts sit one line too low, see below). Persistent filed zero lease payments for September 2022 and 2026, so October 2022 to March 2023 is blank. FY2025 capex halves inherit the full-year mismatch with the PDF.
- **Check changed.** The itemised expense breakdown no longer blocks a filing. Persistent September 2018 is short by 2.723 crore in the quarter, while its totals tie to profit.

### Coforge signed reports · 22 December 2026

`coforge_signed.csv` holds consolidated figures from Coforge's own results PDFs and the FY2019 annual report, INR million, one row per period: March 2019 to March 2026 and September 2021 to September 2025. Each row comes from that period's own report and lists its link and pages. Expenses are positive, an exceptional loss is negative and blank means not transcribed or not reported. Persistent stays in filings.csv and statement_detail.csv.

- **Result.** 248 of 255 figures that NSE also carries, or that were left blank on purpose, match. 88 of 88 quarterly profit and loss figures printed in the September reports match (Q1 and Q2 of FY22 to FY26, and Q2 FY21).
- **September 2024 balance sheet.** The NSE file puts current asset amounts one line too low. Its receivables line holds investments (232.3 crore), its cash line holds receivables (2,397.2) and its other bank line holds cash (1,493.5). An earlier note here called the labels swapped. That was wrong, and receivables of 232.3 crore were shown as valid until this session. Receivables, cash and bank are now left unmapped, with the signed figures beside them.
- **Other differences.** NSE adds leased assets to property in FY2023 (236.5 crore) and September 2023 (278.0), contract assets to receivables in September 2023 (165.1) and income tax assets to FY2023 current assets (23.3). FY2026 dividends are 0.3 crore below the signed total of 543.1.
- **FY2025 gap.** AdvantageGo moved to discontinued operations. Restated comparatives lower Q1 to Q3 revenue by 43.7, 36.7 and 60.1 crore, the whole 140.5 crore.
- **FY2026 gap.** Note 9 moves realised hedge results out of revenue. It adds 163.9 crore to the year, 74.0 of it in Q4, leaving 89.9 for Q1 to Q3. Profit is unchanged. The 19.9 crore gap in other income is not itemised in the report.
- **Growth rates.** For FY2027 against FY2026 use restated FY2026 quarters. Coforge's reported 53.6% growth for Q2 FY27 implies a restated base near 4,017 crore, against 3,985.7 as first filed. The restated Q2 figure has not been found in a signed report yet.
- **FY2021 restated.** The FY2022 report moves 142.7 crore of stake purchases from investing to financing and reclassifies the March 2021 balance sheet (total 3,503.3 crore against 3,513.4). The file keeps the original report.
- **Not checked.** The September 2026 balance sheet and cash flow rest on NSE alone. An earlier note said the signed report was not found. It is [on Coforge's site](https://investors.coforge.com/hubfs/Q2FY26-27-Results.pdf), 15 pages, mostly scanned, dated 23 October 2026, and has not been transcribed yet. The December quarters and the owners' split are not in the file.

## Any NSE company · 22 December 2026

`/company` takes any ticker on NSE's equity list. Every search collects live. `.local/companies/SYMBOL.json` keeps the last result only as a fallback: if a source fails, that part is shown from the saved copy with its date. NSE filings do not change once filed, so they stay in `.local/filings/` and only new ones are downloaded. From a terminal: `python -m artha.company ITC`.

| Part | Source | What is kept |
|---|---|---|
| Identity | NSE equity list, cached for a week | Symbol, name, ISIN, NSE industry |
| Statements as filed | NSE XBRL | Every line not zero in all periods: income statement, balance sheet, cash flow, segments. Income from about FY2019, balance sheet from FY2023, cash flow from FY2021 |
| Standardised statements | Yahoo Finance | Every line, 4–5 years and recent quarters, in Yahoo's own grouping and currency |
| Prices | Yahoo Finance | Daily close, adjusted close and volume, dividends, splits |
| Peers | Yahoo screener | Up to six companies in the same industry, nearest in market value, with ratios |
| Ownership | NSE | Promoter, public and employee trust share by quarter |
| Documents | NSE | Links to results filings and annual reports |

- **Basis.** Consolidated where the company files it, otherwise standalone. Standalone is also read when it reaches at least four quarters further back.
- **Failures.** Each part has its own status. A part that fails shows the saved copy with its date, if there is one. An NSE file that fails its arithmetic checks is left out of the tables and listed under Data checks with the reason.
- **Yahoo against NSE.** Seven annual figures are compared, with a 0.5% tolerance, only when Yahoo reports in rupees. Differences are shown and never corrected. Yahoo's revenue is often lower. For ITC FY2026 it is 78,213 crore against 89,913 filed.
- **Currency.** Yahoo gives Infosys in US dollars. It stays in dollars.
- **Banks, finance companies and insurers.** They file different NSE forms, which are not read yet. Their Yahoo statements, prices, peers and ownership work.
- **Related party tables.** Results files can repeat amounts in these. They are now ignored, because they had caused valid statements to be rejected (DMart, Nestle).

## Annual report notes · 22 December 2026

After the statements, `company.py` downloads the newest annual report from NSE to a temporary folder, checks that it is complete, reads it with `notes.py` and deletes it. The result is kept in `.local/companies/SYMBOL.notes.json` and reused while NSE lists the same report.

- **Notes looked for.** Fixed assets, capital work in progress, goodwill and intangibles, leases, inventories, receivables and ageing, long-term and short-term borrowings, payables and ageing, provisions, finance costs, other income, other expenses, income tax, deferred tax, when liabilities fall due, contingent liabilities and commitments, earnings per share.
- **Confirmed.** A note is confirmed when the total NSE holds for that line appears in it, under a heading that names it. The page shows the total, the PDF page and whether the prior year matches too. Other notes are found by heading only and marked not confirmed.
- **Copied, not calculated.** Figures are text from the PDF in the report's own unit. Blank means nothing is printed there. Column headings in dense tables can be misplaced, so check the linked page before relying on a figure.
- **Consolidated and standalone.** Reading stops where the pages change from one to the other.
- **Coverage.** Nine FY2026 reports were read: ITC, Infosys, Persistent, UltraTech, Dixon, M&M, 20 Microns, Asian Paints and Dabur. 111 of 147 notes were confirmed. The reader was built on the first four.
- **Limits.** Newest report only. Scanned PDFs cannot be read. Banks, finance companies and insurers are left out, because their NSE balance sheets are not read yet. Interest rates and repayment terms written as sentences are not extracted. Of written commitments, only the capital contracts sentence is.

## Industry averages · 23 December 2026

`industry.py` keeps one copy of tables from [Aswath Damodaran's data page](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datacurrent.html) in `.local/damodaran.json`. They are the same for every company, so they are downloaded once (about 25 MB, about a minute) and checked weekly for a new edition. He updates the industry tables about once a year, in January, and country risk more often.

- **Regions.** India, emerging markets and global. A small Indian group can be distorted by one company, so the page warns below 20 companies.
- **Match.** NSE ticker in his company list, then company name, then the industry shared by at least three peers and more than half of those he lists. Otherwise the reader chooses. On 23 December 2026, 2,455 of 2,657 NSE companies matched by ticker or name. Most of the rest listed after his January 2026 list.
- **Columns** are found by heading. A missing heading gives a missing figure. An industry with no company in a region is zero-filled in his files and is stored as missing.
- **Units.** Cost of equity, debt and capital are in US dollars. The rupee cost of capital is his own conversion with his inflation assumptions. The assumptions are stored with the table.
- **Country risk** comes from the newest `ctryprem` file he links, currently July 2026. It is newer than the January industry table, so it does not reproduce that table's cost of capital.
- **Company column.** Yahoo figures, only where the definition is close. Price to book and enterprise value ratios are left out when Yahoo's statements are not in rupees.

## News · 23 December 2026

`news.py` is read live on each collection.

- **Announcements.** NSE's list for the past 12 months. The type comes from NSE's subject, or from the text when the subject is only "Updates". Newspaper copies, trading windows, ESOP allotments and notices of future investor meetings are Routine and hidden at first.
- **Headlines.** RSS feeds of Economic Times, Business Standard, Mint, BusinessLine and CNBC TV18. Only headline, link, publisher and time are kept. Feeds hold mostly the past week, so a smaller company often has none.
- **Not used.** Google News and Yahoo's headline feed (their robots files disallow it), GDELT (rate limited or empty when tried), BSE (refuses automated requests).
- **Names.** A shorter company name is used only while no other listed company starts the same way, and a single word only when it is not an ordinary word in that day's headlines.
- **Tone** is Positive, Negative, Mixed or Unclear from word rules on the headline alone, with the deciding words shown. Questions, denials, failures and "may" are Unclear. It has no measured accuracy and must not feed a valuation.

## Valuation inputs · 23 December 2026

`capital.py` gathers the inputs and `capital.js` does the arithmetic, so the reader can change any figure on the page. The reader's own figures are kept in that browser only, one set per company. The parts shared by every company are kept in `.local/capital.json`. Nifty history and the RBI rate are checked again after 6 hours, rating spreads after a week. If a source fails, the last good copy stays with its own date and Data checks names the source.

- **Never write to `.local/market.json`.** It holds 19 saved Persistent tables that cannot be rebuilt. An early version of this module added its data there by mistake. The tables were restored and matched an independent copy exactly.
- **Beta.** Slope of the share's returns on the index's. Share prices are NSE closes from Yahoo, adjusted for splits. Index history is NSE's own, asked for in 90-day pieces because NSE stops at 70 days without saying so. Default: 5 years, monthly, Nifty 50, leaving out the unfinished month. Also shown: 2 years weekly, 1 year daily, and Nifty 500. The likely range is two standard errors each way. Dividends are left out of both sides.
- **Which beta is used first.** The average of three readings, each counted once: the company's own with at least 36 months of returns, the middle of at least three peers with 36 months, and Damodaran's industry (India with 20 or more companies, else global). A reading that is too thin is left out, and with only one left that one is used. Any single reading can be picked instead. A lender has no industry reading. Peer and industry betas are unlevered and relevered with the company's debt. A lender's peer betas are used as measured.
- **Risk-free rate.** RBI's yield on the government bond nearest ten years, less Damodaran's default spread for India, because his India risk premium already includes that risk.
- **Borrowing margin.** Operating profit before other income and exceptional items ÷ finance costs, read against Damodaran's table for large companies (market value above US$5 billion at RBI's dollar rate) or smaller ones. It is added to the full bond yield. It uses one year, so a bad year gives a harsh rating.
- **Tax.** 25.17%, the standard rate of 22% with surcharge and cess. This is an assumption, shown beside the rate the company actually paid.
- **Debt share.** Filed borrowings plus lease debt, at book value, against market value. Lease debt comes from the NSE filing, or from Yahoo when the filing has no line and Yahoo reports in rupees. If neither has it, the page says it is left out.
- **Lenders** get a cost of equity only.
- **Forecasts.** Yahoo's averages for this financial year and the next, with the number of analysts. None is shown as none. A lender's first-year revenue growth is hidden because Yahoo's prior year is on a different basis.

## DCF · 23 December 2026

`dcf.py` reads the history and balance sheet from NSE filings. `dcf.js` holds the arithmetic. `dcfView` in `company.js` draws the tab.

- **Free cash flow** = operating profit × (1 − tax) + depreciation − capital spending − lease payments − growth in working capital. Operating profit leaves out other income and exceptional items. Lease payments stand in for new leases, because lease debt is deducted and depreciation of leased assets is added back.
- **Capital spending** is fixed assets and intangibles less fixed asset sales. "Other long-term assets" are left out, because the filing does not say what they are. Acquisitions are left out and flagged.
- **Working capital** = receivables + inventories + other current assets − payables − other current liabilities − current provisions. Payables are taken from the current section, since NSE repeats the row name. Other financial items were tested and made the match with filed cash flow worse (median gap 1.1% of sales against 0.7%, 46 company years).
- **Growth.** Years 1 and 2 from analysts when Yahoo's last year is within 25% of the filed sales, otherwise the average of the company's past growth over up to 5 years (at most 20%) and 10%, about how fast India's economy grows with inflation, and never below long-run growth. With forecasts, year 3 is midway between year 2 and past growth, at most 20%. Without them it equals year 2. Then growth slows evenly to the long-run rate in year 10. The reader can choose 15 or 20 years instead, which replaces year 10 everywhere in this section. The choice is kept in the browser with the other assumptions, and a table on the DCF tab shows all three.
- **Margin** moves to its 5-year average by year 5. **Capital spending** moves by year 10 to what long-run growth needs. **Long-run growth** is 5%, or the risk-free rate if lower.
- **After year 10:** profit × (1 − growth ÷ return on new investment) ÷ (cost of capital − growth). That return starts between the cost of capital and 5 points above it.
- **Timing.** Cash arrives mid-year. The value is at the newest balance sheet, then moved to the price date at the cost of equity, less dividends paid since.
- **To equity:** plus cash, bank balances, investments and associates, less debt, leases and minority interest, all at book value. Shares are the newest filed count, raised by the filed gap between basic and diluted EPS.
- **Newest balance sheet.** Cash, investments, debt and minority interest come from a half-year balance sheet when one was filed 60 to 300 days after the annual one. Year 1 then counts only the cash flow after it, and only dividends and share sales after it are adjusted for. It is passed over, with a note on the page, when equity, cash or borrowings has no line although March had one. A missing lease line uses March's lease debt.
- **Not adjusted:** seasonal working capital, which is flagged above 2% of sales, and dividends declared but not yet paid on the balance sheet date. The cost of capital still uses March's debt share, and history and margins still come from full years.
- **Deals after the accounts.** A deal completed by the newest balance sheet is already in it. One completed later, or signed and not completed, is not. Analysts' sales can include a business bought after the balance sheet, while its cost is missing. A forecast over 20% that is also more than 15 points above past growth is dropped when NSE shows a deal after the accounts. The rule for companies without forecasts is used instead, and the page says so (Sun Pharma and Organon).
- **Shares sold after the accounts.** Placements with large institutions in NSE's announcements add shares, and cash at that day's closing price, which is an estimate. Residual income and Sum of the parts do the same. Rights, preferential, option and conversion issues are not added.
- **Refused:** lenders, groups with more than 10% of assets in loans (Mahindra & Mahindra), and annual accounts that do not match the quarters (Siemens, whose latest year is 18 months although the filing labels it 12). The match allows 10% with four quarters and 20% with three.
- **Range** on the page is the middle nine cells of each sensitivity table. It is not a probability.
- **Checked.** ITC was recalculated separately with 400 years of cash flows and no terminal formula. Both gave ₹269.75 on 23 December 2026.
- **Known limits.** The defaults are a plain average case and give values well below the price for highly rated companies. They were not adjusted to match prices. No size premium, no separate value for listed subsidiaries, one cost of capital for all years.

## Comparables · 23 December 2026

`comparables.js` holds the arithmetic and `compsView` in `company.js` draws the tab. Company and peers both use Yahoo's last 12 months, so definitions are the same on both sides.

- **Never use Yahoo's `enterpriseToEbitda` or `enterpriseValue`.** For companies that report in dollars it divides rupees by dollars: Infosys showed 924 times and HCLTech 1,394. Dixon's enterprise value was about ₹12,000 crore out of date. Enterprise value here is market value + debt − cash, with dollar accounts changed at RBI's rate. The Overview, Peers, Industry and DCF tabs now use this too. Minority interest is left out, because Yahoo does not give it for peers.
- **Methods.** Ticked at first: EV / EBITDA, P/E on the last 12 months, and P/E on this year's forecast, each with at least three peers. Not ticked: next year's P/E, EV / sales and P/B. Lenders use P/E and P/B only. A group with a lending arm starts without EV / EBITDA.
- **Value** is the middle peer's multiple × the company's figure, less net debt for EV multiples. The headline is the average of the ticked methods. The range is the lower to the upper quarter of peers.
- **Peers.** Yahoo's industry, closest in market value. With fewer than four within 20 times the size, the list is topped up from NSE's broader industry (ITC, Dixon). Peers beyond 100 times larger or smaller start unticked. The reader's ticks are kept in the browser.
- **Forecast P/E** uses only peers whose year ends within 45 days of the company's.
- **Warnings** cover peers from other industries, few peers, very different sizes, methods that disagree, one-off items, a gap of over 10% between Yahoo's EBITDA and the filings, and a large gap to the price or the DCF.
- **ITC is the caution.** Consumer goods peers price it far above the market, because most of its profit is from cigarettes. Its businesses need a sum of the parts.
- **Last close.** Yahoo's daily history can be a day behind its quote. When the market is closed and the newest day is missing, the quote is added as that day's close. Talbros rose 15% on 22 December 2026 and matched NSE's close after this.

## Sum of the parts · 23 December 2026

`parts.py` reads the segment note, `parts.js` holds the arithmetic and `partsView` in `company.js` draws the Parts tab.

- **Segment profit** is before interest and tax, for the last four quarters in a row. Each quarter must add up to its filed total within 2%, or nothing is shown.
- **Refused, with the reason on the page:** no segment figures (UltraTech), figures that stopped (Dixon 2019, Asian Paints 2022), a missing quarter (Larsen & Toubro, Siemens), regions (KPIT), customer groups (Infosys, Persistent), one business, and lenders.
- **Names** lose their numbering and symbols. Spellings that differ slightly are joined unless both appear in one quarter. A business renamed outright stays as two rows, but the total is complete.
- **Multiples** are Damodaran's EV / EBIT for the industry that fits the segment's name (`RULES`). India's is used unless it covers under 10 companies or is outside 3 to 60 times, then emerging markets, then the world. India's tobacco average covers 7 companies and is mostly ITC itself, so emerging markets is used there. The tables are dated January.
- **Loss-makers** are priced on capital invested, at cost. With no capital figure there is no total.
- **Lending segments** have finance in the name and liabilities over 60% of assets. They are priced on net assets at P/B. Their loans are not taken off again: the group's cash and debt come from the unallocated lines of the note.
- **Costs outside the segments** = segment profit − (profit before exceptional items and tax + interest − other income), at the average multiple. It includes depreciation when segments file profit before it (Grasim). It is too high when some other income sits inside segments.
- **Outside shareholders** take their part of the group's book equity as a slice of the value, never less than book. With a lender it is book value × the lender's multiple. At book value alone, Reliance came out at ₹1,993 instead of ₹1,075.
- **Discontinued operations** are left out of segment profit, sales and shared costs, because the group's own profit leaves them out too (Hindustan Unilever).
- **Associates** are at book value. Listed stakes can be worth far more, so there is a box for an adjustment.
- **Holding company discount** is zero unless the reader adds one.

## Residual income · 23 December 2026

`residual.py` reads book value and profit, `residual.js` holds the arithmetic and `residualView` in `company.js` draws the Residual tab.

- **Value** = book value per share + ten years of (return on equity − cost of equity) × opening book value + what lasts after that, all at the cost of equity. It is moved to the price date and dividends paid since are taken off. A test checks that it equals the present value of the dividends on the same assumptions.
- **Owners only.** Outside shareholders are left out of both profit and book value.
- **Sources.** NSE filings for companies. Yahoo's yearly statements for banks, finance companies and insurers, because their NSE forms are not read yet. Those figures are not checked against a filing, and the page says so.
- **HDFC Bank:** Yahoo's statements follow US accounting, with about ₹3 lakh crore of merger goodwill. When they are over 20% away from Yahoo's latest book value per share, the latest figure is used, taken back to the year-end with forecast profit and dividends. Past returns are then left out.
- **Profit after a demerger** is rebuilt from earnings per share of continuing operations (ITC, TMPV). An owners' profit filed as zero beside a real profit is not used (Havells, 2023).
- **Forecasts for the parent alone:** when analysts' base year matches the standalone accounts and not the group, only their growth is used (Mahindra).
- **Share counts:** Yahoo usually restates them for a later bonus issue. Last year's earnings per share decide whether to adjust (LIC). Its market value for LIC still uses the old count.
- **Return on equity from year 5** is the middle of the company's own (all profit over all opening book value), the forecast for year 2 and Damodaran's industry average. Years when share issues or a merger moved book value by over 20% are left out.
- **Extra profit after year 10** keeps 60% each year, close to the 62% that Dechow, Hutton and Sloan (1999) measured on US companies. This was not tuned to prices.
- **Range:** return on equity 2 points lower and higher, with extra profit that stops after year 10 or never fades.
- **It reads low for strong companies.** Every company tested except TMPV and LIC came out below its price. The price tests on the page show the return or the cost of equity that the price needs.

## Valuation summary · 23 December 2026

`summary.js` holds the rules. `methods` and `summaryView` in `company.js` gather the facts and draw the Summary tab.

- **One calculation for each method.** `dcfModel`, `residualModel`, `compsModel` and `partsModel` feed both the method's own tab and the summary, so the two always match, including the reader's changes.
- **Fit is never judged on the share price.** One serious fault, or three small ones, makes a method a weak fit. One or two small faults make it usable. None means it suits the company.
- **Serious:** a DCF at or below zero, an operating loss, or under three comparable years. Fewer than three peers, or half of them in another industry. Costs outside the segments over 40% of segment profit.
- **Small:** see `FINDINGS` in `summary.js`.
- **Residual income counts only for banks and other lenders.** For anyone else it is shown for comparison and has no weight, even when every other method is weak. The reader can still add it. The rules on its return below then only explain it.
- **Residual income is judged on the return, not on book value's share of the result.** That share is high whenever the answer is low, so it would reward low answers.
- **Value** is the average of the methods that count: 1 for a method that suits, ½ for usable, 0 for weak. If all are weak they count equally, and the page says so. A method at or below zero never counts. The reader can change what counts.
- **Range** runs from the lowest to the highest counted method. With one method it is that method's own range.
- **Do they agree?** "Close" is within 1.3 times, "Partly" within 1.8, "No" beyond that.
- The weights and limits are judgements, not measurements. They were set on general grounds and not fitted to prices.

## Excel workbook · 23 December 2026

The Download Excel button at the top of a company page builds the whole valuation as an Excel file, with any changes the reader made on the page.

- **Order:** Cover, Summary, Profile, Assumptions, WACC, DCF, Residual_Income, Comparables, Sum_of_Parts, Ratios and Checks. Then the raw data: NSE filings, Yahoo statements, prices and rates, peers, industry averages, ownership and announcements. A method that does not suit a company has no sheet, and the cover says why.
- **Colours:** blue is a figure from a source, black is a formula, red is an assumption to change. Peach marks the figure in use and gold a result.
- **Links:** every figure taken from a filing is a formula pointing at its line in the raw data. When a source figure cannot be pointed at, it is shown in blue.
- **Red boxes:** an empty one uses the model's figure. A filled one replaces it. Growth limits, weights and other rules are red too, on the Assumptions sheet.
- **Scenarios:** Better adds 2 points to growth in years 1 to 3, multiplies the margin by 1.1 and takes 0.5 points off the cost of capital. Worse does the opposite. These steps are simple tests chosen by hand, not forecasts.
- **What-if tables:** real Excel data tables. If Excel is set to "Automatic except data tables", press F9.
- **Checks sheet:** compares each result with the page's when the file was made. It says "Changed" after an assumption is altered.
- **Fixed at download:** how well each method suits the company, the peers offered, the industry given to each business, and the reasons in words. Weights, multiples and which peers count can be changed in the file.
- **Code:** `workbook.py` (sheets, styles, raw data), `workbook_pages.py` (analysis sheets), `workbook_calc.py` (works out each formula, so results show before Excel recalculates), `workbook_trace.py` (figures that remember their cell).
