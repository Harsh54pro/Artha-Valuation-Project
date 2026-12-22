"""Invented companies for the public demo and the Excel tests, so that no collected data has to be published. Every name and number here is made up.
The site's own code turns these raw tables into the inputs of each method, exactly as it does for a real company."""
from datetime import date, timedelta
from math import exp, sin
from random import Random
from unittest.mock import patch
from artha import capital, dcf, industry, parts, residual

CR = 10**7
YEARS = ['2026-03-31', '2025-03-31', '2024-03-31', '2023-03-31', '2022-03-31']
QUARTERS = ['2026-09-30', '2026-06-30', '2026-03-31', '2025-12-31', '2025-09-30', '2025-06-30', '2025-03-31', '2024-12-31']
SHEETS = ['2026-09-30', '2026-03-31', '2025-09-30', '2025-03-31']
LAST = date(2026, 12, 22)
SALES = [10000, 8900, 8000, 7100, 6200]
QUARTER_SALES = [2950, 2800, 2700, 2500, 2450, 2350, 2400, 2200]
SOURCE = 'https://github.com/Harsh54pro/Artha-Valuation-Project/blob/main/demo/made_up.py'
# Shares of sales. parts: name, share of sales, profit on sales. dear: how highly the peers are priced.
PLAIN = dict(size=1., profit=.125, finance=.005, worn=.03, plant=.24, debt=.03, capex=.045, dear=1., parts=[('Cables', .5, .12), ('Switchgears', .3, .2), ('Others', .2, .05)], kind='Electrical Equipment & Parts', own='Electrical Equipment', seed=2, about='It makes cables and switches.')
BANK = dict(PLAIN, kind='Banks', own='Bank (Money Center)', seed=3, about='It lends to people and small businesses.')
SOFTWARE = dict(PLAIN, size=.6, profit=.24, finance=.002, worn=.02, plant=.1, debt=.005, capex=.018, dear=.9, parts=[('Software services', .8, .24), ('Software products', .2, .27)], kind='Software - Application', own='Software (System & Application)', seed=7, about='It writes and runs software for other companies.')
CEMENT = dict(PLAIN, size=1.4, profit=.13, finance=.02, worn=.07, plant=.75, debt=.24, capex=.085, dear=.95, parts=[('Cement', .85, .155), ('Ready Mix Concrete', .15, .125)], kind='Building Materials', own='Construction Supplies', seed=11, about='It makes cement, which needs large plants and more debt.')


def table(title, ends, rows):
    """rows: (label, level, role, [values in crore]). A heading has no values."""
    return dict(title=title, cols=[dict(end=e, doc=i+1, source=SOURCE) for i, e in enumerate(ends)],
        rows=[dict(label=n, level=l, role=r, unit='INR actuals', values=[None if x is None else float(x) if n.startswith(('Face', 'Basic', 'Diluted')) else round(x*CR, 2) for x in v] if v else [None]*len(ends)) for n, l, r, v in rows])


def line(name, values, level=1, role='line'): return name, level, role, values
def head(name, level=0): return name, level, 'heading', None


def income(ends, sales, k):
    of = lambda share: [s*share for s in sales]
    before = of(k['profit'])
    tax, count = [x*.25 for x in before], 100  # crore shares of ₹1
    net = [a-b for a, b in zip(before, tax)]
    each = [x/count for x in net]
    return table('Profit and loss', ends, [head('Income'), line('Revenue from operations', sales), line('Other income', of(.01)), line('Total income', of(1.01), 1, 'total'), head('Expenses'),
        line('Cost of materials consumed', of(1.01-k['profit']-.09-k['finance']-k['worn']-.14)), line('Employee benefit expense', of(.09)), line('Finance costs', of(k['finance'])), line('Depreciation, depletion and amortisation expense', of(k['worn'])), line('Total other expenses', of(.14)), line('Total expenses', of(1.01-k['profit']), 1, 'total'),
        line('Total profit before exceptional items and tax', before), line('Exceptional items', [0]*len(ends)), line('Total profit before tax', before), line('Current tax', [x*.9 for x in tax], 2), line('Deferred tax', [x*.1 for x in tax], 2), line('Total tax expenses', tax),
        line('Net Profit Loss for the period from continuing operations', net), line('Total profit (loss) for period', net), line('Profit or loss, attributable to owners of parent', net), line('Total profit or loss, attributable to non-controlling interests', [0]*len(ends)),
        line('Paid-up equity share capital', [count]*len(ends)), line('Face value of equity share capital', [1]*len(ends)), line('Basic earnings (loss) per share from continuing operations', each),
        line('Basic earnings (loss) per share from continuing and discontinued operations', each), line('Diluted earnings (loss) per share from continuing and discontinued operations', [x/1.002 for x in each])])


def balance(ends, sales, k):
    of = lambda share: [s*share for s in sales]
    whole, debt = .44+k['plant'], k['debt']
    equity, owed = of(whole-.2-debt), of(.2+debt)
    return table('Balance sheet', ends, [head('Assets'), head('Non-current assets', 1), line('Property, plant and equipment', of(k['plant']), 2), line('Goodwill', of(.02), 2), line('Other intangible assets', of(.02), 2), line('Non-current investments', of(.01), 2), line('Total non-current assets', of(.05+k['plant']), 2, 'total'),
        head('Current assets', 1), line('Inventories', of(.16), 2), line('Current investments', of(.02), 2), line('Trade receivables, current', of(.1), 2), line('Cash and cash equivalents', of(.06), 2), line('Bank balance other than cash and cash equivalents', of(.03), 2), line('Total of other current assets', of(.02), 2), line('Total current assets', of(.39), 2, 'total'), line('Total assets', of(whole), 1, 'total'),
        head('Equity and liabilities'), head('Equity', 1), line('Equity share capital', [100]*len(ends), 2), line('Other equity', [e-100 for e in equity], 2), line('Total equity attributable to owners of parent', equity, 2, 'total'), line('Non controlling interest', [0]*len(ends), 2), line('Total equity', equity, 2, 'total'),
        head('Liabilities', 1), head('Non-current liabilities', 1), line('Borrowings, non-current', of(debt*2/3), 2), line('Lease liabilities', of(.01), 2), line('Provisions, non-current', of(.005), 2), line('Total non-current liabilities', of(.015+debt*2/3), 2, 'total'),
        head('Current liabilities', 1), line('Borrowings, current', of(debt/3), 2), line('Total Trade payable', of(.13), 2, 'total'), line('Total of other current liabilities', of(.045), 2), line('Provisions, current', of(.01), 2), line('Total current liabilities', of(.185+debt/3), 2, 'total'), line('Total liabilities', owed, 1, 'total'), line('Total equity and liabilites', of(whole), 1, 'total')])


def cash(ends, sales, k):
    of = lambda share: [s*share for s in sales]
    return table('Cash flow', ends, [head('Statement of cash flows'), line('Profit before tax', of(k['profit'])), line('Adjustments for depreciation and amortisation expense', of(k['worn'])), line('Income taxes paid (refund)', of(k['profit']*.25)), line('Net cash flows from (used in) operating activities', of(k['profit']*.75+k['worn']-.009), 1, 'total'),
        line('Purchase of property, plant and equipment', of(k['capex'])), line('Proceeds from sales of property, plant and equipment', of(.001)), line('Purchase of intangible assets', of(.002)), line('Net cash flows from (used in) investing activities', of(-k['capex']-.005), 1, 'total'),
        line('Payments of lease liabilities', of(.004)), line('Dividends paid', of(.03)), line('Net cash flows from (used in) financing activities', of(-.04), 1, 'total')])


def segments(ends, sales, k):
    PARTS = k['parts']
    n = len(ends); each = lambda f: [line(name, [s*f(share, margin) for s in sales], 2) for name, share, margin in PARTS]
    whole = lambda f: [s*sum(f(share, margin) for _, share, margin in PARTS) for s in sales]
    result, profit = whole(lambda a, m: a*m), [s*k['profit'] for s in sales]
    interest = [s*k['finance'] for s in sales]
    assets, owed = whole(lambda a, m: a*.45), whole(lambda a, m: a*.15)
    return table('Segments', ends, [head('Segment Revenue (Income)'), *each(lambda a, m: a), line('Total Segment Revenue', sales, 2, 'total'), line('Revenue from operations', sales, 2),
        head('Segment Result'), *each(lambda a, m: a*m), line('Total Profit before tax', result, 2, 'total'), line('i. Finance cost', interest, 2), line('ii. Other Unallocable Expenditure net off Unallocable income', [r-i-p for r, i, p in zip(result, interest, profit)], 2), line('Profit before tax', profit, 2),
        head('Segment Asset', 1), *each(lambda a, m: a*.45), line('Total Segment Asset', assets, 1, 'total'), line('Un-allocable Assets', [s*.1 for s in sales]), line('Net Segment Asset', [a+s*.1 for a, s in zip(assets, sales)], 1, 'total'),
        head('Segment Liabilities', 1), *each(lambda a, m: a*.15), line('Total Segment Liabilities', owed, 1, 'total'), line('Un-allocable Liabilities', [s*.05 for s in sales]), line('Net Segment Liabilities', [a+s*.05 for a, s in zip(owed, sales)], 1, 'total')])


def trading_days(): return [d for i in range(1900, -1, -1) if (d := LAST-timedelta(i)).weekday() < 5]


def walk(end, seed, pull=1., market=None):
    """Made-up closing prices that finish at `end`. With a market, the share follows it and adds its own noise."""
    r, out, level = Random(seed), [], 0.
    for i, d in enumerate(trading_days()):
        level += .0003+(pull*market[i] if market else 0)+r.gauss(0, .007)
        out.append((d.isoformat(), level))
    return {d: round(end*exp(v-out[-1][1]), 2) for d, v in out}


def moves(series):
    v = list(series.values()); return [0]+[b/a-1 for a, b in zip(v, v[1:])]


def averages():
    r, tables = Random(5), {}
    for i, name in enumerate(['Bank (Money Center)', 'Electrical Equipment', 'Electronics (Consumer & Office)', 'Green & Renewable Energy', 'Software (System & Application)', 'Total Market (without financials)', 'Construction Supplies', 'Computer Services']):
        tables[name] = {}
        for j, region in enumerate(('India', 'Emerging', 'Global')):
            v = lambda a, b: round(a+(b-a)*r.random(), 4)
            tables[name][region] = dict(firms=40*(i+1)*(j+1), values={'Return on equity': v(.1, .2), 'Return on capital': v(.1, .2), 'Beta (with debt)': v(.9, 1.2), 'Unlevered beta': v(.8, 1.1), 'Debt / equity, market value': v(.05, .3), 'Sales / invested capital': v(1, 2.5), 'Operating margin before tax': v(.08, .2),
                'Net margin': v(.05, .15), 'Effective tax rate, profitable companies': v(.2, .28), 'Revenue growth, last 5 years': v(.05, .15), 'P/B': v(2, 6), 'P/E, trailing': v(20, 45), 'EV / EBITDA': v(10, 25), 'EV / EBIT': v(15, 32), 'EV / sales': v(1.5, 5), 'Cost of capital, rupee': v(.11, .14)})
    return dict(edition=dict(version=1, country='made up'), checked='2026-12-22T09:00:00+05:30', missing=[], updated='2026-01-05', basis=dict(riskfree=.04, erp=.05, inflation=.05, us_inflation=.025), tickers={s: k['own'] for s, (_, _, k) in COMPANIES.items()}, names={},
        country=dict(rating='Made up', spread=.02, erp=.08, crp=.03, tax=.3, updated='2026-07-01', mature=.05), tables=tables)


def market():
    index = walk(25000, 1)
    ratings = [[-100000., 'D', .18], [1.5, 'B', .035], [2.5, 'BBB', .012], [4.5, 'A', .008], [8.5, 'AAA', .004]]
    return dict(usd=dict(rate=90.), bond=dict(name='Made-up bond 2036', year=2036, rate=.07, date='2026-12-21'), index={'NIFTY 50': index, 'NIFTY 500': {d: round(v*.9+80*sin(i/40), 2) for i, (d, v) in enumerate(index.items())}}, ratings=dict(updated='2026-01-05', large=ratings, small=ratings))


def yahoo(sales, k, bank=False):
    of = lambda share: [round(s*share*CR) for s in sales]
    both = lambda rows: dict(annual=dict(cols=YEARS[:4], rows=[[n, n, *v[:4]] for n, v in rows]), interim=None)
    kept = .12 if bank else k['profit']*.75
    whole = .44+k['plant']
    return dict(income=both([('Operating Revenue', of(1)), ('Total Revenue', of(1)), ('Pretax Income', of(kept/.75)), ('Net Income', of(kept)), ('Net Income Common Stockholders', of(kept)), ('Basic EPS', [round(s*kept/100, 2) for s in sales])]),
        balance=both([('Cash And Cash Equivalents', of(.06)), ('Total Assets', of(8 if bank else whole)), ('Goodwill And Other Intangible Assets', of(.02)), ('Common Stock Equity', of(.9 if bank else whole-.2-k['debt'])), ('Capital Lease Obligations', of(.01)), ('Total Debt', of(k['debt']+.01)), ('Ordinary Shares Number', [100*CR]*5)]),
        cash=both([('Operating Cash Flow', of(k['profit']*.75+k['worn']-.009)), ('Capital Expenditure', of(-k['capex']-.002)), ('Cash Dividends Paid', of(-.03)), ('Free Cash Flow', of(k['profit']*.75+k['worn']-k['capex']-.011))]))


def peer(symbol, name, size, multiple, beta):
    profit = size*.09
    return dict(symbol=symbol, longName=name, industry='Made-up industry', financialCurrency='INR', marketCap=round(profit*multiple*CR), currentPrice=round(profit*multiple/50, 2), trailingPE=float(multiple), priceToBook=round(multiple*.18, 2), enterpriseToEbitda=round(multiple*.6, 2), totalRevenue=size*CR, revenueGrowth=.12, ebitdaMargins=.15, profitMargins=.09, returnOnEquity=.18,
        debtToEquity=12., totalDebt=round(size*.05*CR), totalCash=round(size*.06*CR), ebitda=round(size*.15*CR), trailingEps=round(profit/50, 2), bookValue=round(profit*multiple/50/(multiple*.18), 2), beta=beta, beta_error=.25, beta_months=60,
        eps=[dict(end='2027-03-31', average=round(profit/50*1.12, 2), low=round(profit/50, 2), high=round(profit/50*1.3, 2), analysts=9, before=round(profit/50, 2)), dict(end='2028-03-31', average=round(profit/50*1.27, 2), low=round(profit/50*1.1, 2), high=round(profit/50*1.5, 2), analysts=8, before=round(profit/50*1.12, 2))])


def company(symbol):
    name, price, k = COMPANIES[symbol]
    bank, his, held = k is BANK, averages(), market()
    sales, recent, sheets = ([x*k['size'] for x in v] for v in (SALES, QUARTER_SALES, [10900, 10000, 9400, 8900]))
    share = walk(price, k['seed'], 1.05, moves(held['index']['NIFTY 50']))
    each = sales[0]*(.12 if bank else k['profit']*.75)/100
    book = sales[0]*(.9 if bank else .24+k['plant']-k['debt'])/100
    ahead = lambda base, unit: [dict(end=e, average=round(base*g*unit, 2), low=round(base*g*.92*unit, 2), high=round(base*g*1.1*unit, 2), analysts=12, before=round(base*b*unit, 2)) for e, g, b in (('2027-03-31', 1.13, 1), ('2028-03-31', 1.27, 1.13))]
    filed = dict(basis=None, annual={}, interim={}) if bank else dict(basis='Consolidated',
        annual=dict(income=income(YEARS, sales, k), balance=balance(YEARS, sales, k), cash=cash(YEARS, sales, k), segments=segments(YEARS, sales, k)),
        interim=dict(income=income(QUARTERS, recent, k), balance=balance(SHEETS, sheets, k), cash=cash(SHEETS[::2], [5750*k['size'], 4800*k['size']], k), segments=segments(QUARTERS, recent, k)))
    days = [[d, v, v, 100000+i*7 % 5000] for i, (d, v) in enumerate(share.items())]
    kind = k['kind']
    peers = [peer(f'PEER{i}', f'Made-up Peer {i} Limited', s*k['size'], round(m*k['dear'], 1), b) for i, (s, m, b) in enumerate([(9000, 32, .9), (6000, 38, 1.1), (12000, 27, 1.), (4000, 45, 1.2), (7000, 30, .8)], 1)]
    news = lambda title, tone, words, **k: dict(title=title, url=SOURCE, source='Example Times', time='2026-12-18T10:00+05:30', tone=tone, words=words, **k)
    d = dict(symbol=symbol, name=name, isin='INE000000000', nse_industry='Made-up industry', collected='2026-12-22T20:00:00+05:30', parts={k: dict(status='Loaded', time='2026-12-22T20:00:00+05:30') for k in ('market', 'profile', 'vendor', 'prices', 'estimates', 'peers', 'shareholding', 'announcements', 'news')},
        market=dict(failed=[]), vendor=yahoo(sales, k, bank), prices=dict(days=days, events=[['2026-06-15', 'Dividend', 3.], ['2025-06-16', 'Dividend', 2.7]]), filed=filed, imported=dict(basis='consolidated', listed=12, new=0, failed=[]),
        profile=dict(longName=name, sector='Made-up sector', industry=kind, longBusinessSummary=f"{name} is invented. {k['about']}", website=SOURCE, city='Example City', fullTimeEmployees=5000, currency='INR', financialCurrency='INR', marketCap=round(price*100*CR), enterpriseValue=round((price*100+sales[0]*(k['debt']-.09))*CR), currentPrice=price, previousClose=price-4,
            fiftyTwoWeekHigh=round(price*1.25, 2), fiftyTwoWeekLow=round(price*.8, 2), sharesOutstanding=100*CR, trailingPE=round(price/each, 2), forwardPE=round(price/each/1.13, 2), priceToBook=round(price/book, 2), enterpriseToEbitda=20., trailingEps=each, bookValue=book, mostRecentQuarter=1790726400, dividendYield=.9),
        estimates=dict(revenue=ahead(sales[0], CR), eps=ahead(each, 1), target=dict(mean=price*1.15, low=price*.85, high=price*1.4)), peers=dict(industry='Made-up industry', in_industry=5, rows=peers),
        shareholding=[dict(end=e, promoters=55.-i*.1, public=45.+i*.1, trusts=0.) for i, e in enumerate(QUARTERS)], announcements=[dict(time='2026-11-10T10:00', subject='Newspaper notice', text='', kind='Routine', paper=None, url=SOURCE)],
        news=dict(company=[news(f'{name} opens a plant', 'Positive', ['opens'])], peers=[news('Made-up Peer 1 reports results', 'Unclear', [], names=['PEER1'])], sector=[news('An invented sector story', 'Unclear', [])], area='Made-up area', read=3, oldest='2026-12-01T10:00+05:30', feeds=1, failed=[]),
        crosscheck=[] if bank else [dict(field='Revenue', end=e, nse=s*CR, yahoo=s*CR, match=True) for e, s in zip(YEARS, sales)])
    own = his['tickers'][symbol]
    with patch.object(capital, 'load', lambda: held), patch.object(industry, 'load', lambda: his): d['capital'] = capital.view(symbol, name, d, bank)
    d['dcf'], d['twelve'] = dcf.view(d, bank), dcf.twelve(filed)
    d['sum'], d['residual'] = parts.view(d, own, bank, his), residual.view(d, own, bank, his)
    return d


# symbol: (name, share price, what kind of company)
COMPANIES = dict(EXAMPLE=('Example Electricals Limited', 320., PLAIN), EXSOFT=('Example Software Limited', 330., SOFTWARE), EXCEMENT=('Example Cement Limited', 310., CEMENT), EXBANK=('Example Bank Limited', 180., BANK))


def saved(): return dict(industry=averages(), capital=market(), companies={s: company(s) for s in COMPANIES})
