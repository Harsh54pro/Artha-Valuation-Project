# Artha — project goals and incremental roadmap

**Status:** planning only | **Date:** 22 December 2026 | **Working name:** Artha (not final)

## Vision

Build an open-source Indian equity research laboratory that evolves alongside the owner's CFA studies. Convert theory into explainable financial calculations, notebooks, an interactive website and eventually reusable financial modelling tools. Start small; financial correctness and transparent assumptions matter more than the number of features.

## Current scope — Version 0.1

- NSE-listed, INR-reporting non-financial operating companies only; no US/SEC integration.
- One ticker input; resolve company identity, load historical market prices and consolidated financial statements.
- Target five completed annual fiscal years, with four acceptable when clearly disclosed; collect more only when readily available.
- Basic market analytics: price and volume chart, daily/monthly returns, 14-period Wilder RSI, 50/200-day SMA, MACD, annualised historical volatility, benchmark beta.
- Basic FSA: historical statements, revenue growth, EBIT margin, net margin, ROE, ROA, current ratio, debt/equity and interest coverage where valid.
- One five-year FCFF DCF model with editable growth, margins, tax, depreciation, capex, operating working capital, WACC and terminal assumptions.
- Display RBI repo rate and INR government bond yield as context. No automatic causal repo-to-growth formula yet.
- Source links to annual reports and results; no automated PDF or XBRL parser yet.
- Interactive financial forecasts, enterprise-to-equity bridge, WACC/growth sensitivity and simple bear/base/bull assumptions.
- Downloadable formula-driven Excel workbook, locally, with data provenance and checks; only permitted data may be exported.
- No trading execution, investment calls, user accounts, paid APIs, complex ML, or elaborate infrastructure.

## Milestone 0 — data audit (do this first)

- [ ] Prepare local environment and read-only Upstox analytics token if the owner has an account. Do not ask for secrets in chat; use local environment variables.
- [x] Create notebook `01_data_exploration.ipynb`.
- [ ] Test `PERSISTENT.NS` first, then INFY, TCS, ITC, ULTRACEMCO; add a bank as rejection test.
- [ ] Compare Upstox vs yfinance annual/quarterly period counts, coverage, fields, units, fiscal-year ends, consolidation and freshness.
- [ ] Retrieve daily OHLCV and benchmark prices; record adjusted/unadjusted status.
- [x] Compare key line items with annual reports for at least two years. FY25 and FY26 audited consolidated statements checked against issuer releases. Vendor checks remain open.
- [ ] Record missing values and conflicts, never fill with zero automatically.
- [ ] Obtain repo and government yield series via manual CSV if needed.
- [x] Produce data dictionary, source registry and provider comparison table.
- [ ] Decide primary provider based on measured coverage and permitted use.

**Exit gate:** evidence-backed sample dataset and documented field mappings. If no Upstox credential is available, use yfinance and permitted manual filings first, mark Upstox untested; do not block all development.

## Milestone 1 — financial model

- [ ] Build manual reference DCF workbook for Persistent Systems with explicit valuation date.
- [ ] Implement pure Python calculations, independent of data providers and UI.
- [ ] Compute default assumptions from valid historical ratios and show their origin.
- [ ] Implement CAPM/WACC with editable market-value equity, debt proxy and cost-of-debt assumptions.
- [ ] Validate terminal growth, terminal reinvestment and enterprise-to-equity bridge.
- [ ] Implement market indicators and FSA ratios, with documented definitions.
- [ ] Compare Python vs spreadsheet on the same inputs.

**Exit gate:** deterministic tests pass; no silent missing values; financial model reconciles with reference workbook.

## Milestone 2 — small interactive website

One workspace with company search, market chart, FSA tab, DCF assumptions/forecasts, valuation and sensitivity, macro context and filings. Default to simple controls and clear source labels. Users should be able to edit each forecast year, reset assumptions and see calculations update without re-fetching market data. Provide explicit empty/error/loading states and responsive layouts. Add Excel download after calculation correctness.

**Exit gate:** local demo works from ticker to valuation and Excel; public synthetic demo only until data permissions and regulatory obligations are resolved.

## Future roadmap — backlog, not commitments

| CFA area | Potential addition | Prerequisite |
|---|---|---|
| FSA | Common-size, DuPont, cash conversion cycle, accruals, accounting quality | Reliable statements |
| FSA / Ind AS | Revenue recognition, leases, inventory, intangibles, tax, contingencies and analytical adjustments | Manual source-tagged notes; later XBRL/PDF extraction |
| Corporate issuers | Capital budgeting, ROIC, reinvestment, capital structure and cost of capital | Validated financial model |
| Equity | FCFE, APV, residual income, DDM, comparables, reverse DCF | Stable FCFF interface |
| Economics | Industry-specific macro scenarios and monetary transmission | Historical macro + company data, release dates |
| Quant | Panel/time-series forecasts, validation, uncertainty, Monte Carlo | Sufficient sample and out-of-sample design |
| Fixed income | Indian G-Secs, yield curve, duration, convexity, term structure | Bond cash flow/yield data |
| Derivatives | Options, futures, Greeks, implied volatility, hedging | Contract specs and suitable market data |
| Portfolio | CAPM, factor exposures, optimisation, VaR | Clean adjusted returns and benchmark series |
| Alternatives / IB | REIT NAV, LBO, M&A, precedent deals, startup models | Additional deal/asset data and assumptions |
| Ethics | Source rights, methodology disclosures, conflicts, research analyst review | Continuous |

## Learning-driven contribution protocol

For each new CFA concept, add a short theory note, explicit formula and assumptions, required source fields, a small tested Python implementation, and a notebook example using Indian data. Add a UI component only if useful. For empirical work specify research question, data frequency, sample, baseline, evaluation and limitations. Do not expand scope merely because a library makes a feature easy.

## Non-negotiable principles

No fabricated data; no guaranteed fair values; no buy/sell calls in initial release; no unexplained assumptions; no hidden accounting adjustments; no unrestricted data redistribution; no committing API keys. Every output must be dated, reproducible and conditional on assumptions. A public source-code release and public live-data product are distinct deliverables. Review SEBI research analyst rules before publishing stock-specific recommendations or price targets.

## Decisions still open

Actual Upstox historical statement depth, final product name, provider choice, final UI stack, hosting, redistribution permissions, applicable regulatory obligations and treatment of terminal ROIC. The roadmap assumes personal/local development first. Record changes in the workspace guide decision log.
