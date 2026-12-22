"""Industry averages and India country risk from Aswath Damodaran's public data page, and the industry he gives each company.

    python -m artha.industry ITC

His tables are updated about once a year and are the same for every company, so one copy is kept and checked weekly for a new edition.
Columns are found by their heading, never by position. A heading that is not found leaves the figure missing."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from threading import Lock, Thread
import io, json, re, sys, time
import requests
import openpyxl, xlrd
from lxml import html
from .audit import CACHE, now

STORE = CACHE/'damodaran.json'
PAGE = 'https://pages.stern.nyu.edu/~adamodar/New_Home_Page/datacurrent.html'
FILES = 'https://pages.stern.nyu.edu/~adamodar/pc/datasets/'
AGENT = {'User-Agent': 'Artha-local-research/0.1'}
VERSION = 1
REGIONS = dict(India='India', Emerging='emerg', Global='Global')
# label, file, heading, which one when a heading repeats, kind
GROUPS = [
    ('Risk and cost of capital', [('Beta (with debt)', 'beta', 'Beta', 0, 'x'), ('Unlevered beta', 'beta', 'Unlevered beta', 0, 'x'), ('Unlevered beta, corrected for cash', 'beta', 'Unlevered beta corrected for cash', 0, 'x'),
        ('Total beta, for an undiversified owner', 'totalbeta', 'Total Levered Beta', 0, 'x'), ('Debt / equity, market value', 'beta', 'D/E Ratio', 0, 'pct'), ('Share price volatility, yearly', 'wacc', 'Std Dev in Stock', 0, 'pct'),
        ('Cost of equity, US dollar', 'wacc', 'Cost of Equity', 0, 'pct'), ('Cost of debt before tax, US dollar', 'wacc', 'Cost of Debt', 0, 'pct'), ('Debt share of capital', 'wacc', 'D/(D+E)', 0, 'pct'),
        ('Cost of capital, US dollar', 'wacc', 'Cost of Capital', 0, 'pct'), ('Cost of capital, rupee', 'wacc', 'Cost of Capital (Local Currency)', 0, 'pct')]),
    ('Profitability', [('Gross margin', 'margin', 'Gross Margin', 0, 'pct'), ('EBITDA / sales', 'margin', 'EBITDA/Sales', 0, 'pct'), ('Operating margin before tax', 'margin', 'Pre-tax Unadjusted Operating Margin', 0, 'pct'), ('Net margin', 'margin', 'Net Margin', 0, 'pct'),
        ('Return on equity', 'EVA', 'ROE', 0, 'pct'), ('Return on capital', 'EVA', 'ROC', 0, 'pct'), ('Return on capital less cost of capital', 'EVA', '(ROC - WACC)', 0, 'pct'), ('Return on equity less cost of equity', 'EVA', '(ROE - COE)', 0, 'pct'),
        ('SG&A / sales', 'margin', 'SG&A/ Sales', 0, 'pct'), ('R&D / sales', 'margin', 'R&D/Sales', 0, 'pct'), ('Effective tax rate, profitable companies', 'taxrate', 'Average across only money-making companies', 0, 'pct')]),
    ('Growth', [('Revenue growth, last 5 years', 'histgr', 'CAGR in Revenues- Last 5 years', 0, 'pct'), ('Net income growth, last 5 years', 'histgr', 'CAGR in Net Income- Last 5 years', 0, 'pct'), ('Expected revenue growth, next 5 years', 'histgr', 'Expected Growth in Revenues - Next 5 years', 0, 'pct'),
        ('Expected EPS growth, next 5 years', 'histgr', 'Expected Growth in EPS - Next 5 years', 0, 'pct'), ('Reinvestment rate', 'fundgrEB', 'Reinvestment Rate', 0, 'pct'), ('Fundamental growth in operating income', 'fundgrEB', 'Expected Growth in EBIT', 0, 'pct')]),
    ('Investment and working capital', [('Capital spending / depreciation', 'capex', 'Cap Ex/Deprecn', 0, 'x'), ('Net capital spending / sales', 'capex', 'Net Cap Ex/Sales', 0, 'pct'), ('Sales / invested capital', 'capex', 'Sales/ Invested Capital (LTM)', 0, 'x'),
        ('Receivables / sales', 'wcdata', 'Acc Rec/ Sales', 0, 'pct'), ('Inventory / sales', 'wcdata', 'Inventory/Sales', 0, 'pct'), ('Payables / sales', 'wcdata', 'Acc Pay/ Sales', 0, 'pct'), ('Working capital without cash / sales', 'wcdata', 'Non-cash WC/ Sales', 0, 'pct')]),
    ('Debt and payouts', [('Book debt / capital', 'dbtfund', 'Book Debt to Capital', 0, 'pct'), ('Interest coverage', 'dbtfund', 'Interest Coverage Ratio', 0, 'x'), ('Debt / EBITDA', 'dbtfund', 'Debt to EBITDA', 0, 'x'), ('Book interest rate', 'debtdetails', 'Book interest rate', 0, 'pct'),
        ('Short-term share of debt', 'debtdetails', 'Short term Debt as % of Total Debt', 0, 'pct'), ('Dividend payout', 'divfund', 'Dividend Payout', 0, 'pct'), ('Dividend yield', 'divfund', 'Dividend Yield', 0, 'pct')]),
    ('Pricing multiples', [('P/E, trailing', 'pe', 'Trailing PE', 0, 'x'), ('P/E, forward', 'pe', 'Forward PE', 0, 'x'), ('P/E, total value over total profit', 'pe', 'Aggregate Mkt Cap/ Trailing Net Income (only money making firms)', 0, 'x'), ('PEG', 'pe', 'PEG Ratio', 0, 'x'), ('P/B', 'pbv', 'PBV', 0, 'x'),
        ('Price / sales', 'ps', 'Price/Sales', 0, 'x'), ('EV / sales', 'ps', 'EV/Sales', 0, 'x'), ('EV / EBITDA', 'vebitda', 'EV/EBITDA', 0, 'x'), ('EV / EBIT', 'vebitda', 'EV/EBIT', 0, 'x'), ('EV / invested capital', 'pbv', 'EV/ Invested Capital', 0, 'x')]),
    ('Ownership', [('CEO holding', 'inshold', 'CEO Holding', 0, 'pct'), ('Insider holding', 'inshold', 'Insider Holdings', 0, 'pct'), ('Corporate holding', 'inshold', 'Corporate Holdings', 0, 'pct'), ('Institutional holding', 'inshold', 'Institutional Holdings', 0, 'pct')])]
NAMES = sorted({m[1] for _, ms in GROUPS for m in ms})
state, guard, held = dict(running=False, text=''), Lock(), {}


def tidy(v): return re.sub(r'\s+', ' ', str(v)).strip()


def number(v): return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf') else None


def plain(name):
    """A company name reduced to what two lists would share."""
    name = re.sub(r'\([^()]*:[^()]*\)\s*$', '', name.lower().replace('&', ' and '))
    return re.sub(r'[^a-z0-9]', '', re.sub(r'\b(limited|ltd|the)\b', '', name))


# ---- Reading the files ----
def table(rows):
    """{industry: {(heading, nth): value}} from one sheet's rows, with the number of companies. None when it is not an industry table."""
    top = next((i for i, r in enumerate(rows) if r and tidy(r[0]).lower() == 'industry name'), None)
    if top is None: return None
    seen, heads = {}, []
    for h in map(tidy, rows[top]):
        heads.append((h.lower(), seen.get(h.lower(), 0)))
        seen[h.lower()] = seen.get(h.lower(), 0)+1
    out = {}
    for r in rows[top+1:]:
        if not tidy(r[0]): continue
        count = next((number(v) for h, v in zip(heads, r) if h[0].startswith('number of firms')), None)
        # An industry with no company in the region is filled with zeros. Those are missing figures.
        out[tidy(r[0])] = dict(firms=int(count or 0), values={h: number(v) for h, v in zip(heads, r)} if count else {})
    return out


def sheets(body, first=False):
    """Rows of each sheet, or of the first alone. The company list repeats 48,000 rows on three sheets."""
    with xlrd.open_workbook(file_contents=body, on_demand=True) as book:
        return [[s.row_values(i) for i in range(s.nrows)] for s in (book.sheet_by_index(n) for n in range(1 if first else book.nsheets))]


def dated(rows):
    v = next((r[1] for r in rows[:4] if len(r) > 1 and tidy(r[0]).lower().startswith('date updated')), None)
    return (datetime(1899, 12, 30)+timedelta(days=v)).date().isoformat() if number(v) and 36000 < v < 73000 else None


def beside(rows, text):
    """The first number beside a label. The files leave a varying gap between the two."""
    row = next((r for r in rows[:20] if r and tidy(r[0]).lower().startswith(text)), ())
    return next((number(v) for v in row[1:6] if number(v) is not None), None)


def assumptions(rows):
    """What his dollar cost of capital is built on."""
    want = dict(riskfree='long term treasury bond rate', erp='risk premium to use for equity', inflation='expected inflation rate in rupees', us_inflation='expected inflation rate in us')
    return {k: beside(rows, t) for k, t in want.items()}


def companies(rows):
    """{exchange ticker and plain name: industry} for the companies he lists in India."""
    heads = [tidy(h) for h in rows[0]]
    name, code, group, land = (heads.index(h) for h in ('Company Name', 'Exchange:Ticker', 'Industry Group', 'Country'))
    tickers, names = {}, {}
    for r in rows[1:]:
        if r[land] != 'India': continue
        exchange, _, ticker = str(r[code]).partition(':')
        if exchange == 'NSEI': tickers[ticker] = r[group]
        names.setdefault(plain(str(r[name])), r[group])
    return tickers, names


def country(body):
    book = openpyxl.load_workbook(io.BytesIO(body), read_only=True, data_only=True)
    def find(sheet, wanted):
        rows, heads = list(book[sheet].iter_rows(values_only=True)), None
        for r in rows:
            if r and tidy(r[0]) == 'Country': heads = [tidy(h).lower() for h in r]
            if r and heads and tidy(r[0]) == 'India': return {k: r[heads.index(h)] if h in heads else None for k, h in wanted.items()}
        return {}
    risk = find('ERPs by country', dict(rating="moody's rating", spread='rating-based default spread', erp='total equity risk premium', crp='country risk premium'))
    if number(risk.get('erp')) is None: raise ValueError('India is not in the country risk file')
    first = list(book['ERPs by country'].iter_rows(values_only=True, max_row=8))
    day = next((r[1] for r in first if r and tidy(r[0]).lower().startswith('date of update')), None)
    return dict({k: tidy(v) if k == 'rating' else number(v) for k, v in risk.items()}, tax=number(find('Regional breakdown', dict(tax='corporate tax rate')).get('tax')), updated=str(day)[:10] if day else None,
        mature=beside(first, 'enter the current risk premium for a mature equity market'))


# ---- Keeping one copy ----
def ask(url, method='get'):
    r = getattr(requests, method)(url, headers=AGENT, timeout=(5, 60), **({} if method == 'get' else dict(allow_redirects=True)))
    r.raise_for_status()
    return r


def newest_country_file():
    """He names mid-year updates in the link, as in ctrypremJuly26.xlsx."""
    months = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
    found = {}
    for a in html.fromstring(ask(PAGE).content).xpath('//a[@href]'):
        m = re.fullmatch(r'.*/(ctryprem([A-Za-z]{3})[a-z]*(\d\d)\.xlsx)', a.get('href').strip())
        if m and m[2].lower() in months: found[(int(m[3]), months.index(m[2].lower()))] = m[1]
    return found[max(found)] if found else 'ctryprem.xlsx'


def edition():
    return dict(version=VERSION, country=newest_country_file(), **{f: ask(FILES+f+'.xls', 'head').headers.get('Last-Modified') for f in ('betaIndia', 'indname')})


def build(edition_, progress=lambda text: None):
    jobs = [(f, r) for f in NAMES for r in REGIONS]
    progress('Downloading Damodaran’s industry tables')
    def get(job):
        try: return job, sheets(ask(FILES+requests.utils.quote(job[0])+REGIONS[job[1]]+'.xls').content)
        except (requests.RequestException, xlrd.XLRDError): return job, None
    with ThreadPoolExecutor(4) as pool: got = dict(pool.map(get, jobs))
    data = dict(edition=edition_, checked=now(), missing=[], tables={}, updated=None, basis={})
    for (f, region), pages in got.items():
        rows = next((p for p in pages or [] if table(p)), None)
        if rows is None: data['missing'].append(f+REGIONS[region]); continue
        if (f, region) == ('beta', 'India'): data['updated'] = dated(rows)
        if (f, region) == ('wacc', 'India'): data['basis'] = assumptions(rows)
        for name, row in table(rows).items():
            into = data['tables'].setdefault(name, {}).setdefault(region, dict(firms=0, values={}))
            into['firms'] = max(into['firms'], row['firms'])
            for _, measures in GROUPS:
                for label, file, heading, nth, _kind in measures:
                    if file == f: into['values'][label] = row['values'].get((heading.lower(), nth))
    if len(data['tables']) < 50: raise ValueError('The industry tables could not be read')
    progress('Downloading his list of companies by industry')
    data['tickers'], data['names'] = companies(sheets(ask(FILES+'indname.xls').content, first=True)[0])
    try: data['country'] = country(ask(FILES+edition_['country']).content)
    except Exception: data['country'] = None
    return data


def load():
    if not STORE.exists(): return None
    stamp = STORE.stat().st_mtime
    if held.get('stamp') != stamp: held.update(stamp=stamp, data=json.loads(STORE.read_text(encoding='utf8')))
    return held['data']


def save(data):
    tmp = STORE.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, allow_nan=False), encoding='utf8')
    tmp.replace(STORE)


def refresh(progress=lambda text: None):
    """Keep the copy unless he has published a new edition."""
    old = load()
    if old and old['edition'].get('version') == VERSION and (datetime.fromisoformat(now())-datetime.fromisoformat(old['checked'])).days < 7: return old
    progress('Checking for new Damodaran data')
    latest = edition()
    new = dict(old, checked=now()) if old and old['edition'] == latest else build(latest, progress)
    save(new)
    return new


def start():
    with guard:
        if state['running']: return
        state.update(running=True, text='Checking for new Damodaran data', error=None)
    def run():
        try: refresh(lambda text: state.update(text=text)); state.update(running=False, text='')
        except Exception as e: state.update(running=False, text='', error='Damodaran’s data could not be downloaded: '+type(e).__name__)
    Thread(target=run, daemon=True).start()


# ---- One company ----
def match(data, symbol, name, peers=()):
    """(industry, how it was found). Peers decide only when he does not list the company and most of them agree."""
    if symbol in data['tickers']: return data['tickers'][symbol], 'Damodaran lists this company here.'
    if plain(name) in data['names']: return data['names'][plain(name)], 'Damodaran lists a company of this name here.'
    known = [data['tickers'][p] for p in peers if p in data['tickers']]
    top = max(set(known), key=known.count) if known else None
    if top and known.count(top) >= 3 and known.count(top)*2 > len(known): return top, f'Damodaran does not list this company, so this is the industry of {known.count(top)} of its {len(known)} listed peers. Change it if it looks wrong.'
    return None, 'Damodaran does not list this company, and its peers do not settle the industry. Choose the closest one.'


def view(symbol, name, peers=(), choice=None):
    data = load()
    out = dict(running=state['running'], text=state['text'], error=state.get('error'))
    if not data: return out
    found, how = match(data, symbol, name, peers)
    use = choice if choice in data['tables'] else found
    rows = data['tables'].get(use) or {}
    return dict(out, updated=data['updated'], checked=data['checked'], country=data['country'], basis=data['basis'], missing=data['missing'], industries=sorted(k for k in data['tables']), found=found, how=how, industry=use,
        firms={r: rows.get(r, {}).get('firms', 0) for r in REGIONS},
        groups=[dict(title=t, rows=[dict(label=m[0], kind=m[4], values=[rows.get(r, {}).get('values', {}).get(m[0]) for r in REGIONS]) for m in ms]) for t, ms in GROUPS] if use else [])


if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    began = time.time()
    d = refresh(print)
    v = view(sys.argv[1].upper(), '')
    print(f'{time.time()-began:.0f}s', d['updated'], 'missing files', d['missing'], d['country'], d['basis'], v['industry'], v['firms'], sep='\n')
    for g in v['groups']:
        print('\n'+g['title'])
        for r in g['rows']: print(f"  {r['label']:46}", *(f'{x:10.3f}' if x is not None else f"{'-':>10}" for x in r['values']))
