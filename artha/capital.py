"""What a cost of capital needs for an Indian company: beta against the Nifty, the RBI 10-year yield, and a borrowing rate from interest cover.

    python -m artha.capital ITC

Yahoo's own beta is not used. For Indian shares it is close to zero, as if measured against a foreign index.
Nifty history comes from NSE, the bond yield and dollar rate from RBI's home page, rating spreads and India's risk premium from Damodaran.
They are the same for every company, so one copy is kept. A source that fails leaves the last good copy with its own date. Nothing is assumed in its place."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from threading import Lock
import html, json, re, sys
import requests
from . import industry
from .audit import CACHE, now

STORE = CACHE/'capital.json'
AGENT = {'User-Agent': 'Artha-local-research/0.1'}
INDEX = 'https://www.nseindia.in/api/historicalOR/indicesHistory'
RBI = 'https://www.rbi.org.in/'
RATINGS = industry.FILES+'ratings.xls'
MAIN, BROAD = 'NIFTY 50', 'NIFTY 500'
FULL = 70  # NSE sends at most this many days in one reply, without saying that it stopped
LARGE = 5e9  # Damodaran's line between large and small companies, in US dollars
# key, label, index, period, how many, fewest that give a usable figure
WINDOWS = [('monthly', '5 years, monthly', MAIN, 'month', 60, 24), ('weekly', '2 years, weekly', MAIN, 'week', 104, 52), ('daily', '1 year, daily', MAIN, 'day', 250, 120), ('broad', '5 years, monthly', BROAD, 'month', 60, 24)]
guard = Lock()


# ---- Sources ----
def ask(url, **params):
    r = requests.get(url, params=params or None, headers=AGENT, timeout=(5, 30))
    r.raise_for_status()
    return r


def closes(name, start, end):
    """{day: close} for one index, asked for in pieces short enough for NSE to answer in full."""
    pieces, at = [], start
    while at <= end:
        pieces.append((at, min(at+timedelta(days=89), end)))
        at += timedelta(days=90)
    def get(piece):
        got = ask(INDEX, indexType=name, **{'from': piece[0].strftime('%d-%m-%Y'), 'to': piece[1].strftime('%d-%m-%Y')}).json()
        if not isinstance(got.get('data'), list): raise ValueError('unexpected reply')
        rows = {datetime.strptime(r['EOD_TIMESTAMP'].title(), '%d-%b-%Y').date().isoformat(): float(r['EOD_CLOSE_INDEX_VAL']) for r in got['data'] if r['EOD_INDEX_NAME'].upper() == name}
        if len(got['data']) >= FULL or not rows and (piece[1]-piece[0]).days > 14: raise ValueError('incomplete index history')
        return rows
    out = {}
    with ThreadPoolExecutor(3) as pool:
        for rows in pool.map(get, pieces): out.update(rows)
    return out


def bond(page, today):
    """The government bond maturing closest to ten years from now, and the dollar rate, from RBI's home page."""
    text = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', page)).split())
    part = re.search(r'Government Securities Market(.*?)Capital Market', text)
    found = [(abs(int(y)-today.year-10), f'{c}% GS {y}', int(y), float(v)/100) for c, y, v in re.findall(r'(\d+\.\d+)% GS (20\d\d) : (\d+\.\d+)%', part[1])] if part else []
    day = re.findall(r'as on ([A-Z][a-z]+ \d{1,2}, 20\d\d)', part[1]) if part else []
    if not found or not day: raise ValueError('no bond yields on the page')
    gap, name, year, rate = min(found)
    if gap > 2 or not .02 < rate < .2: raise ValueError('no 10-year bond on the page')
    dollar = re.search(r'INR / 1 USD : (\d+\.\d+)', text)
    return dict(name=name, year=year, rate=rate, date=datetime.strptime(day[-1], '%B %d, %Y').date().isoformat()), float(dollar[1]) if dollar else None


def spreads(rows):
    """{large or small: [[lowest cover, rating, spread], ...]} from Damodaran's rating sheet."""
    out, at = {}, None
    for r in rows:
        head = industry.tidy(r[0]).lower() if r else ''
        if head.startswith('for '): at = 'large' if head.startswith('for large') else 'small' if head.startswith('for smaller') else None
        low, spread = (industry.number(r[0]), industry.number(r[3])) if len(r) > 3 else (None, None)
        if at and low is not None and spread is not None and '/' in str(r[2]): out.setdefault(at, []).append([low, industry.tidy(r[2]).split('/')[-1], spread])
    for k in ('large', 'small'):
        t = out.get(k) or []
        if len(t) < 10 or t != sorted(t) or [x[2] for x in t] != sorted((x[2] for x in t), reverse=True): raise ValueError('the rating table was not understood')
    return out


# ---- Keeping one copy ----
def load(): return json.loads(STORE.read_text(encoding='utf8')) if STORE.exists() else {}


def old(stamp, hours): return not stamp or datetime.fromisoformat(now())-datetime.fromisoformat(stamp) > timedelta(hours=hours)


def refresh():
    """Update whatever is due. Returns the sources that could not be read this time."""
    with guard:
        data, today = load(), date.today()
        data.setdefault('index', {}), data.setdefault('checked', {})
        failed = []
        def due(key, hours, text, work):
            if not old(data['checked'].get(key), hours): return
            try: work(); data['checked'][key] = now()
            except Exception as e: failed.append(f'{text} ({type(e).__name__})')
        def history(name):
            held, first = data['index'].get(name, {}), today-timedelta(days=5*366+62)
            start = max(first, date.fromisoformat(max(held))) if held else first
            data['index'][name] = {k: v for k, v in sorted({**held, **closes(name, start, today)}.items()) if k >= first.isoformat()}
        def rbi():
            found, dollar = bond(ask(RBI).text, today)
            data['bond'] = found
            if dollar: data['usd'] = dict(rate=dollar, date=found['date'])
        def ratings():
            r = ask(RATINGS)
            data['ratings'] = dict(spreads(industry.sheets(r.content, first=True)[0]), updated=datetime.strptime(r.headers['Last-Modified'][5:16], '%d %b %Y').date().isoformat() if r.headers.get('Last-Modified') else None)
        for name in (MAIN, BROAD): due(name, 6, name.title()+' history from NSE', lambda name=name: history(name))
        due('bond', 6, 'RBI bond yield', rbi)
        due('ratings', 24*7, 'Damodaran’s rating spreads', ratings)
        STORE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STORE.with_suffix('.tmp')
        tmp.write_text(json.dumps(data, allow_nan=False), encoding='utf8')
        tmp.replace(STORE)
        return failed


# ---- Beta ----
def measure(share, index, period, count, least, today=None):
    """Slope of the share's returns on the index's, with its standard error. The current, unfinished month or week is left out."""
    today = today or date.today()
    key = dict(month=lambda d: d[:7], week=lambda d: '%d-%02d' % date.fromisoformat(d).isocalendar()[:2], day=lambda d: d)[period]
    ends = [{key(d): v for d, v in sorted(s.items()) if v and v > 0} for s in (share, index)]
    both = [k for k in sorted(ends[0].keys() & ends[1].keys()) if period == 'day' or k != key(today.isoformat())][-count-1:]
    y, x = ([s[b]/s[a]-1 for a, b in zip(both, both[1:])] for s in ends)
    n = len(x)
    if n < least: return None
    mx, my = sum(x)/n, sum(y)/n
    xx, yy, xy = sum((a-mx)**2 for a in x), sum((b-my)**2 for b in y), sum((a-mx)*(b-my) for a, b in zip(x, y))
    if not xx or not yy: return None
    slope = xy/xx
    return dict(beta=slope, error=(max(0, yy-slope*xy)/(n-2)/xx)**.5, count=n, fit=xy*xy/xx/yy, start=both[0], end=both[-1])


def betas(share, held=None):
    index = (load() if held is None else held).get('index', {})
    return [dict(key=k, label=label, index=name.title(), **m) for k, label, name, period, count, least in WINDOWS if (m := measure(share, index.get(name, {}), period, count, least))]


# ---- One company ----
def lines(table, pattern, end):
    """Figures at one date for every line whose label matches."""
    at = next((i for i, c in enumerate(table['cols']) if c['end'] == end), None) if table else None
    return [] if at is None else [r['values'][at] for r in table['rows'] if r['role'] != 'heading' and re.search(pattern, r['label'], re.I) and r['values'][at] is not None]


def borrowing(filed, vendor, currency):
    """Debt, interest cover and tax from the newest annual filing. Lease debt comes from Yahoo when NSE's form has no line for it."""
    income, balance = (filed.get('annual') or {}).get('income'), (filed.get('annual') or {}).get('balance')
    if not income or not balance: return None
    end = balance['cols'][0]['end']
    one = lambda t, *patterns: next((v[0] for p in patterns if (v := lines(t, p, end))), None)
    loans = [one(balance, p) for p in (r'^Borrowings, non-current', r'^Borrowings, current')]
    lease, origin = lines(balance, r'^(?!total).*lease liab', end), 'NSE filing'
    if not lease and currency == 'INR':
        t = ((vendor or {}).get('balance') or {}).get('annual')
        row = next((r for r in t['rows'] if r[1] == 'Capital Lease Obligations'), None) if t and end in t['cols'] else None
        lease, origin = [v for v in [row and row[2+t['cols'].index(end)]] if v is not None], 'Yahoo'
    before, interest, other, tax, pretax = one(income, r'^Total profit before exceptional', r'^Total profit before tax'), one(income, r'^Finance costs'), one(income, r'^Other income$'), one(income, r'^Total tax expense'), one(income, r'^Total profit before tax')
    ebit = before+(interest or 0)-(other or 0) if before is not None else None
    return dict(end=end, loans=sum(v or 0 for v in loans), named=any(v is not None for v in loans), lease=sum(lease) if lease else None, lease_source=origin if lease else None, ebit=ebit, interest=interest,
        cover=ebit/interest if ebit is not None and interest and interest > 0 else None, tax=tax/pretax if tax is not None and pretax and pretax > 0 else None)


def view(symbol, name, data, lender=False):
    """Every input with its source. The page does the arithmetic, so the reader can change any of them."""
    held, info = load(), data.get('profile') or {}
    share = {d[0]: d[1] for d in (data.get('prices') or {}).get('days', [])}
    dollar, his = (held.get('usd') or {}).get('rate'), industry.load()
    peers = []
    for p in (data.get('peers') or {}).get('rows', []):
        rate = {'INR': 1, 'USD': dollar}.get(p.get('financialCurrency'))
        peers.append(dict(symbol=p['symbol'], name=p.get('longName'), beta=p.get('beta'), error=p.get('beta_error'), months=p.get('beta_months'), leverage=p['totalDebt']*rate/p['marketCap'] if rate and p.get('totalDebt') is not None and p.get('marketCap') else None))
    area = industry.match(his, symbol, name, [p['symbol'] for p in peers])[0] if his else None
    rows = his['tables'].get(area) or {} if area else {}
    cap, ratings = info.get('marketCap'), held.get('ratings') or {}
    size = None if not cap or not dollar else 'large' if cap/dollar > LARGE else 'small'
    return dict(dollar=dollar, bond=held.get('bond'), country=(his or {}).get('country'), betas=betas(share, held), peers=peers, industry=dict(name=area, regions=[dict(region=r, firms=rows[r]['firms'], unlevered=rows[r]['values'].get('Unlevered beta')) for r in industry.REGIONS if r in rows]) if area else None,
        debt=None if lender else borrowing(data.get('filed') or {}, data.get('vendor'), info.get('financialCurrency')), cap=cap, size=size, ratings=ratings.get(size), ratings_date=ratings.get('updated'), lender=lender)


if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    from . import company
    print('Not read:', refresh() or 'nothing')
    saved = company.load(sys.argv[1].upper())
    if not saved: raise SystemExit('Open the company on the site first')
    print(json.dumps(company.payload(sys.argv[1].upper())['data']['capital'], indent=1))
