# Valuation methods and data check

Written 23 December 2026, before any valuation is built. It records what each model needs, whether the site has it, and rules to follow. Methods are in our own words.

## What was studied

| Source | Read | Use |
|---|---|---|
| Rosenbaum and Pearl, *Investment Banking*, 3rd ed. (owner's copy, not published) | DCF chapter: method in full, worked example in part. Comparable companies: input list and share count. Precedent deals, LBO and merger chapters: input lists only. IPO chapters not read | Structure of DCF, comps, deals, LBO |
| Owner's templates in the same folder | Rosenbaum DCF, residual earnings, Damodaran stable and two-stage FCFF, stable FCFE, choosing a model, synergy, APV, Talbros comps. LBO and comps workbooks: sheet names only | The layouts the owner already works with |
| Damodaran | Current data page, class list, slides for sessions 3–6, 8, 9 and 11 (openings read), model list | Discount rate, growth, terminal value, choice of model |
| ExInFM free spreadsheets | The list | Mostly links to Damodaran's older models and general templates. No company data |

`pc/datacurrent.html` is Damodaran's January 2024 page. The site already uses his January 2026 tables and July 2026 country risk.

## Is the data enough?

Tested on 23 December 2026 with ITC, UltraTech, Dixon, 20 Microns, Infosys, Havells, Laurus Labs and Talbros.

| Model | Verdict | Missing |
|---|---|---|
| FCFF DCF | Enough | Nothing essential, since the inputs below were added |
| FCFE DCF, dividend discount | Same | Same |
| Residual income | Same | Same |
| Trading comparables | Enough for current multiples | Peers' forward multiples. Peer figures are Yahoo's, not filed |
| Sum of the parts | Only where segments are filed (4 of 8) | Peers for each segment |
| Precedent transactions | Not enough | Deal value, stake, premium. No free structured source found. The owner enters deals |
| LBO, merger | Company side is enough | Deal price, financing, synergies. These are assumptions, not data |
| Banks, finance companies, insurers | Not enough | NSE lender forms. Use dividend, excess return or residual income models, never FCFF |

### Inputs found

- Income statement 7–9 years, cash flow 6 years, balance sheet 4 years, 29–34 quarters. Balance sheet history limits working capital changes to three years.
- Filed share count (paid-up capital ÷ face value) was within 0.7% of Yahoo for all eight.
- Investing cash flow lines add up to the filed total for all eight. Purchases of intangibles are inside the fixed asset line. Capex equals Yahoo's for the seven that Yahoo reports in rupees.
- Free cash flow built from the filings has the same general size and direction as operating cash flow less capex. The gaps are interest, other income, cash tax and working capital detail.

### Gaps, in order

1. **Beta: added.** Yahoo's is unusable for Indian shares (ITC −0.10, Dixon −0.05, Infosys 0.02). `capital.py` measures it on NSE prices against NSE's Nifty history. First results: ITC 0.92, Dixon 1.16, Infosys 0.69. One company's beta is still a rough figure, so peers and Damodaran's industry are shown beside it.
2. **Rupee risk-free rate: added.** RBI's home page: 7.26% on 21 December 2026 (6.94% GS 2036).
3. **Analyst estimates: added** from Yahoo. Six of eight had them. Small companies need history and industry growth.
4. **Lease debt.** NSE's main balance sheet often has no lease line (missing for 4 of 8). It is in the annual report notes, which gave a table for all eight, but not all are confirmed and the Talbros one was not usable.
5. **Cost of debt: added.** Bond yield plus Damodaran's spread for the rating that interest cover implies. Interest ÷ debt is not used: it gave Dixon 41% and Talbros 17%, because finance costs include charges on supplier credit and bank fees.
6. **Employee options.** Diluted share counts are filed or in the notes. Exercise prices are not read, so the treasury stock method cannot be run in full.

## Built so far

- **FCFF DCF:** 23 December 2026. Method and defaults are in DATA_DICTIONARY.md.
- **Comparable companies:** 23 December 2026. Method and defaults are in DATA_DICTIONARY.md.
- **Sum of the parts:** 23 December 2026. Method and limits are in DATA_DICTIONARY.md.
- **Residual income:** 23 December 2026. Also covers banks, finance companies and insurers. Method and limits are in DATA_DICTIONARY.md.
- **Valuation summary:** 23 December 2026. Combines the four methods. Rules are in DATA_DICTIONARY.md.
- Not built: dividend discount, LBO, merger.

## Rules for the model

- **Currency.** Rupee cash flows need a rupee rate. Never mix with Damodaran's dollar cost of capital.
- **Do not count country risk twice.** Either 10-year yield 7.26% less India's default spread 1.75% = 5.51% with his India equity premium of 6.9%, or a stated alternative. Not the full yield plus a premium that already includes country risk without saying so.
- **Terminal growth** must not exceed the risk-free rate used. Show how much of the value is terminal value, the implied exit multiple, and the reinvestment that growth needs (growth ÷ return on capital).
- **EBIT** excludes other income and exceptional items. If so, add cash and investments separately.
- **From enterprise to equity value:** subtract borrowings, lease debt and minority interest. Add cash, bank balances, current investments, and associates. If leases are debt, add their depreciation and interest treatment consistently.
- **NSE has two `Total Trade payable` rows,** non-current and current. Take the current one. Taking the first gave Dixon a false FY2025 free cash flow of −₹6,720 crore. Select rows by section, not by label alone.
- **Acquisitions and demergers** distort growth and working capital, as at UltraTech, Dixon and ITC. Flag years with acquisition cash flows.
- **Missing is never zero.** A model with a missing required input should say so and stop.
- **Assumptions** are entered or accepted by the reader, shown beside history and industry, and tested with sensitivity tables. Output is a range and is not investment advice.
- **Yahoo in US dollars** (Infosys): use the filing for amounts.

## Templates: check before reuse

- `rosenbaum_dcf_analysis_template.xlsx`, sheet DCF, E60:I60: "COGS (% sales)" divides gross profit by sales. It should use row 9, not row 10. The projections use their own assumptions, so only the historical percentages are wrong, but copying them forward would be.
- `Residual-Earnings-Valuation-Safal-Niveshak.xlsx`: 12% is typed inside the formulas, so changing the required return in one cell does not change the whole sheet.
