# Artha

**[Try the live demo →](https://harsh54pro.github.io/Artha-Valuation-Project/)** &nbsp; Nothing to install.

**[Learn how it works in the wiki →](https://github.com/Harsh54pro/Artha-Valuation-Project/wiki)** &nbsp; Valuation and corporate finance in plain English, with a [glossary](https://github.com/Harsh54pro/Artha-Valuation-Project/wiki/Glossary).

Artha values a company in four ways and shows where they disagree. Change any assumption and every figure follows. The full version works with any company listed on India's National Stock Exchange.

[![Four valuation methods compared with the share price](docs/summary.png)](https://harsh54pro.github.io/Artha-Valuation-Project/)

I am building it alongside my CFA studies. It is a learning project, **not investment advice**, and it makes no buy or sell calls.

## What it does

- **Four valuations:** discounted cash flow, residual income, comparable companies and sum of the parts. A summary says which of them suit the company.
- **Assumptions you can change:** growth, margins, beta, cost of capital, peers and multiples. Each starting figure says where it came from.
- **An Excel model:** a workbook with live formulas, charts, sensitivity tables and the source data.
- **Honest gaps:** a missing figure is shown as missing, never as zero, and differences between sources are shown.

## Demo and full version

| | [Live demo](https://harsh54pro.github.io/Artha-Valuation-Project/) | On your computer |
|---|---|---|
| Companies | ITC, plus four invented ones | Any on NSE |
| Valuations and assumptions | All of them | All of them |
| Excel model | Starting figures only | Includes your changes |
| Filings and prices | A saved copy of 22 December 2026 | Collected live |
| News and Yahoo's statements | Left out | Collected live |

ITC is in the demo to show what a real company looks like. Its valuation is the same as in the full version on that date. Only the figures the valuation needs are included, because the data belongs to NSE, Yahoo Finance and others, and their terms limit republishing it.

## Run it with real companies

You need Python 3.13.

```
git clone https://github.com/Harsh54pro/Artha-Valuation-Project.git
cd Artha-Valuation-Project
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python serve.py
```

On Mac or Linux, use `source .venv/bin/activate` for the fourth line.

Open <http://127.0.0.1:8741/company> and search for a company. The first one waits a few minutes for industry averages, which are downloaded once. The first page, at `/`, is an older study of one company, and most of its tabs need saved data that is not published.

## How far to trust it

I tested the discounted cash flow on past dates: 79 large companies, valued as of June 2023, 2024 and 2025 using only what was known then. **It did not reliably pick shares that went on to do better**, and it did no better than a plain low price-to-earnings ratio. See [the method and results](docs/06_PAST_TEST.md).

It is more useful for seeing what a share price assumes than for choosing shares.

## What is in each folder

| Folder | What it holds |
|---|---|
| [`artha`](artha) | Python: collects the data, prepares the inputs and builds the Excel model |
| [`web`](web) | The pages, and the valuation models in JavaScript |
| [`demo`](demo) | The saved copy of ITC, the invented companies, and the script that builds the live demo |
| [`tests`](tests) | Tests for all of it. They run on every change |
| [`data`](data) | Figures typed in from published reports by Persistent Systems and Coforge |
| [`docs`](docs) | [What each figure means](docs/DATA_DICTIONARY.md), [the valuation methods](docs/04_VALUATION_METHODS_AND_DATA.md) and working notes |

To run the tests: `python -m pytest -q`, and with Node.js, for example, `node tests/test_dcf.js`. To build the demo: `python -m demo.build`.

## Data and licence

The code and writing are under the [MIT licence](LICENSE). It does not cover data you collect with it, or the saved figures in `demo/ITC.json`. Those come from NSE, Yahoo Finance (through [yfinance](https://github.com/ranaroussi/yfinance)), the Reserve Bank of India, news feeds and [Aswath Damodaran](https://pages.stern.nyu.edu/~adamodar/), each with its own terms. This project is not connected with any of them.
