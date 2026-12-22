# Artha | Handoff for the next developer and AI agent

**22 December 2026 · Milestone 0 — Financial data ingestion · India only**

> Start with one company, one fiscal year and two primary sources. Extract Persistent Systems’ FY2026 consolidated statements from the NSE filing, reconcile them with the signed company PDF and prove that reopening the dashboard makes no upstream requests. Preserve the working interface and the existing six-year history.

## 1. What the owner wants

Artha is a local, open-source research project for long-term valuation of Indian companies. The owner is learning alongside CFA studies and wants traceable calculations. The first subject is Persistent Systems Limited, NSE symbol `PERSISTENT`, Yahoo symbol `PERSISTENT.NS`, ISIN `INE262H01021`. Its fiscal year ends on 31 March.

**Current priority is detailed financial data extraction.** The dashboard has selected rows from three statements. The owner wants the detail available in company filings, including notes, without downloading or parsing documents on every visit. A dated, completed trading-day close is sufficient. No intraday feeds, trading functionality, DCF, new valuation models or Damodaran numerical imports in this phase. Keep existing screens working. Do not publish data or deploy the site.

Read these files from the project root before making changes.

1. [01_DATA_SOURCES.md](01_DATA_SOURCES.md) lists providers, access constraints and reference material.
2. [02_PROJECT_GOALS.md](02_PROJECT_GOALS.md) gives the long-term roadmap.
3. [03_WORKSPACE_GUIDE.md](03_WORKSPACE_GUIDE.md) contains conventions and the decision log.
4. [DATA_DICTIONARY.md](DATA_DICTIONARY.md) explains units, corrections, sources and known discrepancies.

Earlier notes describe proposals and earlier snapshots. The owner’s latest direction above supersedes suggestions to prioritize market feeds, technical indicators or industry workbook imports. The existing local dashboard was explicitly requested.

## 2. Transfer and start safely

Use relative paths on the new machine. This folder was not a Git repository at handoff. **This Markdown file is a guide. It does not contain the application.** Transfer the permitted project files listed below separately. Preserve the original copies before changing any inputs.

**Folders:** Python is in `artha/`, pages and JavaScript in `web/`, typed-in figures in `data/`, tests in `tests/`, guides in `docs/`, and the public demo with its invented companies in `demo/`. `serve.py` in the main folder only starts the site.

| Files | Purpose |
|---|---|
| `demo/build.py`, `demo/demo.js`, `demo/made_up.py`, `.github/workflows/site.yml` | The public demo on GitHub Pages. Each push to main runs the tests, then rebuilds and publishes it |
| `serve.py`, `market.html`, `valuation.js`, `index.html` | Local HTTP server, main dashboard, peer and news logic, original audit interface |
| `audit.py`, `research.py`, `requirements.txt` | Ingestion probes, normalization, reconciliation, presentation data and Python dependencies |
| `filings.csv`, `statement_detail.csv`, `release_snapshot.csv` | Local issuer inputs. Review transfer rights. All three are needed for the current full issuer view |
| `company.py`, `company.html`, `company.js`, `test_company.py` | Any NSE company: collects statements, filings, prices, ownership and peers for a ticker. Open `/company` |
| `04_VALUATION_METHODS_AND_DATA.md` | What each valuation model needs, what the site has, gaps and modelling rules. Read before building any valuation |
| `05_STAGE2_VALIDATION.md` | Stage 2 check of the valuations against other sites for ten companies: results, errors found and the order to fix them. Not published: it quotes other sites' values |
| `workbook.py`, `workbook_pages.py`, `workbook_calc.py`, `workbook_trace.py`, `test_workbook.py`, `test_state.js`, `made_up.py` | The Excel valuation model behind the Download Excel button. It mirrors the page's rules, so change both together |
| `motion.js`, `motion.css` | Movement on the three pages. Optional: nothing depends on it |
| `summary.js`, `test_summary.js` | How well each valuation method suits a company and what they say together, on the Summary tab |
| `residual.py`, `residual.js`, `test_residual.py`, `test_residual.js` | Book value, owners' profit and the residual income value, on the Residual tab. Covers banks |
| `parts.py`, `parts.js`, `test_parts.py`, `test_parts.js` | The businesses inside a group and what they are worth apart, on the Parts tab |
| `comparables.js`, `test_comparables.js` | Peer multiples and the value per share they imply, on the Comparables tab |
| `dcf.py`, `dcf.js`, `test_dcf.py`, `test_dcf.js` | Free cash flow history from filings, ten-year projection and value per share, on the DCF tab |
| `capital.py`, `capital.js`, `test_capital.py`, `test_capital.js` | Beta against the Nifty, RBI bond yield, borrowing margin and cost of capital, on the Valuation inputs tab |
| `industry.py`, `test_industry.py` | Damodaran's industry averages and India country risk, matched to any NSE company |
| `news.py`, `test_news.py` | Announcements and headlines for any NSE company, with a word-rule tone label |
| `notes.py`, `test_notes.py` | Reads debt, lease, receivable, fixed asset and other notes from an annual report PDF |
| `nse.py`, `nse_xbrl.py`, `nse.js`, `test_nse.py`, `test_nse_xbrl.py` | Reads, checks and stores NSE results filings |
| `coforge_signed.csv` | Figures transcribed from Coforge's signed reports, used only to check its NSE filings. Review transfer rights |
| `01_data_exploration.ipynb`, `test_audit.py`, `test_research.py`, `test_peers.js`, `test_valuation.js` | Exploration and regression checks |
| `.gitignore` and the Markdown guides | Privacy exclusions, evidence and operating instructions |

The existing workbook and two research-challenge PDFs are reference materials outside the runtime. Never transfer credentials, cookies, logs or the entire `.local` directory. Public access does not establish permission to redistribute a dataset. Keep proprietary data out of Git. Use synthetic test fixtures for public releases.

### Reproduce locally

Tested with Python 3.13.5 and Node.js 24.12.0. From the new project root in PowerShell, use an isolated environment if needed. Node runs the JavaScript tests without npm packages.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
node tests/test_peers.js
node tests/test_valuation.js
python serve.py
```

Open [Financials](http://127.0.0.1:8741/#financials), [Peers](http://127.0.0.1:8741/#peers) or [Data Explorer](http://127.0.0.1:8741/audit-view). Use the numeric loopback address because the server checks the Host header. Stop with Ctrl+C. Jupyter and an IPython kernel are optional extras. Leave `LIVE = False` in the notebook for offline work.

**First-run behavior:** If `.local/audit.json` is absent, the current server attempts external probes before listening. For a fully offline first start, run the following from the root **before** starting the server. It creates the initial audit only if missing.

```powershell
@'
import json
from audit import CACHE, run, records, reconcile, now
path = CACHE / "audit.json"
if not path.exists():
    data, log = run(False)
    report = dict(asof=now(), data=records(data), log=records(log),
                  checks=records(reconcile(data)))
    with path.open("x", encoding="utf8") as out:
        json.dump(report, out, allow_nan=False)
'@ | python -
```

The private `.local/market.json` contains 19 dated web tables. It is excluded from Git and **cannot be rebuilt by either refresh button**. A new machine without it can still use Financials, Peers, Benchmarks and News. The Summary may show a missing-snapshot notice. Verified that the Python payload still produces income, quarterly highlights, balance sheet and cash flow without that file. The vendor comparison is empty in this mode. Use the issuer tables as the starting point.

## 3. What exists today

- **Issuer statements.** FY2021–FY2026 consolidated annual data. Eight income rows per year, selected balance sheet and cash flow fields, and separate billed and unbilled receivables for FY2025–26. The three source reports each supply a comparative year. Selected figures were transcribed manually. The release snapshot contains eight annual and twelve quarterly observations across March, June and September 2026. Quarter-specific missing fields remain null.
- **Two data paths.** `audit.run(False)` returns 68 income and release observations with coverage logs. `research.issuer()` separately reads balance sheet and cash flow detail. `research.payload()` assembles the dashboard. The audit row count does not include all statement detail. The six-year layout, column boundaries and PDF page lists are partly hardcoded. Check them before adding fields or periods.
- **External data.** Saved Yahoo extracts cover statistics, analyst expectations and selected statements. Prices cover just 17 sessions from mixed providers. The saved close of ₹6,330 on 21 December 2026 is historical. Earlier Python probes failed or returned empty results. Upstox was skipped because no `UPSTOX_ANALYTICS_TOKEN` was configured. Keep any future token in the local server environment. Do not ask for it in chat. Neither provider has been selected as the authoritative source.
- **Peers.** The [AMFI June 2026 list](https://portal.amfiindia.com/spages/AverageMarketCapitalization30Jun2026.pdf) puts Persistent at rank 129. Match the classification available at the valuation date, business, reporting period and currency. Large-cap ranks 1–100, mid-cap 101–250, small-cap 251 onward. Exclude unknown ranks. Default peers are Coforge and Mphasis. LTTS is optional for engineering R&D. TCS and Infosys are excluded. Coforge’s reported growth includes Encora. The six-company membership extract is curated, not a full universe.
- **Other features.** News uses four selected events and local English keyword rules. No automated news ingestion or forecast changes. Benchmarks show four historical ratios and 13 reference workbook links. No Damodaran numerical inputs are active.

## 4. First implementation task

Use these primary sources to develop one vertical slice of the ingestion pipeline.

| Source | What to establish |
|---|---|
| [NSE FY2026 consolidated integrated filing](https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_151940_21042026191318_iXBRL_WEB.html) | Identity, consolidated basis, dates, units and statement facts. This URL is a rendered filing. Inspect the actual markup before assuming an XBRL instance is available |
| [FY2026 signed consolidated statements](https://www.persistent.com/wp-content/uploads/2026/04/Consolidated-Financial-Statements-FY2025-26.pdf) | Balance sheet on PDF page 12, income statement on 13, cash flows starting on 14, then detailed notes. Follow note 12 for receivables |
| [Issuer annual report archive](https://www.persistent.com/investors/financial-results-and-reports/annual-reports/) | Discover additional periods and verify report versions |
| [FY2024 original](https://www.persistent.com/wp-content/uploads/2024/04/Audited-Consolidated-Financial-Statements-for-the-quarter-and-year-ended-March-31-2024.pdf) and [FY2025 comparative](https://www.persistent.com/wp-content/uploads/2025/04/Consolidated-and-Standalone-Financial-Statements-FY2024-25.pdf) | Reproduce and preserve conflicting FY2024 figures |

1. **Inventory the documents.** Start with FY2026. Record ISIN, source URL, reporting basis, period, publication date when known, retrieval time, units, file hash and parser version. Save permitted originals privately. If automated access fails, accept a manually downloaded file through the same importer. Respect source terms and access controls.
2. **Parse once.** Prefer actual XBRL facts and contexts when available. Otherwise parse the structured exchange tables with a source-specific adapter. Use native PDF text and tables for missing detail. Reserve OCR for scanned pages. Keep extraction outside page requests. Arelle, PyMuPDF, pdfplumber, DuckDB and Parquet are candidates. No production parser or persistent financial database has been implemented.
3. **Normalize without losing evidence.** Preserve source labels, hierarchy, parent totals, raw values, scale, INR values, instant versus duration, standalone versus consolidated, quarter versus cumulative periods, filing version, page or fact identifier, and reported versus calculated status. Keep unknowns null. Separate vendor estimates from reported facts. Make unmapped rows reviewable.
4. **Validate before publishing locally.** Check balance sheet equality, profit less tax, cash movements including FX and acquisitions, and child-to-parent sums. Keep capex as positive outflow in the normalized field. Preserve raw signs. Flag failed checks without overwriting the last validated dataset.
5. **Cache and serve.** A repeat import of the same document and parser version must produce no duplicates or extra parsing. Keep revised filings as distinct versions. Serve stored facts on page load. Refresh only new or changed documents on demand. Avoid hidden startup probes. Preserve the existing dashboard response shape while introducing expandable rows, units and links to source evidence.
6. **Expand only after the first slice passes.** Backfill FY2021–FY2025, measure missing fields by year, then repeat for Coforge and Mphasis. Extend notes to debt, leases, PPE, intangible assets, receivable ageing, segments, taxes and contingencies as supported.

### Acceptance checks for the next agent

| Test | Expected evidence |
|---|---|
| Unit reconciliation | FY2026 current receivables of 333,438.70 lakh from NSE equal 33,343.87 million in the PDF and ₹3,334.387 crore on screen |
| Component integrity | Billed 21,331.89 million plus unbilled 12,011.98 million equals that total. Never add the children to the total again. FY2021–24 uncollected splits stay null |
| Known prior corrections | FY2021 and FY2022 consolidated PAT remain 4,506.77 and 6,903.86 million INR. Arithmetic identities alone missed earlier transcription errors |
| Version integrity | FY2024 operating cash flow was ₹1,221.307 crore in the original and ₹1,302.109 crore in the later comparative. Preserve both. The current dashboard uses the original. Five of 32 existing vendor comparisons differ, all in FY2024 |
| Resilience | Reimport twice, disconnect the network, restart, open all three statements and confirm no upstream requests or duplicated facts. Test malformed input, missing units, revisions and mismatched periods |
| Completeness | Report source rows, mapped rows, excluded headings, unresolved facts and failed validations by statement. Do not claim full extraction from matching totals alone |

## 5. Handoff baseline and reporting

At handoff, all **17 Python tests**, the peer checks and **14 news cases** passed in the original workspace. One Python test skips when the private market snapshot is unavailable. Live provider availability and full automated extraction remain unverified. The original folder is a working local prototype.

At the end of each session, update the decision log and dictionary. Record exact commands, source dates, coverage, changes, unresolved conflicts and the next smallest task. Tell the owner what ran successfully and what was only proposed. Keep the original source data recoverable.
