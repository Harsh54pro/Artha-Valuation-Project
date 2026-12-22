"""Free cash flow history and the balance sheet figures a DCF needs, from filings with NSE.

    python -m artha.dcf ITC

Lines are chosen by section as well as by name, because NSE's form repeats some names. A line that a filed statement does not have counts as
nothing reported. A year without one of the figures in NEEDED has no cash flow, rather than a guess."""
from datetime import date
import re, sys
from . import capital

NEEDED = ('revenue', 'ebit', 'depreciation', 'capex')
# Shares sold to large investors near the market price. Rights, options and conversions are left out, as their price can be far from the market's.
PLACED = re.compile(r'Allotment of ([\d,]+) .*Qualified Institution', re.I)
DEAL = re.compile(r'acqui|amalgamat|merger|takeover', re.I)
NOT_DEAL = re.compile(r'incorporat|internal restructur|wholly.owned subsidiary', re.I)


def reader(table, end):
    """A lookup for one date: the figures of lines matching a pattern, below a heading when one is given."""
    at = next((i for i, c in enumerate(table['cols']) if c['end'] == end), None) if table else None
    if at is None: return None
    def find(pattern, below=None):
        rows = table['rows']
        if below: rows = rows[next((i for i, r in enumerate(rows) if r['role'] == 'heading' and re.fullmatch(below, r['label'], re.I)), len(rows)):]
        return [r['values'][at] for r in rows if r['role'] != 'heading' and re.search(pattern, r['label'], re.I) and r['values'][at] is not None]
    return find


def first(find, *patterns, below=None): return next((v[0] for p in patterns if (v := find(p, below))), None)


def year(annual, end):
    income, balance, cash = (reader(annual.get(k), end) for k in ('income', 'balance', 'cash'))
    out = dict(end=end)
    if income:
        before, interest, other = first(income, r'^Total profit before exceptional', r'^Total profit before tax'), first(income, r'^Finance costs'), first(income, r'^Other income$')
        out.update(revenue=first(income, r'^Revenue from operations'), depreciation=first(income, r'^Depreciation'), other=other, before=before, exceptional=first(income, r'^Exceptional items'), split=bool(first(income, r'^Profit \(loss\) from discontinued operations before tax')),
            ebit=before+interest-(other or 0) if before is not None and interest is not None else None)
    if balance:
        none = lambda *p, below=None: first(balance, *p, below=below) or 0
        # Other financial items are left out. Including them moved free cash flow further from the filed cash flow in most of 46 company years tested.
        out['working'] = none(r'^Trade receivables, current')+none(r'^Inventories')+none(r'^Total of other current assets')-none(r'^Total Trade payable', below='Current liabilities')-none(r'^Total of other current liabilities')-none(r'^Provisions, current')
        out['bridge'] = dict(cash=none(r'^Cash and cash equivalents')+none(r'^Bank balance other'), current=none(r'^Current investments'), noncurrent=none(r'^Non-current investments'), associates=none(r'^Investments accounted for using equity'), minority=none(r'^Non controlling'))
        out['equity'], assets = first(balance, r'^Total equity$', r'^Total equity attributable'), first(balance, r'^Total assets')
        out['lending'] = (none(r'^Loans, non-current')+none(r'^Loans, current'))/assets if assets else None
    if cash:
        bought, sold = first(cash, r'^Purchase of property, plant'), first(cash, r'^Proceeds from sales of property, plant')
        # Rent on leased assets is spread over the lease in the income statement, so new leases are investment too. The payments stand in for them.
        out.update(capex=abs(bought)+abs(first(cash, r'^Purchase of intangible') or 0)-(sold or 0) if bought is not None else None, leases=abs(first(cash, r'^Payments of lease') or first(cash, r'^Payments of finance lease') or 0),
            operating=first(cash, r'^Net cash flows from \(used in\) operating'), acquired=abs(first(cash, r'obtaining control') or 0))
    return out


def run(years):
    """The unbroken run of 12-month years from the newest. A company that changes its year-end starts a new run."""
    out = years[:1]
    for y in years[1:]:
        if 360 <= (date.fromisoformat(out[-1]['end'])-date.fromisoformat(y['end'])).days <= 370: out.append(y)
        else: break
    # A zero beside real payments in other years means they were moved to another line, not that they stopped.
    if any(y.get('leases') for y in out):
        for y in out:
            if y.get('leases') == 0: y['leases'] = None
    return out


def quarters(filed, end):
    """(a year of sales judged from the quarters up to a year-end, how many quarters were read). Three are enough, scaled up to four."""
    t = (filed.get('interim') or {}).get('income')
    near = [c['end'] for c in t['cols'] if 0 <= (date.fromisoformat(end)-date.fromisoformat(c['end'])).days < 300] if t else []
    got = [v for e in near if (v := first(reader(t, e), r'^Revenue from operations')) is not None]
    return (sum(got)*4/len(got), len(got)) if len(got) in (3, 4) else (None, len(got))


def twelve(filed):
    """The last four quarters added up, to hold Yahoo's twelve months against. None unless they are four quarters in a row."""
    t = (filed.get('interim') or {}).get('income')
    ends = [c['end'] for c in t['cols'][:4]] if t else []
    if len(ends) < 4 or not 270 <= (date.fromisoformat(ends[0])-date.fromisoformat(ends[3])).days <= 280: return None
    rows = [year(dict(income=t), e) for e in ends]
    total = lambda k: sum(r[k] for r in rows) if all(r[k] is not None for r in rows) else None
    ebit, worn = total('ebit'), total('depreciation')
    return dict(end=ends[0], revenue=total('revenue'), ebitda=ebit+worn if ebit is not None and worn is not None else None, exceptional=sum(r['exceptional'] or 0 for r in rows), before=total('before'))


def shares(filed):
    """Shares at the newest date filed, and how many more there would be if employee options were used."""
    found = None
    for view in ('interim', 'annual'):
        t = (filed.get(view) or {}).get('income')
        for c in t['cols'] if t else []:
            find = reader(t, c['end'])
            paid, face = first(find, r'^Paid-up equity'), first(find, r'^Face value')
            if paid and face and (not found or c['end'] > found['end']): found = dict(end=c['end'], count=paid/face)
    t = (filed.get('annual') or {}).get('income')
    find = reader(t, t['cols'][0]['end']) if t else None
    basic, diluted = (first(find, rf'^{k} earnings.*continuing and disc') for k in ('Basic', 'Diluted')) if find else (None, None)
    if found: found['dilution'] = basic/diluted if basic and diluted and 0 < diluted < basic < diluted*1.25 else 1
    return found


def placed(data, after):
    """Shares sold to large investors after a date, and the cash they brought at that day's closing price. NSE's list gives the number, not the price."""
    prices, out = data.get('prices') or {}, {}
    for x in data.get('announcements') or []:
        day, hit = x['time'][:10], PLACED.search((x.get('subject') or '')+' '+(x.get('text') or ''))
        near = [d for d in prices.get('days') or [] if d[0] <= day and d[1]]
        if not hit or day <= after or not near: continue
        count, ratio = int(hit[1].replace(',', '')), 1
        # Yahoo restates old prices for a later split, so the number of shares has to follow.
        for e in prices.get('events') or []:
            if e[1] == 'Split' and e[0] > day and e[2]: ratio *= e[2]
        out[day, count] = dict(date=day, count=count*ratio, price=near[-1][1], cash=count*ratio*near[-1][1])
    return [out[k] for k in sorted(out)]


def enlarge(found, data):
    """The filed share count plus shares sold to large investors since it was filed."""
    if not found: return found
    more = sum(r['count'] for r in placed(data, found['end']))
    return dict(found, count=found['count']+more, placed=more)


def deal(data, base, sheet=None):
    """The announcement that best shows a deal whose cost is not in the balance sheet used. A completed one comes first, then the newest with a description.

    A deal completed by the date of that balance sheet is already in it. Anything announced after that, or never completed, is not."""
    text = lambda x: (x.get('subject') or '')+' '+(x.get('text') or '')
    rows = [x for x in data.get('announcements') or [] if x.get('kind') == 'Deals and expansion' and x['time'][:10] > base and DEAL.search(text(x)) and not NOT_DEAL.search(text(x))]
    done = max((x['time'] for x in rows if x['time'][:10] <= (sheet or base) and re.search('complet', text(x), re.I)), default='')
    rows = [x for x in rows if x['time'] > done]
    best = max(rows, key=lambda x: (bool(re.search('complet', text(x), re.I)), bool(x.get('text')), x['time']), default=None)
    return dict(date=best['time'][:10], text=best.get('text') or best.get('subject')) if best else None


def money(filed):
    """Cash, investments and debt from the newest balance sheet, which is often the half-year one."""
    held = [(t['cols'][0]['end'], t) for v in ('interim', 'annual') if (t := (filed.get(v) or {}).get('balance')) and t['cols']]
    if not held: return None
    end, t = max(held, key=lambda x: x[0])
    row, find = year(dict(balance=t), end), reader(t, end)
    loans = [first(find, r'^Borrowings, non-current'), first(find, r'^Borrowings, current')]
    lease = [v for v in capital.lines(t, r'^(?!total).*lease liab', end) if v is not None]
    return dict(row['bridge'], end=end, loans=sum(v or 0 for v in loans), named=any(v is not None for v in loans), lease=sum(lease) if lease else None, equity=row['equity'], working=row['working'])


def newest(filed, base, before):
    """(a balance sheet filed since the annual one, why it was not used). A line that has gone missing is never read as zero."""
    held = money(filed) if base else None
    if not held or not 60 <= (date.fromisoformat(held['end'])-date.fromisoformat(base)).days <= 300: return None, None
    was = (filed.get('annual') or {}).get('balance')
    loans = sum(abs(v) for v in capital.lines(was, r'^Borrowings, (non-)?current', base))
    gone = [n for n, bad in (('total equity', held['equity'] is None), ('cash', not held['cash'] and before['cash']), ('borrowings', not held['named'] and loans)) if bad]
    return (None, dict(end=held['end'], gone=gone)) if gone else (held, None)


def view(data, lender=False):
    """Years newest first, the share count, and what was paid out since the last balance sheet."""
    annual = (data.get('filed') or {}).get('annual') or {}
    if lender or not annual.get('income'): return None
    every = [year(annual, c['end']) for c in annual['income']['cols']]
    years = run(every)
    base = years[0]['end'] if 'bridge' in years[0] else None
    # A year stretched to 15 or 18 months can still be labelled as 12, so it is held against the quarters.
    (four, read), prices = quarters(data['filed'], years[0]['end']), data.get('prices') or {}
    last = (prices.get('days') or [None])[-1]
    held, passed = newest(data['filed'], base, years[0].get('bridge'))
    sheet = held['end'] if held else base
    paid = [e for e in prices.get('events') or [] if e[1] == 'Dividend' and sheet and last and sheet < e[0] <= last[0]]
    return dict(years=years, broken=len(every) > len(years), base=base, basis=data['filed'].get('basis'), quarters=four, stretched=bool(four and years[0].get('revenue') and abs(years[0]['revenue']/four-1) > (.1 if read == 4 else .2)), shares=enlarge(shares(data['filed']), data), held=held, passed=passed, raised=placed(data, sheet) if base else [], deal=deal(data, base, sheet) if base else None, price=dict(date=last[0], close=last[1]) if last else None, paid=sum(e[2] for e in paid if e[2] is not None))


if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    from . import nse
    v = view(dict(filed=nse.detailed(sys.argv[1].upper())))
    if not v: raise SystemExit('No annual filing is stored for this company')
    for y in v['years']: print(y['end'], {k: round(x/1e7) if isinstance(x, (int, float)) else x for k, x in y.items() if k not in ('end', 'bridge')})
    print(v['shares'])
