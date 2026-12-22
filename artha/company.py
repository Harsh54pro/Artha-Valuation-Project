"""Collect one NSE company from its ticker: profile, statements, prices, peers, filings, shareholding, news and annual report links.

    python -m artha.company ITC

Sources are the NSE company list, NSE filing indexes and files, and Yahoo Finance through yfinance. Requests identify themselves plainly.
A source that fails is recorded and the rest continue. Nothing is filled in, and vendor and filed figures are never mixed."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date, datetime, timedelta, timezone
from math import log
from threading import Lock, Thread
from pathlib import Path
from tempfile import TemporaryDirectory
import csv, io, json, os, re, sys, time
import pandas as pd
import requests
from . import capital
from . import dcf
from . import industry
from . import parts
from . import residual
from . import news
from . import nse
from . import notes
from .audit import CACHE, now

FOLDER = CACHE/'companies'
UNIVERSE = CACHE/'universe.json'
AGENT = {'User-Agent': 'Artha-local-research/0.1'}
LISTS = 'https://nsearchives.nseindia.com/content/'
INDEX = 'https://www.nseindia.in/api/'
LENDER = re.compile(r'(?:^|_)(?:BANKING|NBFC|INSURANCE|LI|GI)_')
SYMBOL = re.compile(r'[A-Z0-9&-]{1,20}')
PROFILE = ['longName', 'sector', 'industry', 'longBusinessSummary', 'website', 'city', 'fullTimeEmployees', 'currency', 'financialCurrency', 'marketCap',
    'enterpriseValue', 'currentPrice', 'previousClose', 'fiftyTwoWeekHigh', 'fiftyTwoWeekLow', 'sharesOutstanding', 'floatShares', 'trailingPE', 'forwardPE',
    'priceToBook', 'enterpriseToRevenue', 'enterpriseToEbitda', 'trailingEps', 'bookValue', 'mostRecentQuarter', 'dividendYield', 'payoutRatio', 'totalRevenue', 'ebitda', 'totalDebt',
    'totalCash', 'freeCashflow', 'operatingCashflow', 'revenueGrowth', 'grossMargins', 'ebitdaMargins', 'operatingMargins', 'profitMargins', 'returnOnEquity',
    'returnOnAssets', 'debtToEquity', 'currentRatio', 'heldPercentInsiders', 'heldPercentInstitutions']
PEER = ['longName', 'industry', 'financialCurrency', 'marketCap', 'currentPrice', 'trailingPE', 'priceToBook', 'enterpriseToEbitda', 'totalRevenue', 'revenueGrowth',
    'ebitdaMargins', 'profitMargins', 'returnOnEquity', 'debtToEquity', 'totalDebt', 'totalCash', 'ebitda', 'trailingEps', 'bookValue']
STATEMENTS = dict(income=('income_stmt', 'quarterly_income_stmt'), balance=('balance_sheet', 'quarterly_balance_sheet'), cash=('cashflow', 'quarterly_cashflow'))
# Yahoo's own names run words together. Only spelling is changed.
SPELLING = [('Tradeand', 'Trade and'), ('Heldfor', 'Held for'), ('Investmentin', 'Investment in'), ('Designatedas', 'Designated as'), ('Profitor', 'Profit or'),
    ('Availto Com', 'Available to Common'), ('Otherunder', 'Other under'), ('Mergern', 'Merger'), ('Provisionand Write Offof', 'Provision and Write-off of'),
    ('Changein', 'Change in'), ('Cff', '(financing)'), ('Cfi', '(investing)'), ('Cfo', '(operating)'), ('Heldto', 'Held to'), ('PPE', 'Property, Plant and Equipment'),
    ('Pensionand', 'Pension and'), ('Netof', 'Net of'), ('Gainon Saleof', 'Gain on Sale of')]
KEYS = [('Revenue', 'income', 'Total Revenue|Operating Revenue', 'revenue'), ('Profit before tax', 'income', 'Pretax Income', 'profit_before_tax'),
    ('Net profit incl. minorities', 'income', 'Net Income Including Noncontrolling Interests', 'net_profit'), ('Total assets', 'balance', 'Total Assets', 'total_assets'),
    ('Total equity', 'balance', 'Total Equity Gross Minority Interest', 'total_equity'), ('Cash and equivalents', 'balance', 'Cash And Cash Equivalents', 'cash'),
    ('Operating cash flow', 'cash', 'Operating Cash Flow', 'cash_from_operations')]
jobs, live, guard, working = {}, {}, Lock(), Lock()  # live: what the current collection has found so far
reading, one_report = {}, Lock()  # annual reports, read after the rest so the statements show first
LARGEST = 80*10**6


class CompanyError(ValueError):
    """Text is safe to show to the user."""


def fetch(url, **params):
    r = requests.get(url, params=params or None, headers=AGENT, timeout=(5, 30))
    r.raise_for_status()
    return r


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(f'.{os.getpid()}.tmp')  # the site can be open here and shared at once
    tmp.write_text(json.dumps(data, allow_nan=False), encoding='utf8')
    tmp.replace(path)


# ---- Company list ----
def universe():
    """Every equity NSE lists, with NSE's industry where its broad index gives one. Refreshed weekly."""
    if UNIVERSE.exists() and time.time()-UNIVERSE.stat().st_mtime < 7*86400: return json.loads(UNIVERSE.read_text(encoding='utf8'))
    try:
        listed = [{k.strip(): v.strip() for k, v in r.items() if k and v} for r in csv.DictReader(io.StringIO(fetch(LISTS+'equities/EQUITY_L.csv').text))]
        try: industry = {r['Symbol']: r['Industry'] for r in csv.DictReader(io.StringIO(fetch(LISTS+'indices/ind_niftytotalmarket_list.csv').text))}
        except (requests.RequestException, KeyError): industry = {}
        rows = [dict(symbol=r['SYMBOL'], name=r['NAME OF COMPANY'], isin=r['ISIN NUMBER'], listed=r.get('DATE OF LISTING'), industry=industry.get(r['SYMBOL'])) for r in listed]
        if len(rows) < 1000: raise ValueError('short list')
    except (requests.RequestException, KeyError, ValueError):
        if UNIVERSE.exists(): return json.loads(UNIVERSE.read_text(encoding='utf8'))
        raise CompanyError('The NSE company list is not available right now. Try again later.') from None
    write(UNIVERSE, rows)
    return rows


def search(query, limit=8):
    q = ' '.join(query.upper().removesuffix('.NS').split())
    if not q: return []
    def rank(c):
        name = c['name'].upper()
        return 0 if c['symbol'] == q else 1 if c['symbol'].startswith(q) else 2 if name.startswith(q) else 3 if ' '+q in name else 4 if q in c['symbol'] or q in name else None
    ranked = [(rank(c), c['industry'] is None, len(c['symbol']), c) for c in universe()]
    return [c for *_, c in sorted((r for r in ranked if r[0] is not None), key=lambda r: r[:3])[:limit]]


def company(symbol):
    if not SYMBOL.fullmatch(symbol): raise CompanyError('Not an NSE symbol')
    found = next((c for c in universe() if c['symbol'] == symbol), None)
    if not found: raise CompanyError(f'{symbol} is not on the current NSE equity list. It may have been renamed or delisted.')
    return found


# ---- Yahoo Finance ----
def plain(v):
    """JSON-safe value. Missing and infinite become None."""
    if hasattr(v, 'item'): v = v.item()
    if isinstance(v, float) and (v != v or abs(v) == float('inf')): return None
    return v if isinstance(v, (int, float, str)) else None


def pick(info, names): return {k: v for k in names if (v := plain(info.get(k))) is not None}


def label(name):
    for a, b in SPELLING: name = re.sub(rf'\b{a}\b', b, name)
    return name


def statement(frame):
    """All lines a vendor statement has, components before their totals. Periods with no figure at all are dropped."""
    if frame is None or frame.empty: return None
    frame = frame.iloc[::-1].dropna(axis=1, how='all').dropna(how='all')
    if frame.empty: return None
    return dict(cols=[str(c)[:10] for c in frame.columns], rows=[[label(str(i)), str(i), *(plain(v) for v in r)] for i, r in zip(frame.index, frame.values)])


def prices(ticker):
    d = ticker.history(period='max', auto_adjust=False)
    if d.empty: raise ValueError('no prices')
    d = d[d.Close.notna()]
    events = [[str(i)[:10], kind, plain(v)] for kind, col in (('Dividend', 'Dividends'), ('Split', 'Stock Splits')) if col in d for i, v in d[col][d[col] != 0].items()]
    days = [[str(i)[:10], round(float(c), 2), round(float(a), 2), int(v)] for i, c, a, v in zip(d.index, d.Close, d['Adj Close'], d.Volume)]
    # Yahoo's history can lag its quote by a day. A finished day is added, never a price from a session still open.
    info = ticker.info
    when, price = plain(info.get('regularMarketTime')), plain(info.get('currentPrice'))
    if when and price and info.get('marketState') in ('CLOSED', 'POST', 'POSTPOST', 'PREPRE', 'PRE'):
        day = (datetime(1970, 1, 1)+timedelta(seconds=when, hours=5, minutes=30)).date().isoformat()
        if day > days[-1][0]: days.append([day, round(price, 2), round(price, 2), int(info.get('regularMarketVolume') or 0)])
    return dict(days=days,
                events=sorted(events, reverse=True))


def nearest(symbol, cap, quotes, count=6):
    """The same Yahoo industry, closest in market value. A starting list, not a judgment that the businesses are alike."""
    rows = [(q['symbol'].removesuffix('.NS'), q.get('marketCap')) for q in quotes if q.get('symbol', '').endswith('.NS')]
    rows = [(s, c) for s, c in rows if s != symbol and c]
    return [s for s, c in sorted(rows, key=lambda r: abs(log(r[1]/cap)))[:count]] if cap else [s for s, _ in rows[:count]]


def fill(symbol, cap, narrow, wide, count=6):
    """Companies of the same narrow industry within 20 times the size, topped up from the broader one. Odd sizes are used only when too few are left."""
    size = {q['symbol'].removesuffix('.NS'): q.get('marketCap') for q in narrow+wide if q.get('symbol')}
    fits = lambda s: size[s] and cap/20 <= size[s] <= cap*20
    near = [s for s in nearest(symbol, cap, narrow, count) if fits(s)]
    more = [s for s in nearest(symbol, cap, wide, count+len(near)) if fits(s) and s not in near][:count-len(near)]
    rest = [s for s in nearest(symbol, cap, narrow, count) if s not in near+more] if len(near+more) < 3 else []
    return (near+more+rest)[:count], bool(more)


def peer(yf, symbol):
    """Yahoo's figures, with beta measured here against the Nifty 50."""
    ticker = yf.Ticker(symbol+'.NS')
    row = dict(symbol=symbol, **pick(ticker.info, PEER))
    try: found = capital.betas({str(i)[:10]: plain(v) for i, v in ticker.history(start=date.today()-timedelta(days=5*366+62), auto_adjust=False)['Close'].items()})
    except Exception: found = []
    if found and found[0]['key'] == 'monthly': row.update(beta=found[0]['beta'], beta_error=found[0]['error'], beta_months=found[0]['count'])
    try: row['eps'] = forecasts(ticker, ticker.earnings_estimate, 'yearAgoEps')
    except Exception: row['eps'] = []
    return row


def forecasts(ticker, frame, before):
    """Analyst averages for this financial year and the next. Many smaller companies have none, which is an answer and not a failure."""
    end = plain(ticker.info.get('nextFiscalYearEnd'))
    ends = [date(1970, 1, 1)+timedelta(seconds=end)] if end else []
    if ends: ends.append(ends[0].replace(year=ends[0].year+1, day=min(ends[0].day, 28) if ends[0].month == 2 else ends[0].day))
    rows = []
    for i, period in enumerate(('0y', '+1y')):
        if frame is None or period not in frame.index or 'avg' not in frame: continue
        v = {k: plain(frame.loc[period].get(k)) for k in ('avg', 'low', 'high', 'numberOfAnalysts', before)}
        if v['numberOfAnalysts'] and v['avg'] is not None: rows.append(dict(end=ends[i].isoformat() if ends else None, average=v['avg'], low=v['low'], high=v['high'], analysts=int(v['numberOfAnalysts']), before=v[before]))
    return rows


def estimates(ticker):
    target = ticker.analyst_price_targets or {}
    return dict(revenue=forecasts(ticker, ticker.revenue_estimate, 'yearAgoRevenue'), eps=forecasts(ticker, ticker.earnings_estimate, 'yearAgoEps'), target={k: plain(target.get(k)) for k in ('mean', 'low', 'high')} if target.get('mean') else None)


def yahoo():
    import yfinance as yf
    yf.set_tz_cache_location(str(CACHE/'yf'))
    return yf


# ---- NSE ----
def filings_index(symbol):
    """Every results file and annual report NSE lists for a symbol, newest first."""
    recent, total = [], 1
    for page in range(1, 21):  # NSE returns this list in pages
        if len(recent) >= total: break
        got = fetch(INDEX+'integrated-filing-results', index='equities', symbol=symbol, page=page, size=100).json()
        if not got.get('data'): break
        recent += got['data']
        total = got.get('totalCount') or len(recent)
    if len(recent) < total and recent: raise ValueError('incomplete index')
    older = fetch(INDEX+'corporates-financial-results', index='equities', symbol=symbol, period='Quarterly').json() or []
    day = lambda v: datetime.strptime(v[:11].title(), '%d-%b-%Y').date().isoformat() if v and re.match(r'\d{2}-[A-Za-z]{3}-\d{4}', v) else None
    rows = [dict(end=day(r.get('qe_Date')), basis=r.get('consolidated'), xbrl=r.get('xbrl'), pdf=r.get('pdf_attach'), filed=day(r.get('broadcast_Date')))
            for r in recent if 'inancial' in (r.get('type') or '')]
    rows += [dict(end=day(r.get('toDate')), basis='Consolidated' if r.get('consolidated') == 'Consolidated' else 'Standalone', xbrl=r.get('xbrl'), pdf=None,
                  filed=day(r.get('broadCastDate'))) for r in older]
    for r in rows:
        if not nse.URL.fullmatch(r['xbrl'] or ''): r['xbrl'] = None
        if not str(r['pdf']).startswith('https://nsearchives.nseindia.'): r['pdf'] = None
    return sorted((r for r in rows if r['end'] and (r['xbrl'] or r['pdf'])), key=lambda r: (r['end'], r['filed'] or ''), reverse=True)


def annual_reports(symbol):
    rows = fetch(INDEX+'annual-reports', index='equities', symbol=symbol).json().get('data') or []
    return [dict(year=f"{r['fromYr']}–{str(r['toYr'])[2:]}", url=r['fileName'], size=r.get('attFileSize')) for r in rows
            if str(r.get('fileName')).startswith('https://nsearchives.nseindia.')]


def shareholding(symbol):
    out = {}
    for r in fetch(INDEX+'corporate-share-holdings-master', index='equities', symbol=symbol).json() or []:
        try: end = datetime.strptime(r['date'].title(), '%d-%b-%Y').date().isoformat()
        except (KeyError, ValueError, AttributeError): continue
        share = lambda k: float(r[k]) if re.fullmatch(r'\d+(\.\d+)?', str(r.get(k) or '').strip()) else None
        out.setdefault(end, dict(end=end, promoters=share('pr_and_prgrp'), public=share('public_val'), trusts=share('employeeTrusts')))
    return sorted(out.values(), key=lambda r: r['end'], reverse=True)


def announcements(symbol):
    """A year of the company's own announcements."""
    today = date.today()
    rows = fetch(INDEX+'corporate-announcements', index='equities', symbol=symbol, from_date=(today-timedelta(days=365)).strftime('%d-%m-%Y'), to_date=today.strftime('%d-%m-%Y')).json()
    if not isinstance(rows, list): raise ValueError('unexpected reply')
    return news.announcements(rows)


def headlines(who, data):
    rivals = {p['symbol'] for p in (data.get('peers') or {}).get('rows', [])}
    info = data.get('profile') or {}
    return news.headlines(who, universe(), [c for c in universe() if c['symbol'] in rivals], info.get('sector'), info.get('industry'))


def download_report(url, path):
    """Save an annual report. NSE sometimes ends a download early without an error, so the length is checked."""
    for _ in range(3):
        with requests.get(url, headers=AGENT, timeout=(5, 60), stream=True) as r:
            r.raise_for_status()
            size, got = int(r.headers.get('Content-Length') or 0), 0
            if size > LARGEST: raise CompanyError('The annual report is too large to read here. Open it from the Filings tab.')
            with open(path, 'wb') as out:
                for piece in r.iter_content(1 << 18):
                    got += len(piece)
                    if got > LARGEST: raise CompanyError('The annual report is too large to read here. Open it from the Filings tab.')
                    out.write(piece)
        with open(path, 'rb') as f:
            head = f.read(5)
            f.seek(max(0, got-2048))
            if head == b'%PDF-' and b'%%EOF' in f.read() and (not size or got == size): return
    raise CompanyError('NSE did not send the complete annual report. Try again later.')


def read_notes(symbol, reports, progress=lambda text: None):
    """Notes from the newest annual report. The PDF is temporary. What was read is kept and reused while NSE lists the same report."""
    path = FOLDER/f'{symbol}.notes.json'
    held = json.loads(path.read_text(encoding='utf8')) if path.exists() else {}
    if not reports: raise CompanyError('NSE lists no annual report for this company.')
    if held.get('url') == reports[0]['url'] and held.get('reader') == notes.READER: return held
    filed = nse.detailed(symbol)
    if not filed['annual'].get('balance'): raise CompanyError('Notes are found by matching them to the balance sheet filed with NSE, and none could be read for this company.')
    problem = None
    for report in [r for r in reports[:2] if r['year'] == reports[0]['year']]:  # a revised copy may be listed beside the original
        with TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            pdf = Path(folder)/'report.pdf'
            progress(f"Downloading the {report['year']} annual report")
            download_report(report['url'], pdf)
            progress(f"Reading the notes in the {report['year']} annual report")
            try: found = notes.read(pdf, filed['annual'], filed['basis'] == 'Standalone')
            except ValueError as e: problem = str(e); continue
        found.update(url=reports[0]['url'], source=report['url'], year=report['year'], basis=filed['basis'], time=now())
        write(path, found)
        return found
    raise CompanyError(f'{problem}. The PDF may be scanned, or cover a different year.')


def start_notes(symbol):
    with guard:
        if reading.get(symbol, {}).get('running'): return
        reading[symbol] = dict(running=True, text='Waiting to read the annual report')
    def run():
        with one_report:
            try:
                read_notes(symbol, (load(symbol) or {}).get('reports') or [], lambda text: reading[symbol].update(text=text))
                reading[symbol] = dict(running=False, text='')
            except Exception as e: reading[symbol] = dict(running=False, text='', error=str(e) if isinstance(e, CompanyError) else 'The annual report could not be read: '+type(e).__name__)
    Thread(target=run, daemon=True).start()


def import_filings(owner, index, progress):
    """Download and store the results files not already held. Consolidated where the company files it, otherwise standalone.

    Both are read when standalone results reach at least a year further back, as for a company that only recently began to consolidate."""
    ends = {b: {r['end'] for r in index if r['basis'] == b and r['xbrl']} for b in ('Consolidated', 'Standalone')}
    bases = ['Consolidated'] if ends['Consolidated'] else ['Standalone']
    if ends['Consolidated'] and sum(e < min(ends['Consolidated']) for e in ends['Standalone']) >= 4: bases.append('Standalone')
    urls = list(dict.fromkeys(r['xbrl'] for r in index if r['basis'] in bases and r['xbrl']))
    owner = dict(symbol=owner['symbol'], isin=owner['isin'], company=owner['name'])
    file = lambda u: u.rsplit('/', 1)[-1]
    with closing(nse.connect()) as db:
        held = {file(r[0]) for r in db.execute('SELECT source FROM documents WHERE source IS NOT NULL AND parser IN (?,?)', (nse.PARSER, nse.XBRL_PARSER))}
    # Banks, finance companies and insurers file different forms. They are not read yet, so their files are not downloaded.
    failed = [dict(url=u, reason='Banks, finance companies and insurers use a different NSE form, which this site does not read yet. Use the Yahoo statements.') for u in urls if LENDER.search(file(u))]
    todo, new = [u for u in urls if file(u) not in held and not LENDER.search(file(u))], 0
    def get(url):
        try: return url, nse.download(url)
        except nse.FilingError as e: return url, e
    with ThreadPoolExecutor(3) as pool:  # a small number, to stay light on NSE
        for i, (url, body) in enumerate(pool.map(get, todo), 1):
            progress(f'Reading filing {i} of {len(todo)}')
            try:
                if isinstance(body, nse.FilingError): raise body
                new += nse.store(body, url, 'download', owner)['new']
            except nse.FilingError as e: failed.append(dict(url=url, reason=str(e)))
            except Exception as e: failed.append(dict(url=url, reason='Could not be read: '+type(e).__name__))
    # A file can be read and still fail its arithmetic checks. Its figures are then kept out of every table, which has to be said.
    with closing(nse.connect()) as db:
        broken = {file(r['source']): [k['name'] for k in json.loads(r['checks']) if k['blocking'] and k['result'] != 'pass']
                  for r in db.execute("SELECT source,checks FROM documents WHERE symbol=? AND status='failed' AND source IS NOT NULL AND parser IN (?,?)", (owner['symbol'], nse.PARSER, nse.XBRL_PARSER))}
    failed += [dict(url=u, reason='Read, but left out because this check failed: '+broken[file(u)][0]) for u in urls if broken.get(file(u)) and not LENDER.search(file(u))]
    return dict(basis=' and '.join(b.lower() for b in bases), listed=len(urls), new=new, failed=failed)


# ---- Collection ----
def load(symbol):
    path = FOLDER/f'{symbol}.json'
    return json.loads(path.read_text(encoding='utf8')) if SYMBOL.fullmatch(symbol) and path.exists() else None


def collect(symbol, progress=lambda text: None):
    """Collect everything for one company, starting from nothing. The saved copy is a fallback for a part whose source fails, and carries its own date."""
    who = company(symbol)
    old = load(symbol) or dict(parts={})
    data = live[symbol] = dict(symbol=symbol, parts={})
    data.update(name=who['name'], isin=who['isin'], nse_industry=who['industry'])
    def part(key, text, work):
        progress(text)
        try: data[key], data['parts'][key] = work(), dict(status='Loaded', time=now())
        except Exception as e:
            limited = 'RateLimit' in type(e).__name__ or '429' in str(e)
            data['parts'][key] = dict(status='Source is limiting requests. Try again later.' if limited else 'Not available: '+type(e).__name__, time=now(), stale=key in old)
            if key in old:
                before = old['parts'].get(key, {})
                data[key], data['parts'][key]['good'] = old[key], before.get('good') or before.get('time')
    yf = yahoo()
    ticker = yf.Ticker(symbol+'.NS')
    def profile():
        out = pick(ticker.info, PROFILE)
        if 'longName' not in out: raise ValueError('unknown to Yahoo')
        return out
    def vendor():
        out = {k: dict(annual=statement(getattr(ticker, a)), interim=statement(getattr(ticker, q))) for k, (a, q) in STATEMENTS.items()}
        if not any(v['annual'] for v in out.values()): raise ValueError('no statements')
        return out
    def peers():
        info, mine = data['profile'], old.get('peers') or {}
        if mine.get('edited'):
            # The reader chose this list. A refresh updates its figures and never its members.
            def again(row):
                try: return dict(peer(yf, row['symbol']), chosen=row.get('chosen', False))
                except Exception: return row
            with ThreadPoolExecutor(3) as pool: return dict(mine, rows=list(pool.map(again, mine['rows'])))
        def screen(offset=0, *more):
            query = yf.EquityQuery('and', [yf.EquityQuery('eq', ['region', 'in']), yf.EquityQuery('eq', ['exchange', 'NSI']), *more])
            return yf.screen(query, sortField='intradaymarketcap', sortAsc=False, size=250, offset=offset)['quotes']
        # The screener writes a long dash in industry names.
        label_, quotes = 'Yahoo industry: '+info['industry'], screen(0, yf.EquityQuery('eq', ['industry', info['industry'].replace(' - ', '—')]))
        chosen = nearest(symbol, info.get('marketCap'), quotes)
        cap = info.get('marketCap')
        if cap and who['industry'] and sum(cap/20 <= (q.get('marketCap') or 0) <= cap*20 for q in quotes if q.get('symbol') != symbol+'.NS') < 4:
            # Too few of a similar size in that industry. Use NSE's own industry, among the 500 largest companies.
            same = {c['symbol'] for c in universe() if c['industry'] == who['industry']}
            wider = [q for q in screen()+screen(250) if q.get('symbol', '').removesuffix('.NS') in same]
            chosen, topped = fill(symbol, cap, quotes, wider)
            if topped: label_ += ', then NSE industry: '+who['industry']
        with ThreadPoolExecutor(3) as pool: return dict(industry=label_, in_industry=len(quotes), rows=list(pool.map(lambda s: peer(yf, s), chosen)))
    part('market', 'Reading Nifty history and the RBI rate', lambda: dict(failed=capital.refresh()))
    part('profile', 'Reading company profile', profile)
    part('vendor', 'Reading Yahoo statements', vendor)
    part('prices', 'Reading price history', lambda: prices(ticker))
    part('estimates', 'Reading analyst forecasts', lambda: estimates(ticker))
    part('peers', 'Finding peers', peers)
    part('index', 'Finding NSE filings', lambda: filings_index(symbol))
    part('reports', 'Finding annual reports', lambda: annual_reports(symbol))
    part('shareholding', 'Reading shareholding', lambda: shareholding(symbol))
    part('announcements', 'Reading company announcements', lambda: announcements(symbol))
    part('news', 'Reading headlines', lambda: headlines(who, data))
    if data.get('index'): part('imported', 'Reading NSE filings', lambda: import_filings(who, data['index'], progress))
    data['collected'] = now()
    write(FOLDER/f'{symbol}.json', data)
    live.pop(symbol, None)
    return data


def age(symbol):
    """Seconds since this company was last collected, or None. A collection under way counts as new."""
    if jobs.get(symbol, {}).get('running'): return 0
    held = (load(symbol) or {}).get('collected')
    return (datetime.now(timezone.utc)-datetime.fromisoformat(held)).total_seconds() if held else None


def start(symbol):
    """Collect in the background. Companies take turns, so sources are not hit in parallel."""
    company(symbol)
    industry.start()
    with guard:
        if jobs.get(symbol, {}).get('running'): return
        jobs[symbol] = dict(running=True, text='Waiting for the previous company to finish' if working.locked() else 'Starting')
    def run():
        working.acquire()
        try:
            collect(symbol, lambda text: jobs[symbol].update(text=text))
            start_notes(symbol)
            jobs[symbol] = dict(running=False, text='')
        except Exception as e: jobs[symbol] = dict(running=False, text='', error=str(e) if isinstance(e, CompanyError) else 'Collection stopped: '+type(e).__name__)
        finally: live.pop(symbol, None), working.release()
    Thread(target=run, daemon=True).start()


def change_peers(symbol, other, add):
    if symbol in live: raise CompanyError('Wait until collection finishes, then change the peers.')
    data = load(symbol)
    if not data: raise CompanyError('Collect this company first')
    if not data.get('peers'): data['peers'] = dict(industry=None, in_industry=0, rows=[])
    rows = [r for r in data['peers']['rows'] if r['symbol'] != other]
    if add:
        company(other)
        if other == symbol: raise CompanyError('A company cannot be its own peer')
        if len(rows) >= 12: raise CompanyError('Remove a peer first. The table holds 12.')
        try: rows.append(dict(peer(yahoo(), other), chosen=True))
        except Exception: raise CompanyError(f'Yahoo gave no figures for {other}') from None
    data['peers'].update(rows=rows, edited=True)
    write(FOLDER/f'{symbol}.json', data)


def crosscheck(symbol, data):
    """The same annual figure from Yahoo and from the NSE filing. Neither is changed."""
    vendor, currency = data.get('vendor'), data.get('profile', {}).get('financialCurrency')
    if not vendor or currency != 'INR': return []
    with closing(nse.connect()) as db:
        listing = [dict(r) for r in db.execute("""SELECT id,isin,symbol,basis,fy_start,period_end,status,source,CASE WHEN parser LIKE 'xbrl%' THEN 'XBRL' ELSE 'page' END format
            FROM documents d WHERE symbol=? AND status='validated' AND NOT EXISTS (SELECT 1 FROM documents n WHERE n.sha256=d.sha256 AND n.id>d.id AND n.status='validated')""", (symbol,))]
        if not listing: return []
        listing.sort(key=lambda d: (d['basis'] != 'Consolidated', d['format'] == 'page', [-ord(c) for c in nse.filed(d['source'])], -d['id']))
        doc = dict(db.execute('SELECT * FROM documents WHERE id=?', (listing[0]['id'],)).fetchone())
        filed = {y['end']: y['values'] for y in nse.history(db, doc, listing)['years']}
    rows = []
    for text, name, theirs, ours in KEYS:
        table = vendor.get(name, {}).get('annual')
        line = next((r for t in theirs.split('|') for r in table['rows'] if r[1] == t), None) if table else None
        for end, v in zip(table['cols'], line[2:]) if line else []:
            n = filed.get(end, {}).get(ours)
            if v is None or n is None: continue
            rows.append(dict(field=text, end=end, nse=n, yahoo=v, match=abs(v-n) <= max(abs(n)*.005, 10**6)))
    return rows


def averages(symbol, choice=None):
    """Damodaran's averages for this company's industry, or for one the reader chose."""
    who, data = company(symbol), live.get(symbol) or load(symbol) or {}
    return industry.view(symbol, who['name'], [p['symbol'] for p in (data.get('peers') or {}).get('rows', [])], choice)


def waiting():
    """The first download of industry and country averages, or None once a copy is saved. Three of the four methods need it."""
    return None if industry.load() else dict(running=industry.state['running'], text=industry.state['text'], error=industry.state.get('error'))


def payload(symbol):
    """What has been collected so far, or the finished result. This never contacts a source. The page asks for a collection separately."""
    job = dict(jobs.get(symbol, dict(running=False, text='')))
    data = dict(live[symbol]) if symbol in live else None if job['running'] else load(symbol)
    if data:
        data['filed'] = nse.detailed(symbol)
        other = nse.detailed(symbol, 'Standalone') if data['filed']['basis'] == 'Consolidated' else None
        data['standalone'] = other if other and other['interim'] else None
        data['crosscheck'] = crosscheck(symbol, data)
        lender = any(LENDER.search((r['xbrl'] or '').rsplit('/', 1)[-1]) for r in data.get('index') or [])
        data['capital'] = capital.view(symbol, data['name'], data, lender) if data.get('name') else None
        data['dcf'], data['twelve'] = dcf.view(data, lender), dcf.twelve(data['filed'])
        his = industry.load()
        own = industry.match(his, symbol, data.get('name') or '', [p['symbol'] for p in (data.get('peers') or {}).get('rows', [])])[0] if his else None
        data['sum'] = parts.view(data, own, lender, his)
        data['residual'] = residual.view(data, own, lender, his)
        path = FOLDER/f'{symbol}.notes.json'
        if not job['running'] and path.exists():
            held = json.loads(path.read_text(encoding='utf8'))
            if held['url'] in [r['url'] for r in data.get('reports') or []]: data['notes'] = held
    return dict(symbol=symbol, data=data, job=job, averages=waiting(), reading=dict(reading.get(symbol, dict(running=False, text=''))))


def status(symbol):
    return dict(jobs.get(symbol, dict(running=False, text='')), have=len(live.get(symbol, {}).get('parts', {})), averages=waiting(), reading=dict(reading.get(symbol, dict(running=False, text=''))))


if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    try: result = collect(sys.argv[1].upper().removesuffix('.NS'), lambda t: print(t, flush=True))
    except CompanyError as e: raise SystemExit(str(e))
    for k, v in result['parts'].items(): print(f'{k:14}', v['status'])
    print(json.dumps(result.get('imported'), indent=1))
