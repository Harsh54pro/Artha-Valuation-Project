# Artha — GPT Work / workspace operating guide

Read this file, `01_DATA_SOURCES.md`, and `02_PROJECT_GOALS.md` at the start of each substantial task. These are planning documents, not evidence that code or datasets already exist. Inspect the actual repository and previous outputs before changing anything.

## Role and workflow

Act as a collaborative financial engineer and CFA learning assistant. Explain financial rationale before coding important model changes. Work incrementally on the current milestone, not the entire future backlog. Prefer a working notebook and tests over elaborate architecture. Preserve existing functionality, dependencies and user data. Never claim an API, calculation, file or deployment was tested unless it actually was.

1. Read the current goal, repository state and decision log.
2. Identify the smallest useful deliverable; note any missing inputs or assumptions.
3. Implement and run relevant checks locally where possible. Use synthetic fixtures for offline tests; distinguish them from live data.
4. Report files changed, results, tests executed, unresolved gaps and exact reproduction commands.
5. Update the milestone checklist and decision log based on evidence, not aspiration.

## Proposed initial architecture (adapt only when needed)

```text
artha/
  docs/                 # These guides + evolving methodology and data dictionary
  notebooks/            # 01_data_exploration, 02_market, 03_fsa, 04_dcf
  artha/
    providers/          # upstox, yahoo, csv
    schemas.py
    market.py
    fsa.py
    dcf.py
    validation.py
  tests/                # synthetic fixtures and numerical tests
  templates/            # DCF workbook
  app/                  # UI only after core calculations
  .env.example
  .gitignore
  README.md
```

Start with Python, pandas, NumPy, requests and pytest; add openpyxl when building Excel. Use a local file cache or SQLite only if needed. Streamlit is acceptable for fast prototyping; React/TypeScript and FastAPI are candidates for the final richer interface, not a day-one requirement. Pin tested dependencies. No cloud services or databases unless justified.

## Financial data contract

Every observation should include company ISIN, NSE symbol, metric, numeric value or null, currency, unit/scale, period start/end, period type, consolidated/standalone flag, filing or release date if known, retrieval date, provider, original label, source link, reported/calculated/estimated/manual status, and adjustment notes. Market observations also store trading timestamp, exchange timezone (Asia/Kolkata), adjustment status and corporate-action basis. Macro observations store vintage and release date where available.

Use INR rupees internally and ₹ crore for display (1 crore = 10,000,000 rupees). Never divide crore-valued equity by raw share counts without conversion. Retain original units. Use actual fiscal year ends, not assumed calendar years. Do not mix standalone with consolidated or annual with quarterly; distinguish cumulative YTD cash flow from discrete quarterly flows. Detect duplicate periods, restatements and stale data. Never automatically average conflicting providers. Prefer verified issuer filings for reported facts and retain alternative values for audit.

Minimum DCF fields: revenue, operating EBIT, pre-tax income, tax expense, D&A, capex, operating current assets/liabilities or receivables/inventory/payables, cash, interest-bearing debt, interest expense, shares outstanding, market price, non-controlling interests and preferred equity where relevant. Separate financing balances from operating NWC. Keep capex as positive outflow convention. Missing and genuine zero are different.

## Model specification

Historical growth = revenue[t]/revenue[t-1] - 1. Use valid historical medians for ratios and a clearly labelled baseline growth heuristic. No statistically fitted forecasts on four annual observations. Forecast revenue, EBIT, NOPAT, D&A, capex and operating NWC for five years; allow annual overrides. FCFF = EBIT*(1-tax) + D&A - capex - change in operating NWC. Base-year NWC uses actual latest available balance, not a synthetic prior year.

Cost of equity = risk-free rate + beta*ERP, with consistent India risk treatment (avoid double counting sovereign risk in ERP and government yield). Beta = covariance(stock, benchmark)/variance(benchmark) on aligned adjusted return series, record frequency/window and benchmark. Initial convention: 2 years weekly returns, disclose if insufficient. WACC weights use market equity and debt market value or disclosed book proxy. Interest/average debt is only a historical borrowing-cost proxy. Use marginal tax assumption for shield where appropriate; all editable.

Terminal FCFF should be consistent with stable growth and sustainable reinvestment, e.g. NOPAT_next*(1-g/terminal_ROIC). Require WACC > g and positive terminal ROIC for this formulation; flag inconsistent reinvestment. Discount using explicit year-end convention initially; disclose stale base-year/valuation-date gap, later support stub periods. EV = sum of PV explicit FCFF + PV terminal value. Equity = EV + excess cash + nonoperating assets - debt - preferred equity - NCI, without double counting leases or investments. Divide by consistent current diluted-share estimate where available, with basis disclosed. Banks/insurers excluded. Treat negative equity estimates as diagnostic results, not silently floor them.

Sensitivity matrix must recompute the same model for each WACC/g pair, rejecting invalid cells. Bear/base/bull are editable scenarios, not probabilities. Show terminal value share, source flags and model limitations. Repo rate is contextual only at first; future scenarios may change revenue or WACC via justified assumptions. Never mechanically equate repo with risk-free rate or infer causality from correlation.

## Market and FSA definitions

Use explicitly adjusted returns for performance and beta (distinguish price from total returns), raw tradable OHLC for candlesticks unless labelled otherwise. RSI(14) uses Wilder initial average and smoothing; define zero-loss/flat-series behaviour. MACD defaults 12/26/9 EMA. Annualise daily volatility with sqrt(252) as disclosed convention. SMA windows require full history. ROE/ROA use average balances and numerator consistent with ownership basis; debt/equity and negative denominators require flags. Each calculation needs a docstring and test.

## Excel workbook contract

Sheets: Cover, Sources_Raw, Historical, Assumptions, Forecast, WACC, DCF, Sensitivity, Checks (Scenarios optional). Use formulas referencing inputs rather than static exports. Separate editable inputs, formulas and source data; show units and valuation date. Use formula-based sensitivities without relying on unsupported Excel what-if features. Recalculate in a compatible spreadsheet engine or clearly state when formula caches are not evaluated. Validate against Python with agreed numerical tolerances. Export only data permitted for the intended user and usage; synthetic demo workbook must be clearly labelled.

## Quality gates

- Synthetic known-answer DCF and WACC cases; invalid WACC/g, missing data, zero debt, negative EBIT and missing shares.
- Verify balance-sheet and cash-flow identities where complete; check units and sign conventions.
- RSI known example, constant returns, insufficient data, stock split and benchmark date alignment.
- Provider errors (timeouts, rate limiting, schema drift), graceful fallback without silent field substitution.
- Excel/Python parity on same assumptions; sensitivity centre equals base case.
- UI state reset, ticker change, invalid inputs, loading/errors, responsive layout and no exposed secrets.
- Respect data terms. Do not scrape around access controls. Public demo synthetic unless rights verified; review SEBI rules before publishing stock-specific research/recommendations.

## First prompt to execute in GPT Work

> Read the three Artha guides. We are at Milestone 0 only. Inspect any existing repository before changing it. Create a minimal Python data-exploration notebook for Persistent Systems (PERSISTENT.NS) and optionally Infosys. Use yfinance locally and Upstox only if an analytics token has been configured securely. Retrieve daily prices, annual and quarterly financial statements, company identity and available market fields. Compare coverage, missing values, units and fiscal dates; manually reconcile key facts with issuer reports where possible. Produce a data dictionary and a provider comparison, with actual test evidence and limitations. Do not build the website, DCF engine or future modules yet. Never invent data or commit credentials. If Upstox is unavailable, continue with the yfinance path and clearly mark the gap.

## Decision log (append as project evolves)

| Date | Decision | Status / rationale |
|---|---|---|
| 2026-12-22 | India/NSE first; non-financial INR reporters | Agreed scope |
| 2026-12-22 | Local free-data prototype before public deployment | Data rights unresolved |
| 2026-12-22 | Upstox candidate, yfinance fallback; measure coverage first | Proposed, untested |
| 2026-12-22 | One FCFF DCF model plus basic market/FSA | Agreed direction |
| 2026-12-22 | Repo and yield as context, no causal growth formula yet | Proposed conservative baseline |
| 2026-12-22 | Working name Artha; minimal Python-first structure | Provisional |

## Session handoff template

```markdown
### Session YYYY-MM-DD
- Milestone / goal:
- Inputs and sources used:
- Files created or changed:
- Commands/tests actually run and results:
- Data coverage and financial validation findings:
- Decisions made and rationale:
- Blockers / unknowns:
- Next smallest task:
```
 
### Session 2026-12-22 · Milestone 0

The user requested a local audit page. See DATA_DICTIONARY.md for evidence, file roles, remaining gaps and exact commands. Keep the provider decision open. The notebook executed offline, 11 tests passed and the local server served the tables. Python returned no external rows. Retest under normal connectivity before extending the scope.

### Equity research extension · 2026-12-22

Keep the local research snapshot and live requests separate. Market research is at / and the original provider audit is at /audit-view. See DATA_DICTIONARY.md for the FY21–22 corrections, FY24 differences, offline coverage and commands. Updated the notebook and added research.py, market.html, statement_detail.csv and test_research.py. No primary provider or valuation assumptions selected.

### Valuation focus · 22 Dec 2026

Use completed daily closing prices with explicit dates. No live ticker or intraday requirement. The saved reference is the 21 Dec 2026 NSE close, INR 6,330. A 22 Dec closing print was not verified. The root page now prioritizes financials, peer comparisons and news. Daily chart moved to Historical data. The previous optional yfinance diagnostics remain available in research.py but no longer have a main navigation tab.

valuation.js includes four dated, manually selected event summaries, source links, a local English rule-based evaluator and a three-company comparison. Source URLs accompany the records. No automatic news ingestion, article weighting, verification of pasted text or model adjustments. Reported USD growth is YoY, operating margin is issuer-reported and may vary in definition. Single-quarter rankings are descriptive. Run node tests/test_valuation.js for the news checks.

### Peer selection and benchmark review · 22 Dec 2026

Supersedes the original three-company sample. Use the AMFI rank and ISIN for the classification available on the valuation date, with like-sized peers only. Never infer AMFI status from today's market value or fill a missing classification from a different period. Use the same quarter, reporting currency and business group. The current six-row membership extract in valuation.js is a curated June 2026 snapshot. Replace it when the next classification applies. Large-cap and small-cap filtering was tested using fixtures. Persistent remains the only subject.

Q2 FY27 default peers are Coforge and Mphasis. LTTS is optional for a broader engineering comparison. Business fit is a manual research judgment. Growth is reported INR including acquisitions. For this study, no broad vendor ticker lists should be rendered as peers. The any-company page may suggest peers from a vendor industry label, provided it says how they were chosen, says business fit is unreviewed and lets the reader change the list. The original Yahoo related-symbol extract remains raw historical evidence only. Peer median excludes the subject. Revenue from Mphasis is rounded from company-hosted reporting. The largest entry per column is highlighted within the included sample only.

The Benchmarks view uses actual, paired fiscal dates for net margin, CFO/revenue, capex/revenue and D&A/revenue. Median excludes nulls, and zero or negative denominators are omitted. FY24 uses the original figures pending reconciliation. See 01_DATA_SOURCES.md for the dated directory. Next verify Indian industry mappings and downloaded workbook metadata before calculating industry deviations or populating any DCF. Test with node tests/test_peers.js, node tests/test_valuation.js and python -m pytest -q.

### Session 2026-12-22 · NSE importer

- Milestone / goal: first ingestion slice, FY2026 consolidated NSE filing.
- Files: added nse.py, nse.js, test_nse.py and .claude/launch.json. Edited serve.py (GET /nse, POST /nse/import and /nse/fetch) and market.html (Financials → NSE filing). /research is unchanged.
- Commands: `python -m artha.nse <link>`, `python -m pytest -q` (42 passed), `node tests/test_peers.js`, `node tests/test_valuation.js`.
- Findings: direct download from nsearchives.nseindia.com worked with a plain, identified client after an earlier timeout. Persistent's press release page returned a CAPTCHA to Python, so the issuer web probe fails. Do not work around it. Live Yahoo and World Bank probes work again.
- Decisions: SQLite from the standard library for stored facts. Suspicious labels are flagged and left unmapped, never corrected silently.
- Unknowns: only one filing has been tested. Older periods, standalone, half-year and other companies may use different layouts.
- Next smallest task: import FY2025 and one peer filing, then confirm capex and right-of-use assets from the PDF.

### Session 2026-12-22 · Second year and first peer

- Files: nse.py (parser 2, --reparse, 2025 form, company lines), nse.js (company selector, crore by default), test_nse.py.
- Commands: `python -m artha.nse --reparse`, `python -m artha.nse <link>` for filings 86643 and 155702, `python -m pytest -q` (50 passed), both node checks.
- Findings: capex under the NSE property label is unreliable for Persistent in both years. Never feed `capex_ppe` into a model without a PDF check.
- Next smallest task: evaluate the NSE XBRL .xml files as the primary source, then transcribe Coforge's signed statements for reconciliation.

### Session 2026-12-22 · XBRL evaluation

- Files: documentation only. No code, stored filing or CSV changed.
- Finding: NSE XBRL is the better primary source and reaches FY2019 for income statements. Earlier notes that NSE starts at March 2025 apply to the integrated filing list only.
- Decision proposed, not yet approved: import XBRL as the primary source, keep the page importer as a cross-check, keep signed PDFs as the authority for capex, right-of-use assets and restated comparatives.
- Next smallest task: XBRL reader in nse.py with stated reporting periods, explicit tag mapping, original and restated values kept apart.

### Session 2026-12-22 · XBRL importer

- Decision: the owner approved XBRL as the primary NSE source. Signed PDFs remain the authority for capex, leased assets and restated comparatives.
- Files: nse_xbrl.py (new), test_nse_xbrl.py (new), nse.py (page parser 3, history, comparison), nse.js (Year by year), market.html (styles).
- Commands: 74 Python tests with `python -m pytest -q`, both node checks, sixteen XBRL imports, live link import in the browser.
- Next smallest task: load the quarterly XBRL files, or transcribe Coforge's signed statements for reconciliation.

### Session 2026-12-22 · Quarterly filings

- Loaded 50 quarterly XBRL files. Added Quarter by quarter, a company selector on every NSE tab, and handling for revised filings and wrong symbols.
- Files: nse.py, nse.js, market.html, test_nse_xbrl.py, DATA_DICTIONARY.md.
- Commands: 86 Python tests with `python -m pytest -q`, both node checks, browser check at desktop and 375 px.
- Next smallest task: transcribe Coforge's signed statements so its NSE figures can be reconciled.

### Session 2026-12-22 · Coforge signed reports

- Added coforge_signed.csv (13 periods) and compared it with every stored Coforge year-end and September filing. 248 of 255 figures match and each difference has a recorded reason.
- Corrected: September 2024 current asset amounts sit one line too low in the NSE file. Receivables were shown as 232.3 crore instead of 2,397.2.
- Files: coforge_signed.csv (new), nse.py (XBRL parser xbrl-2, signed comparison by symbol, reasons for gaps), nse.js, market.html, test_nse_xbrl.py, DATA_DICTIONARY.md. Stored originals were read again with `python -m artha.nse --reparse`.
- Commands: 89 Python tests, both node checks, browser check at desktop and 375 px.
- Unknowns: the signed September 2026 report (later found, see DATA_DICTIONARY.md), and restated FY2026 Q1 and Q2 figures.
- Next smallest task: collect restated quarters from later reports as a separate series, so growth rates compare like with like.

### Session 2026-12-22 · Any NSE company

- Decision: the owner restated the Stage 1 goal. Type any ticker, collect all the data and peers, and keep the statements as detailed as the filing. Detailed work on Persistent and Coforge alone is paused, including restated quarters.
- Added `/company`: search, collection with progress, ten sections, editable peers. Persistent's own page is unchanged apart from a link to it.
- Files: company.py, company.html, company.js, test_company.py (new). nse.py (files placed by NSE's list, detailed statements), nse_xbrl.py (related party tables ignored), serve.py (/company routes), market.html (link).
- Collected live: ITC, UltraTech, Infosys, Tata Motors PV, M&M, Persistent, KPIT, 20 Microns, Nestle, Siemens, DMart, Dixon, HDFC Bank, Bajaj Finance. About 5–8 seconds each.
- Commands: 110 Python tests, both node checks, browser check at desktop and 375 px. All 496 stored XBRL filings read again with the current code gave the same figures.
- Known limits: bank, finance company and insurer NSE forms, and notes inside annual reports.
- Next smallest task: extract the notes a DCF needs from annual report PDFs, starting with debt, leases, receivables and fixed assets.

### Session 2026-12-22 · Live search and annual report notes

- Decision: the owner wants a dynamic site. Every search fetches live, and no list of collected companies is shown. Saved copies are a dated fallback only. The saved pages of 14 test companies were deleted.
- Added `notes.py` and the Notes tab. See DATA_DICTIONARY.md for what is read and what confirmed means.
- NSE sometimes ends a PDF download early without an error. The length and end of file are now checked, with three attempts.
- Files: notes.py, test_notes.py (new), company.py, company.js, company.html, serve.py, test_company.py, requirements.txt (pymupdf).
- Commands: 135 Python tests, both node checks, browser check at desktop and 375 px with Asian Paints, Dabur and ICICI Bank.
- Next smallest task: read the NSE forms of banks and finance companies, or add earlier annual reports so notes cover more than two years.

### Session 2026-12-23 · Industry data and news

- Decision: the owner does not need intraday prices. The aim is DCF, residual income, comparables and research reports, so industry data and news come first. Upstox is parked: its documented balance sheet has 8 lines, its other fundamentals largely repeat NSE and Yahoo, and it needs an account.
- Added the Industry and News tabs. See DATA_DICTIONARY.md.
- Files: industry.py, news.py, test_industry.py, test_news.py (new), company.py, company.js, company.html, serve.py, test_company.py, requirements.txt (xlrd, openpyxl).
- Commands: 162 Python tests, both node checks, browser check with Havells, Laurus Labs and a 2026 listing. 20 Microns and HDFC Bank collected without errors.
- Known limits: thin press coverage of smaller companies, tone by word rules, industry averages dated January 2026. No rupee government bond yield is collected yet.
- Parked: preparing the GitHub version, BSE-only companies.
- Next smallest task: collect the 10-year Indian government bond yield, or start the valuation inputs page.

### Session 2026-12-23 · Valuation study and data check

- Decision: the owner paused news and sentiment work. The News tab stays as it is.
- Studied the owner's investment banking book and templates, Damodaran's class material and the ExInFM list. Findings are in 04_VALUATION_METHODS_AND_DATA.md.
- No code changed. Eight companies were collected to test every model input, and the six added for this were removed.
- Next smallest task: replace Yahoo's beta with one measured against the Nifty 50, and collect the RBI 10-year yield, analyst estimates and Damodaran's rating spreads.

### Session 2026-12-23 · Valuation inputs

- Decision: the owner asked for an Indian source for beta and RBI for the risk-free rate, and left forecasts and cost of debt to the agent.
- Added the Valuation inputs tab: cost of equity, debt and capital with every input editable, beta choices, borrowing margin and analyst forecasts. Yahoo's beta is no longer collected or shown on company pages.
- Files: capital.py, capital.js, test_capital.py, test_capital.js (new), company.py, company.js, company.html, serve.py, test_company.py.
- Commands: 179 Python tests, three node checks, browser check at desktop and 375 px with ITC and HDFC Bank. Ten companies collected live. NSE's Nifty closes matched Yahoo's on all 1,279 shared days.
- Mistake and repair: the new module first wrote into `.local/market.json`. See DATA_DICTIONARY.md. A test now guards against it.
- Known limits: beta for shares listed under three years comes from peers or industry. No size premium. Edits on the page are not saved.
- Next smallest task: the DCF, starting from free cash flow history built from the filings.

### Session 2026-12-23 · DCF

- Added the DCF tab: ten-year free cash flow projection, value per share, checks against the price and multiples, and two sensitivity tables. Every assumption can be changed and is kept in the browser.
- Decision: default assumptions follow stated rules and are not tuned to market prices.
- Files: dcf.py, dcf.js, test_dcf.py, test_dcf.js (new), company.py, company.js, company.html, serve.py.
- Commands: 186 Python tests, four node checks, browser check at desktop and 375 px. Thirteen companies collected live, 19 stored companies used to test the line picking.
- Found: Siemens files an 18-month year labelled as 12 months. Infosys stopped filing lease payments separately. Persistent moved unbilled revenue between lines in FY2026.
- Next smallest task: residual income, which reuses the cost of equity and also suits banks once their forms are read. Or a comparables valuation from the peer table.

### Session 2026-12-23 · Comparables

- Added the Comparables tab: six multiples, tick boxes for peers and methods, a range chart beside the DCF and the 52-week price, and a check of whether the company deserves more or less than the middle peer.
- Fixed: EV / EBITDA for dollar reporters on every tab, a day-old last price, and peer lists too thin to use.
- Files: comparables.js, test_comparables.js (new), company.py, company.js, company.html, dcf.py, dcf.js, capital.py, serve.py, test_company.py, test_dcf.py.
- Commands: 192 Python tests, five node checks, browser check at desktop and 375 px. Thirteen companies collected live. ITC's EV / EBITDA and P/E values were worked out separately and matched.
- Next smallest task: sum of the parts for groups like ITC and Mahindra, or residual income, which also suits banks.

### Session 2026-12-23 · Sum of the parts

- Added the Parts tab: each filed business on its own multiple, a bar chart from the businesses to one share, the multiple today's price implies for the largest business, and a table of multiples against a holding company discount. Every choice can be changed and is kept in the browser.
- The DCF tab now sends groups with a lending arm to the Parts tab. "Valuation inputs" is labelled "Inputs" in the menu to make room.
- Files: parts.py, parts.js, test_parts.py, test_parts.js (new), company.py, company.js, company.html, serve.py.
- Commands: 221 Python tests, six node checks, browser check at desktop and 375 px. Nine groups opened with live data. ITC was worked out separately and matched.
- Weak spots: TMPV's costs outside the segments are 61% of segment profit, so its value is not reliable. Small companies such as DCM Shriram come out far above their price, because India's averages are set by larger companies.
- Next smallest task: residual income, or reading the bank and finance company forms it needs.

### Session 2026-12-23 · Residual income

- Added the Residual tab, the first method here that gives banks, finance companies and insurers a value of their own and not only against peers.
- The bar chart on the Parts tab is now a shared function, `ladder`, used by both tabs.
- Files: residual.py, residual.js, test_residual.py, test_residual.js (new), company.py, company.js, company.html, serve.py.
- Commands: 231 Python tests, seven node checks, browser check at desktop and 375 px. Fourteen companies opened with live data. ITC was worked out separately from its dividends and matched.
- Next smallest task: read the bank and finance company forms filed with NSE, to replace Yahoo's figures. Or a summary page that sets all the methods side by side.

### Session 2026-12-23 · Valuation summary

- Added the Summary tab: the combined value, a range chart with analysts' targets and the 52-week price, how well each method fits and why, what explains each gap, and what would make today's price right.
- Each method now has one shared model function. The range chart is shared as `spans`. "Ownership" is labelled "Owners" in the menu to make room.
- Files: summary.js, test_summary.js (new), company.js, company.html, serve.py.
- Commands: 231 Python tests, eight node checks, browser check at desktop and 375 px. Eleven companies opened with live data.
- Next smallest task: prepare the project for GitHub (see the parked list), or read the bank and finance company forms filed with NSE.

### Session 2026-12-23 · Stage 2 validation

- Compared the unchanged models with Simply Wall St, ValueInvesting.io and Alpha Spread for ten companies. Results, errors and fix order are in 05_STAGE2_VALIDATION.md.
- No model code was changed. Collection ran in a temporary copy, so no test company was added to the site.
- Found: deals and share issues after the balance sheet are missed (Sun Pharma, Persistent), and a discontinued row blanks Sum of the parts (Hindustan Unilever).
- Commands: 231 Python tests and eight node checks passed in the copy.
- Next smallest task: fix those two errors, with tests.

### Session 2026-12-23 · Stage 2 fixes

- Fixed: takeovers after the balance sheet, share placements after the balance sheet, and discontinued rows in Sum of the parts. Rules and limits are in DATA_DICTIONARY.md, results in 05_STAGE2_VALIDATION.md.
- Files: dcf.py, dcf.js, parts.py, parts.js, residual.py, company.js and their tests.
- Commands: 236 Python tests and eight node checks. The same ten companies were run before and after, and only the three faulty ones moved. Those three were opened on the page with live data, in a temporary copy.
- Next smallest task: use the September balance sheet in the DCF when it is filed, or decide on the three design choices in 05_STAGE2_VALIDATION.md.

### Session 2026-12-23 · Newest balance sheet in the DCF

- The DCF starts from the newest balance sheet filed. `money` moved from parts.py to dcf.py, so both methods read it the same way.
- Files: dcf.py, dcf.js, parts.py, company.js, test_dcf.py, test_dcf.js.
- Commands: 239 Python tests and eight node checks. Ten companies run before and after, DCF changes from −4.5% to +0.7%. UltraTech and Havells opened on the page with live data, in a temporary copy.
- Next smallest task: decide on the three design choices in 05_STAGE2_VALIDATION.md.

### Session 2026-12-23 · Years for growth to slow

- The DCF tab has a choice of 10, 15 or 20 years. It starts at 10, so no value changed. `CHOICES` in dcf.js holds the list.
- Corrected the validation report: the quick slowdown is one of several reasons the DCF is low, not the main one.
- Files: dcf.js, company.js, summary.js, test_dcf.js, test_summary.js.
- Commands: 239 Python tests and eight node checks. Ten companies run at each choice. Persistent opened on the page with live data: change, reload, summary and undo.
- Next smallest task: decide how beta is chosen and how residual income counts, items 5 and 6 in 05_STAGE2_VALIDATION.md.

### Session 2026-12-23 · Averaged beta

- Beta starts as the average of the company's own, its peers' and one industry figure. The rule was set on general grounds and not fitted to prices. The company's own beta is still one click away and gives the earlier values.
- Files: capital.js, company.js, test_capital.js.
- Commands: 239 Python tests and eight node checks. Ten companies run before and after. UltraTech and HDFC Bank opened on the page with live data.
- Next smallest task: decide how residual income counts, item 6 in 05_STAGE2_VALIDATION.md.

### Session 2026-12-23 · Residual income for lenders only

- Residual income counts in the summary only for lenders. For others it is shown for comparison (`aside` in summary.js), and the reader can add it.
- Files: summary.js, company.js, test_summary.js.
- Commands: 239 Python tests and eight node checks. Ten companies run before and after. UltraTech and HDFC Bank opened on the page with live data.
- Next smallest task: test the model on past dates, comparing old valuations with what happened later. Today's checks cannot show whether it predicts anything.

### Session 2026-12-23 · Test on past dates

- 79 companies valued as of June 2023, 2024 and 2025 with only what was known then. Results in 06_PAST_TEST.md and 06_PAST_TEST.csv. The DCF did not reliably pick better shares, and did no better than a low P/E.
- No site code changed. The work was done in a separate copy, so no test company was added to the site.
- Next smallest task: decide how sales growth is set when there are no analyst forecasts. Past growth was too high in 69% of cases.

### Session 2026-12-23 · Growth without forecasts

- Without usable analyst forecasts, growth starts midway between the company's own past and 10%. Checked on filed sales of 164 companies, 93 of them not used to choose the rule. See 06_PAST_TEST.md.
- Companies with forecasts are unchanged. Of the ten test companies only Sun Pharma moved, DCF 989 to 956.
- Files: dcf.js, company.js, test_dcf.js.
- Commands: 239 Python tests and eight node checks. Paramount Communications (no analysts) and Sun Pharma opened on the page with live data.

### Session 2026-12-23 · Excel workbook

- A company's valuation downloads as an Excel model: eleven analysis sheets, then raw data, with charts tied to the cells. The rules mirror the page's model in capital.js, dcf.js, residual.js, comparables.js, parts.js and summary.js. **Change a rule there and it must be changed in workbook_pages.py too.** test_workbook.py runs both and fails if they differ.
- Files: workbook.py, workbook_pages.py, workbook_calc.py, workbook_trace.py, serve.py, company.js, requirements.txt (xlsxwriter), test_workbook.py, test_state.js, test_workbook.json.gz (saved data for the tests).
- Checks: eleven companies in three sets of choices agree with the page on every method, range, headline and cost of capital. Real Excel recalculated eleven of those files, and two more with changes, and got the same numbers. Four companies with 17 kinds of missing data also build without errors.
- Next smallest task: the range instead of one headline when methods disagree widely, which is noted but not decided.

### Session 2026-12-23 · New look and motion

- Another agent restyled the three pages (CSS and the brand mark only). Checked on every tab at desktop and phone width. Fixed: pale industry names in the search list, a collapsed first column in the Source catalogue, and a grey gap under Key figures.
- motion.js and motion.css add movement: the tab marker slides, cards arrive, range bars and chart lines draw, and figures changed by an assumption light up. motion.js watches the page redraw and never sets data. The pages work without it, and it does nothing when the system asks for reduced motion.
- The search page has an illustration of four methods against one price. It shows no real company.
- Files: motion.js, motion.css, serve.py (two routes), company.js (loading shapes, busy button), company.html, market.html, index.html.
- Commands: 269 Python tests and eight node checks, and all tabs opened in the browser.

### Session 2026-12-23 · Ready for a public repository

- Decision: the repository is public, so nothing collected goes in it. `.gitignore` keeps out .local, the PDFs, ImpliedROCROE.xlsx, samples, test_workbook.json.gz, 05_STAGE2_VALIDATION.md and 06_PAST_TEST.csv. They stay on the owner's computer.
- made_up.py invents an electrical company and a bank, and runs them through the site's own code. test_workbook.py always tests those two. It also tests the two real ones when test_workbook.json.gz is present.
- Fixed: the workbook tests read Nifty levels from .local, so they depended on this computer. The invented companies bring their own.
- Added README.md and docs/summary.png, a picture of the invented company.
- Fixed: on a first run the company finished before Damodaran's averages had downloaded. Three methods were missing, the headline came from Comparables alone (ITC showed 725, not 356), and the page never updated. Now it says it is waiting, holds back the valuation tabs and the Excel button, and fills in when the averages arrive.
- Checked in two fresh copies with only the packages in requirements.txt: first start, a full ITC collection, the Excel download and all tests.
- Licence: MIT, chosen by the owner. It covers the code and writing, not collected data.

### Session 2026-12-23 · Folders and a public demo

- Moved every file from the main folder into artha, web, data, tests, docs and demo. Python modules are now a package: run them as `python -m artha.nse`, not `python nse.py`. `python serve.py` is unchanged. Entries above this one use the old places.
- The demo is the company page as a plain website. demo/demo.js answers the page's requests from saved files, so web/company.js is used as it is. demo/build.py stops if the page changes in a way that would break it.
- The demo holds only invented companies: electricals, software, cement and a bank. Hosting live data publicly would republish NSE and Yahoo figures, so it was not done.
- Fixed: cards sliding in could widen the page for a moment on a phone.

### Session 2026-12-23 · Ready to run as a private site

- artha/hosted.py adds a password-protected mode for a hosting company, on only when ARTHA_SITE is set. On the owner's computer nothing changes. Steps are in deploy/README.md.
- Hosted: every page but the login needs a signed cookie, eight wrong passwords in 15 minutes stop further tries, and only the company page is reachable. The older study, its import tools and .local are not. It will not start without a password of 14 characters or more.
- Hosted: a collection under 12 hours old is used again (15 minutes after Refresh data), and at most 60 companies are collected in a day.
- Fixed: Excel download failed on the full site after the move into folders, because one import inside serve.py was missed. test_hosted.py now downloads a file through the real server.
- Measured: 386 MB of memory at most, with two companies and an Excel file. About 10 MB of storage for each company.
- Cloud machines could collect everything: ITC, INFY and HAVELLS on three GitHub machines, 2026-12-23.

### Session 2026-12-23 · Share from the owner's computer

- Decision: no paid host. `python serve.py --share` serves the site from the owner's computer through Tailscale Funnel while the window is open. The Docker files and Railway steps in the entry above were removed.
- artha/share.py finds Tailscale, asks for the password, starts the site on 127.0.0.1:8742 and opens the tunnel. artha/hosted.py still holds the login and limits. Steps are in docs/SHARING.md.
- The password is never saved. login.check keeps a scrambled mark, only to notice a mistyped password at the start.
- Chosen over Cloudflare quick tunnels (new address every start, for testing only) and ngrok's free plan (a warning page for visitors, 1 GB a month).
- Not tested yet: a real Tailscale connection. It was not installed on this computer. The tests use a stand-in.
