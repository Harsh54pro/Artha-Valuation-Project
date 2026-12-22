# Artha — Indian financial data source catalogue

**Research snapshot:** 22 December 2026 | **Scope:** Indian equities, macroeconomics and future CFA modules | **Status:** living catalogue, not a verified bulk-data licence.

## 1. Access classifications

- **API-free:** no separate API fee advertised; account, authentication, quotas and other conditions may apply.
- **Public:** freely browsable or downloadable; not necessarily a supported API or open licence.
- **Freemium:** limited free access; never assume unrestricted export.
- **Candidate:** useful lead, not yet tested or fully verified.
- **Paid:** not part of the zero-cost baseline.

Free access does not mean permission to scrape, cache indefinitely, redistribute, display to others or embed raw data in downloadable Excel files. Record permissions separately for each activity. Never commit credentials or restricted datasets to GitHub.

## 2. Primary equity data sources

| Source | Access | Available data / purpose | Integration decision |
|---|---|---|---|
| [Upstox developer API](https://upstox.com/developer/api-documentation/) | API-free, account/token | Indian OHLCV, quotes, instrument master, fundamentals, options and market information | First provider to test locally |
| [Upstox Analytics Token](https://upstox.com/developer/api-documentation/analytics-token/) | Read-only, one-year validity documented | Authentication for supported analytics endpoints | Store server-side in environment variable |
| [Upstox Fundamentals](https://upstox.com/developer/api-documentation/announcements/company-fundamentals-api/) | API-free candidate under account terms | Company profile, statements, ratios, shareholding, corporate actions, competitors | Verify actual historical coverage and entitlement |
| [Upstox historical candles](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) | Account/token | OHLCV, OI where applicable; daily history documented from 2000, intraday from 2022, subject to instrument and request limits | Retrieve 5–10 years daily initially; verify limits |
| [yfinance](https://github.com/ranaroussi/yfinance) / [Yahoo Finance](https://finance.yahoo.com/) | Unofficial, normally no account | Prices, splits, dividends, profile, market cap, shares, statements | Local fallback; personal-use restrictions |
| [Angel One SmartAPI](https://smartapi.angelone.in/faq) | Free historical API advertised; account required | Historical candles and quotes | Backup market-data provider; no assumed statement coverage |
| [NSE all reports](https://www.nseindia.in/all-reports) | Public downloads | Bhavcopies, price/volume, delivery, derivatives, debt reports | Manual archive ingestion; permissions check |
| [BSE](https://www.bseindia.com/) | Public browsing/downloads for selected reports | Prices, corporate results, disclosures and actions | Cross-check or secondary exchange |
| [Nifty Indices](https://www.niftyindices.com/) | Public selected reports | Index levels, constituents, factsheets and methodologies | Benchmark Nifty 50/TRI and sector indices; check history and rights |
| [Screener.in](https://www.screener.in/) | Freemium browsing | Multi-year company statements, ratios, annual report references | Manual cross-check only; do not assume free API/export |
| [Moneycontrol](https://www.moneycontrol.com/) / [Tickertape](https://www.tickertape.in/) | Freemium browsing | Company snapshots, financials, news and ratios | Human research; not ingestion defaults |
| [Fincrux](https://fincrux.org/) / [DalalOS](https://dalalos.in/data-api) | Candidate | Indian structured financial datasets | Verify existence, current quota, provenance and licence before adoption |

### Explicitly not free substitutes

- [Zerodha Kite](https://www.zerodha.com/products/api/): free personal plan is not a free historical/live-data plan; paid data plan advertised at ₹500/month at review.
- [DhanHQ](https://dhanhq.co/trading-apis/): free trading API is distinct from paid data API per [support pricing](https://blog.dhan.co/support/platforms/dhanhq-api/what-are-the-available-api-subscription-plans-and-how-can-i-subscribe-to-them/).
- Commercial terminals and institutional databases (CMIE Prowess, Capitaline, Bloomberg, FactSet) are outside baseline. Institutional access does not imply redistribution rights.

### What to expect from yfinance

Historical daily prices can span much of listing history with `period="max"`, subject to gaps and corporate actions. Annual fundamentals commonly cover about four periods, quarterly about five; these are typical endpoint limits, not guaranteed coverage. Intraday history is shorter. Inspect actual results, not assumed dates. Retrieve `.financials`, `.balance_sheet`, `.cashflow`, quarterly equivalents, `.history()`, `.actions`, and profile/share data independently. Explicitly choose price adjustment behaviour and record it. Never treat missing data as zero.

### Upstox first experiment

Resolve NSE symbol to ISIN and instrument key from the [instrument documentation](https://upstox.com/developer/api-documentation/instruments/). Fundamentals use ISIN; candle endpoints use instrument key. Inspect [income statement](https://upstox.com/developer/api-documentation/get-income-statement/) and the linked balance-sheet/cash-flow docs for current query parameters, including detailed statement and consolidated options. Record annual and quarterly period counts separately. **No authenticated endpoint has been called yet; historical statement depth remains unknown.**

## 3. Corporate filings, accounting and governance

| Source | Data | Access / use |
|---|---|---|
| [SEBI corporate filings directory](https://www.sebi.gov.in/curation/corporate_filings.html) | Links to exchange disclosures | Public; authoritative discovery |
| [NSE annual reports](https://www.nseindia.com/companies-listing/corporate-filings-annual-reports) | Annual report PDFs | Public; manual download/link first |
| [NSE annual report XBRL](https://www.nseindia.in/companies-listing/corporate-filings-annual-reports-xbrl) | Structured reports where available | Public discovery; taxonomy work deferred |
| [NSE integrated filings](https://www.nseindia.com/companies-listing/corporate-integrated-filing) | Financial results and disclosures | Public; inspect historical coverage |
| [BSE corporate filings](https://www.bseindia.com/corporates.html) | Results, shareholding, announcements | Public |
| Issuer investor relations pages | Annual reports, presentations, earnings calls, management guidance | Public; link original source and page |
| [MCA](https://www.mca.gov.in/) | Company master data, statutory documents, Ind AS materials | Mixed; some document retrieval requires payment/login |
| [ICAI](https://www.icai.org/) | Accounting standards and educational material | Public selected resources; not company data |
| [SEBI](https://www.sebi.gov.in/) | LODR, research analyst rules, circulars | Public; check latest amendments before launch |
| [NFRA](https://nfra.gov.in/) | Audit quality and enforcement publications | Public; later accounting quality research |

Annual reports provide notes on revenue recognition, inventory, depreciation, leases, impairment, deferred taxes, contingencies, related parties, segments, debt and auditors. Use manual annotations first. Preserve page number, reporting period, consolidated/standalone basis and filing date. Tools such as [Arelle](https://github.com/Arelle/Arelle) and [NseIndiaApi](https://github.com/bennythadikaran/NseIndiaApi) are optional future parsing aids, not data licences or guaranteed APIs.

## 4. Indian macroeconomic and fixed-income datasets

| Source | Variables | Typical frequency / application |
|---|---|---|
| [RBI DBIE](https://data.rbi.org.in/) | Repo, CRR, SLR, G-Sec/T-bill yields, lending rates, credit, money supply, FX, BoP, corporate sector statistics | Daily/event/monthly/quarterly/annual; WACC, macro dashboard, monetary transmission |
| [RBI](https://www.rbi.org.in/) | MPC resolutions, policy reports, auction results | Event-based; policy chronology and bonds |
| [MoSPI eSankhyiki](https://esankhyiki.mospi.gov.in/) | GDP/GVA, CPI, IIP, labour and other statistics | Monthly/quarterly/annual; API catalogue and downloads |
| [Open Government Data](https://data.gov.in/) | Ministry datasets, including [eSankhyiki catalogue](https://data.gov.in/catalog/e-sankhyiki) | Dataset-specific; some APIs need key; inspect licence |
| [Office of Economic Adviser](https://eaindustry.nic.in/) | WPI and industrial statistics | Monthly; input cost and inflation |
| [India Budget](https://www.indiabudget.gov.in/) | Budget, fiscal deficit, expenditure, Economic Survey | Annual; fiscal scenarios |
| [Controller General of Accounts](https://cga.nic.in/) | Government receipts/expenditure | Monthly/annual; fiscal monitoring |
| [FBIL](https://www.fbil.org.in/) | Benchmark rates, FX and valuation benchmarks where published | Daily; access terms and fees vary |
| [CCIL](https://www.ccilindia.com/) | Debt and money-market statistics and yield information | Daily/periodic; public reports, verify downloadable series |
| [World Bank Open Data](https://data.worldbank.org/country/india) / [API docs](https://datahelpdesk.worldbank.org/knowledgebase/topics/125589-developer-information) | GDP, population, trade, development | Mostly annual; long-run context |
| [IMF Data](https://data.imf.org/) | Macro, external sector, forecasts | Varies; distinguish estimates and realised data |
| [FRED](https://fred.stlouisfed.org/) | International macro, US yields, commodities, selected India series | Varies; series-specific rights; API key where required |
| [Damodaran data](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/data.html) / [country risk premiums](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datafile/ctryprem.html) | ERP, country risk, beta, industry benchmarks | Snapshot-based; methodology and currency alignment required |

Start with repo rate and INR government bond yield; optionally CPI and GDP. Manual CSV import is acceptable. MoSPI provides an API catalogue, so later automation need not rely on scraping. Preserve observation date, release date, vintage, base year, seasonal adjustment, units and revision status. Do not forward-fill unreleased GDP into historical backtests. Repo rate is not the long-term risk-free rate; an INR G-Sec yield can also contain sovereign and liquidity premia.

### Valuation reference directory · reviewed 22 December 2026

| Source | Application | Scope |
|---|---|---|
| [AMFI archive](https://www.amfiindia.com/otherdata/categorisation-of-stocks) | Use the classification available at the valuation date. | Refresh each half-year |
| [AMFI June 2026](https://portal.amfiindia.com/spages/AverageMarketCapitalization30Jun2026.pdf) | Match by ISIN. Ranks 1–100 large, 101–250 mid, 251 onward small. | Selected rows from pages 1–3 |
| [ExInfM](https://exinfm.com/free_spreadsheets.html) | FCFF 10–11, WACC 19, comparable companies 45, sensitivity 65–66 and EVA 90–91. | Design checks only. No code, macros or templates imported |
| [Damodaran class list](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/classlist.htm) | Corporate finance and valuation lectures, examples and exercises. | Methodology |
| [Damodaran older directory](https://pages.stern.nyu.edu/~adamodar/pc/datacurrent.html) | Header dated 5 January 2024. | Use current directory for discovery |
| [Damodaran current directory](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datacurrent.html) | Annual refresh 9 January 2026. Check dates inside individual files. | Industry aggregates, separate from AMFI peers |
| [NYU Capex, depreciation and reinvestment](https://pages.stern.nyu.edu/~adamodar/pc/datasets/capexIndia.xls) | Compare capital intensity. Check whether acquired assets are included. | Reinvestment · workbook pending verification |
| [NYU Working capital](https://pages.stern.nyu.edu/~adamodar/pc/datasets/wcdataIndia.xls) | Compare operating working capital relative to sales after excluding financing items. | Reinvestment · workbook pending verification |
| [NYU R&D](https://pages.stern.nyu.edu/~adamodar/pc/datasets/R%26DIndia.xls) | Review expensed research before making any capitalization adjustment. | Reinvestment · workbook pending verification |
| [NYU Goodwill](https://pages.stern.nyu.edu/~adamodar/pc/datasets/goodwillIndia.xls) | Separate acquisition-driven expansion from organic investment. | Reinvestment · workbook pending verification |
| [NYU Operating and net margins](https://pages.stern.nyu.edu/~adamodar/pc/datasets/marginIndia.xls) | Check how far historic margins differ from the broader industry. | Returns · workbook pending verification |
| [NYU Return on equity](https://pages.stern.nyu.edu/~adamodar/pc/datasets/roeIndia.xls) | Separate operating performance from leverage when comparing ROE. | Returns · workbook pending verification |
| [NYU Economic value added](https://pages.stern.nyu.edu/~adamodar/pc/datasets/EVAIndia.xls) | Check return on invested capital against the cost of capital. | Returns · workbook pending verification |
| [NYU Employee measures](https://pages.stern.nyu.edu/~adamodar/pc/datasets/EmployeeIndia.xls) | Test revenue per employee using comparable headcount conventions. | Returns · workbook pending verification |
| [NYU Industry betas](https://pages.stern.nyu.edu/~adamodar/pc/datasets/betaIndia.xls) | Review unlevered beta before applying target leverage. | Risk · workbook pending verification |
| [NYU Costs of capital](https://pages.stern.nyu.edu/~adamodar/pc/datasets/waccIndia.xls) | Check currency and nominal basis before comparing to INR WACC. | Risk · workbook pending verification |
| [NYU Tax rates](https://pages.stern.nyu.edu/~adamodar/pc/datasets/taxrateIndia.xls) | Compare effective tax rates and investigate one-off items. | Risk · workbook pending verification |
| [NYU Debt and leases](https://pages.stern.nyu.edu/~adamodar/pc/datasets/debtdetailsIndia.xls) | Separate leases from borrowings consistently across peers. | Risk · workbook pending verification |
| [NYU Country premiums · July 2026](https://pages.stern.nyu.edu/~adamodar/pc/datasets/ctrypremJuly26.xlsx) | Check India country risk assumptions for overlap with the equity premium. | Risk · workbook pending verification |

Before importing any workbook, verify internal vintage, India coverage, industry definition, sample size, currency, scale, weighting, exclusions, licence and treatment of leases and acquisitions. A country premium must not be added twice. The catalogue records link discovery only. Files were not opened or executed.


## 5. Sector, derivatives, funds and alternative datasets (future)

| Source | Potential dataset / application |
|---|---|
| [NSE reports](https://www.nseindia.in/all-reports) | F&O bhavcopies, OI, participant positioning, contract data, India VIX |
| [Upstox option chain documentation](https://upstox.com/developer/api-documentation/) | Option chains, quotes, Greeks where supported; historical expired contracts/Greeks must be checked separately |
| [AMFI](https://www.amfiindia.com/) | Mutual fund NAV, AUM and flows; portfolio research |
| [NSDL](https://www.fpi.nsdl.co.in/) | FPI investment trends and holdings aggregates |
| [CDSL](https://www.cdslindia.com/) | Depository and FPI statistics where published |
| [PPAC](https://ppac.gov.in/) | Oil, petroleum prices, consumption and imports |
| [Central Electricity Authority](https://cea.nic.in/) | Generation, capacity, power demand and fuel |
| [VAHAN dashboard](https://vahan.parivahan.gov.in/vahan4dashboard/) | Vehicle registrations; coverage caveats |
| [TRAI](https://www.trai.gov.in/) | Telecom subscriptions and sector performance |
| [DGCI&S](https://www.dgciskol.gov.in/) / [TradeStat](https://tradestat.commerce.gov.in/) | Merchandise trade, commodity/country exposures; access varies |
| [AGMARKNET](https://agmarknet.gov.in/) | Agricultural market prices and arrivals |
| [Labour Bureau](https://labourbureau.gov.in/) | Labour and wage indices |
| [MoSPI microdata](https://microdata.gov.in/) | ASI, PLFS, household surveys; access and reuse vary by dataset |
| [Kaggle](https://www.kaggle.com/datasets) | Historical research datasets; check uploader provenance, stale data, and licence |

These are discovery links, not claims of unrestricted APIs. Do not integrate until a specific research question needs the data.

## 6. Data source policy and verification log

Key documents: [Upstox usage policy](https://upstox.com/developer/api-documentation/api-usage-policy/), [NSE data policy](https://www.nseindia.in/static/market-data/nse-data-policy), [yfinance README](https://github.com/ranaroussi/yfinance/blob/main/README.md), [MoSPI access FAQ](https://mospi.gov.in/faq). Upstox policy specifically restricts showing its market data to other users, including educational platforms. yfinance describes Yahoo data as intended for personal use. Public availability of exchange and issuer data is not blanket redistribution consent.

For every source maintain: source_id, official URL, access type, endpoint/dataset, last verified date, coverage, units, quota, licence/terms URL, local use status, storage status, public display status, export status, attribution requirements and test evidence. Default unknown permissions to blocked for public use. Prefer synthetic public demos and user-supplied permitted inputs. No paywall bypasses or rate-limit evasion.

**Review status:** Upstox token/fundamentals/usage policy, Angel One free historical access, Zerodha/Dhan paid-data distinction, NSE reports/policy, RBI DBIE and MoSPI catalogue were checked against published documentation in this planning session. Other catalogue entries are research leads; exact APIs, histories and terms are not all independently verified. The list is intentionally extensible, not an exhaustive inventory of every Indian dataset.
