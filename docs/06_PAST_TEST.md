# Test on past dates · 23 December 2026

**Question:** did shares the DCF called cheap go on to do better than shares it called expensive?

**Answer: not reliably.** It had a weak link with later returns in two years and none in the third. A plain low P/E did about as well, and the DCF added nothing dependable to it. Use the DCF to understand what a price assumes, not to choose shares.

## How it was done

- **Companies:** the Nifty 50 and Nifty Next 50 as they stood in April to June 2023, less 21 banks, insurers and other financial companies. That leaves 79, including those that later did badly.
- **Dates:** 30 June 2023, 28 June 2024 and 30 June 2025, each followed for about 12 months, and to 22 December 2026.
- **Only what was known then:** accounts filed with NSE by the date, prices to the date, that month's 10-year bond yield, and Damodaran's risk premium and Indian industry betas from the January before.
- **The site's own DCF code, unchanged.** The measure, the comparison with P/E and the treatment of gaps were set before any return was looked at.
- **209 valuations** out of 237. Left out: groups with a large lending arm, which the site refuses too, and companies with too little history on NSE.

## Did cheap shares do better?

Average return over the next 12 months, dividends included. Each group is a third of the companies.

| From | DCF: cheapest third | Middle | Dearest third | P/E: cheapest third | Middle | Dearest third |
|---|---|---|---|---|---|---|
| June 2023 | +62% | +49% | +44% | +67% | +44% | +44% |
| June 2024 | +3% | +5% | −5% | +1% | +4% | −2% |
| June 2025 | −1% | −1% | +7% | −1% | +6% | −1% |

Rank correlation with the next 12 months. 1 is perfect, 0 is no link.

| Measure | 2023 | 2024 | 2025 | Average | 95% range |
|---|---|---|---|---|---|
| DCF value against price | 0.17 | 0.21 | −0.08 | 0.10 | −0.03 to 0.22 |
| Low P/E, before one-off items | 0.26 | 0.12 | 0.01 | 0.13 | 0.01 to 0.24 |
| Low price to book | 0.44 | 0.11 | 0.06 | 0.20 | 0.08 to 0.30 |

- Shuffling the returns at random gives a DCF result this good about 1 time in 11.
- The DCF and P/E rank companies almost alike (0.78 to 0.86). Beyond P/E, the DCF's link was −0.10, 0.19 and −0.17.
- Holding to December 2026 gives the same picture: 0.11, range −0.06 to 0.28.
- Slowing growth over 20 years, a beta of 1, only companies the DCF "suits", or leaving out the Adani group: averages of 0.08 to 0.13, none clearly above zero.
- Compared only within an industry, the link was 0.10, 0.10 and −0.43.
- The ranges are too narrow. They do not allow for whole industries and years moving together, and 2023-24 was one strong year for cheap state-owned shares. Price to book leading here is not a reason to switch to it.

## Is the level too low?

| Date | Middle DCF against price | Companies valued above their price | Middle return, next 12 months | Middle return to Dec 2026 |
|---|---|---|---|---|
| June 2023 | 0.35 | 12 of 69 | +40% | +52% |
| June 2024 | 0.35 | 6 of 69 | 0% | −2% |
| June 2025 | 0.43 | 10 of 71 | −2% | 0% |

A value of 0.35 of the price did not mean the price was about to fall. The low level is not new either: it was there on all three dates.

## Were the assumptions right?

| Years ahead | Sales growth assumed, a year | Actual | Typical miss | Miss if 10% were used for everyone | EBIT margin assumed | Actual |
|---|---|---|---|---|---|---|
| 1 (206 cases) | 12.4% | 7.5% | 6.3 points | 6.1 | 16.4% | 16.1% |
| 2 (136 cases) | 12.7% | 8.0% | 6.6 points | 6.2 | 16.6% | 16.0% |
| 3 (68 cases) | 13.2% | 7.2% | 7.7 points | 5.8 | 16.2% | 15.5% |

- **Margins held up well.** Typical miss of 2 to 3 points.
- **Past sales growth was a poor guide.** It was too high in 69% of cases and barely ranked companies (0.15, 0.10, 0.00). The averages started around the 2020 lockdowns, and oil and metal prices were high in 2022.
- **So growth that is too cautious does not explain the low values.** Growth was too optimistic, and correcting it would lower them further.
- This is the growth the site used when there were no analyst forecasts, and part of it from year 3 when there are.
- **Corrected later the same day:** part of this overshoot belongs to these three dates. With starts in 2021 and 2022 added, past growth ran only 1 to 2 points too high in the middle case. It was still a poor guide.

## The growth rule was then changed

All tables above use the old rule. Without usable forecasts, sales growth now starts at the average of the company's own past growth (at most 20%) and 10%, and never below long-run growth. 10% is about how fast India's economy has grown before inflation is taken out: 9.6% to 11.7% a year over the last 5 to 15 years ([World Bank](https://data.worldbank.org/indicator/NY.GDP.MKTP.CN?locations=IN)).

The rule was chosen on the 79 companies here, then checked once on a random sample of other NSE companies, mostly smaller. Only filed sales were used, never share prices. Typical miss in points a year, for starts from 2021 to 2025:

| Years ahead | These companies: old | New | Fresh sample: old | New |
|---|---|---|---|---|
| 1 | 6.7 | 7.0 | 11.4 | 10.7 |
| 2 | 6.6 | 5.9 | 9.7 | 8.5 |
| 3 | 6.5 | 5.9 | 8.4 | 7.1 |

- In the fresh sample (93 companies with enough history, 293 starts) the new rule was closer in 58% of cases.
- Most of the gain is in fast growers. Those with past growth over 15% went on to grow 8.0% a year. The old rule assumed 20%, the new one 15%.
- It is no better for companies that had grown under 5% a year.
- 10% for every company did about as well in the fresh sample, so a company's own past adds little.
- With the new rule the test on returns is unchanged: average link 0.09, range −0.03 to 0.21. The middle DCF is 0.34, 0.34 and 0.39 of the price.

## What this cannot show

- **The live DCF uses analyst forecasts.** Old ones are not available free, so this tests the DCF without them. It may do better or worse with them.
- **Only the DCF was tested.** Comparables, sum of the parts and the headline need old data on peers.
- Three years of large companies is a short test. It rules out a strong signal, not a small one.
- Betas average the company's own and its industry's. Old peer figures were not collected.
- Industry labels and the table that turns interest cover into a borrowing rate are today's.
- NSE's list lacks one year of accounts for some companies, such as Reliance's for March 2022. In 12 valuations growth was worked out from the years either side.

## Traps handled

- Accounts corrected after a date were not used for it.
- Yahoo rewrites old prices for some demergers: Siemens in 2024 showed 41% below what it traded at. Value was therefore compared with NSE's own closing price and the share count filed at the time.
- Shares received in the Tata Motors, Vedanta and Hindustan Unilever demergers were added to the returns.
- ITC's 2025 profit includes a one-off gain on its hotels, so P/E uses profit before one-off items.

Every valuation is in `06_PAST_TEST.csv`, with the old growth rule. That file holds collected prices, so it is not published.

## Sources

NSE filings and daily price files · Yahoo Finance · [Nifty 50](https://en.wikipedia.org/wiki/NIFTY_50) and [Nifty Next 50](https://en.wikipedia.org/wiki/NIFTY_Next_50) pages as of mid-2023 · [Bond yields, FRED](https://fred.stlouisfed.org/series/INDIRLTLT01STM) · [Damodaran's archive](https://pages.stern.nyu.edu/~adamodar/New_Home_Page/dataarchived.html) · Demerger terms: [Vedanta](https://moneylife.in/article/vedanta-sets-01-may-2026-as-demerger-record-date-shareholders-to-receive-11-shares-in-four-new-entities/80266.html), [Tata Motors](https://www.businesstoday.in/markets/stocks/story/tata-motors-demerger-on-oct-14-key-dates-share-split-ratio-and-what-investors-must-know-497854-2025-10-12), [Hindustan Unilever](https://www.angelone.in/news/stocks/hindustan-unilever-to-allot-kwality-wall-s-shares-in-1-1-ratio-record-date-december-5-2025)
