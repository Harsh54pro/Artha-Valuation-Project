# Artha

A research site that runs on your own computer and values companies listed on India's National Stock Exchange. Type a ticker. It collects the company's filings, prices and peers, then values it in four ways and shows where they disagree.

![The Valuation summary tab, showing four methods against the share price](docs/summary.png)

*The company in this picture is invented.*

I am building it alongside my CFA studies. **It is a learning project, not investment advice.** It makes no buy or sell calls.

## What it does

- **Four valuations:** discounted cash flow, residual income, comparable companies and sum of the parts. A summary says which of them suit the company and how far apart they are.
- **Assumptions you can change:** growth, margins, beta, cost of capital, peers and multiples. Each starting figure says where it came from.
- **An Excel model:** one button downloads a workbook with live formulas, charts, sensitivity tables and the source data.
- **Company data:** statements from NSE filings, notes from annual reports, segments, ownership, announcements, peers and news.
- **Checks:** filed figures are compared with Yahoo Finance and differences are shown. A missing figure is shown as missing, never as zero.

## Run it

You need Python 3.13. Node.js is only needed for the tests.

```
git clone https://github.com/Harsh54pro/Artha-Valuation-Project.git
cd Artha-Valuation-Project
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python serve.py
```

On Mac or Linux, use `source .venv/bin/activate` for the fourth line.

Open <http://127.0.0.1:8741/company> and search for a company. The first start checks its data sources, and the first company also waits a few minutes for industry averages. Both happen once. Collecting a company needs an internet connection. The site can only be opened from your own computer.

The first page, at `/`, is an older study of one company, Persistent Systems. Most of its tabs need saved data that is not published, so start from `/company`.

## How far to trust it

I tested the discounted cash flow on past dates: 79 large companies, valued as of June 2023, 2024 and 2025 using only what was known then. **It did not reliably pick shares that went on to do better**, and it did no better than a plain low price-to-earnings ratio. The method and results are in [06_PAST_TEST.md](06_PAST_TEST.md).

It is more useful for seeing what a share price assumes than for choosing shares. Banks, finance companies and insurers are valued with fewer methods, because their filings use a different form.

## Data

No collected company data is in this repository. The site fetches it for you and keeps it in a `.local` folder on your computer. It comes from NSE, Yahoo Finance (through [yfinance](https://github.com/ranaroussi/yfinance)), the Reserve Bank of India, news feeds and [Aswath Damodaran's data pages](https://pages.stern.nyu.edu/~adamodar/).

Each source has its own terms. Read them before you use, share or publish what you collect. This project is not connected with any of these sources.

The few CSV files here hold figures typed in from published reports by Persistent Systems and Coforge, with links to them. The Excel tests use invented companies from `made_up.py`.

## Tests

```
python -m pytest -q
```

The page's own calculations are tested with Node, one file at a time, for example `node test_dcf.js`.

## Where things are

| File | What it holds |
|---|---|
| `serve.py`, `company.py` | The local server, and the collection of a company's data |
| `nse.py`, `nse_xbrl.py`, `notes.py`, `news.py`, `industry.py` | Readers for filings, report notes, news and industry averages |
| `capital`, `dcf`, `residual`, `parts` (`.py` and `.js`) | Python prepares the inputs. JavaScript does the valuation on the page |
| `comparables.js`, `summary.js` | Comparable companies, and the summary of all methods |
| `workbook*.py` | The Excel model |
| [DATA_DICTIONARY.md](DATA_DICTIONARY.md) | What each figure means and how it is worked out |
| [04_VALUATION_METHODS_AND_DATA.md](04_VALUATION_METHODS_AND_DATA.md) | What each method needs, and its limits |
| [00_START_HERE_AGENT_HANDOFF.md](00_START_HERE_AGENT_HANDOFF.md) | Working notes for whoever continues the project, person or AI |

The working notes mention a few files that are not published, because they hold collected data or other people's work.

## Licence

[MIT](LICENSE). It covers this project's code and writing. It does not cover data you collect with it, which stays under each source's own terms.
