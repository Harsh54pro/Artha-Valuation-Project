"""Book value, profit and dividends of a company's owners, for a residual income valuation.

    python -m artha.residual ITC

Companies use their NSE filings. Banks and other lenders file on a form that is not read yet, so theirs come from Yahoo's yearly statements.
Everything is for the owners of the parent. Outside shareholders of subsidiaries are left out of both profit and book value."""
from datetime import date, datetime, timedelta
import sys
from . import dcf, industry

FAR = .2


def gap(a, b): return abs(a/b-1) if a is not None and b else None


def days(a, b): return (date.fromisoformat(b)-date.fromisoformat(a)).days


def filed_year(annual, end):
    income, balance, cash = (dcf.reader(annual.get(k), end) for k in ('income', 'balance', 'cash'))
    out = dict(end=end)
    if income:
        whole, owners, others = (dcf.first(income, p) for p in (r'^Total profit \(loss\) for', r'^Profit or loss, attributable to owners', r'^Total profit or loss, attributable to non'))
        # Some filings leave the owners' line at zero beside a real profit.
        if not owners: owners = whole-(others or 0) if whole is not None else None
        kept, gone = dcf.first(income, r'^Basic earnings.*from continuing operations'), dcf.first(income, r'^Basic earnings.*from discontinued')
        paid, face = dcf.first(income, r'^Paid-up equity'), dcf.first(income, r'^Face value')
        # A business sold or split off brings a gain that will not come again. Profit is then rebuilt from the earnings per share of what is left.
        out.update(profit=kept*paid/face if gone and kept is not None and paid and face else owners, sold=bool(gone), each=kept)
    if balance:
        held = dcf.first(balance, r'^Total equity attributable to owners')
        out.update(equity=held or dcf.first(balance, r'^Total equity$'), goodwill=dcf.first(balance, r'^Goodwill'))
    if cash: out.update(dividends=dcf.first(cash, r'^Dividends paid'))
    return out


def yahoo_years(vendor, rate):
    """The same from Yahoo's yearly statements, in rupees."""
    tables = {k: ((vendor or {}).get(k) or {}).get('annual') for k in ('income', 'balance', 'cash')}
    if not tables['income'] or not tables['balance'] or not rate: return []
    def one(k, name, end):
        t = tables[k]
        row = next((r for r in t['rows'] if r[1] == name), None) if t and end in t['cols'] else None
        v = row[2+t['cols'].index(end)] if row else None
        return v*rate if v is not None and 'Number' not in name else v
    out = []
    for end in tables['balance']['cols']:
        y = dict(end=end, equity=one('balance', 'Common Stock Equity', end), profit=one('income', 'Net Income Common Stockholders', end), count=one('balance', 'Ordinary Shares Number', end), goodwill=one('balance', 'Goodwill And Other Intangible Assets', end), sold=False)
        paid = one('cash', 'Cash Dividends Paid', end)
        y['dividends'] = abs(paid) if paid is not None else None
        if y['equity'] is not None: out.append(y)
    return out


def ahead(rows, base):
    """The two forecasts for the years right after a balance sheet."""
    out = []
    for n in (1, 2):
        hit = next((r for r in rows or [] if r.get('end') and r.get('average') is not None and abs(days(base, r['end'])-365*n) <= 45), None)
        if not hit: break
        out.append(hit)
    return out


def view(data, own=None, lender=False, averages=None):
    """What the page needs, or why the method cannot be used."""
    info, filed, prices = data.get('profile') or {}, data.get('filed') or {}, data.get('prices') or {}
    annual, last = filed.get('annual') or {}, (prices.get('days') or [None])[-1]
    rate = {'INR': 1}.get(info.get('financialCurrency'))
    use = not lender and annual.get('income') and annual.get('balance')
    if use:
        ends = [c['end'] for c in annual['balance']['cols']]
        years, source, shares = dcf.run([filed_year(annual, e) for e in ends]), (filed.get('basis') or '')+' accounts filed with NSE', dcf.shares(filed)
    else: years, source, shares = dcf.run(yahoo_years(data.get('vendor'), rate)), 'Yahoo’s yearly statements', None
    if not years or years[0].get('equity') is None: return dict(why='No yearly balance sheet could be read, so there is no book value to start from.')
    base = years[0]
    for y, b in zip(years, years[1:]+[None]):
        y['roe'] = y['profit']/b['equity'] if b and y.get('profit') is not None and b.get('equity') and b['equity'] > 0 else None
        # What moved book value besides profit kept: share issues, buybacks, and gains that skip the income statement.
        y['other'] = y['equity']-b['equity']-y['profit']+y['dividends'] if b and all(v is not None for v in (y.get('profit'), y.get('dividends'), y.get('equity'), b.get('equity'))) else None

    if use: count = shares['count']*(shares.get('dilution') or 1) if shares else None
    else:
        count, ratio = base.get('count'), 1
        for e in prices.get('events') or []:
            if e[1] == 'Split' and e[0] > base['end'] and e[2]: ratio *= e[2]
        # Yahoo usually restates old share counts for a later split or bonus issue, but not always. Last year's earnings per share tell which.
        told = ahead((data.get('estimates') or {}).get('eps'), base['end'])
        seen = (told[0].get('before') if told else None) or info.get('trailingEps')
        if ratio != 1 and count and seen and base.get('profit') and abs(base['profit']/(count*ratio)-seen) < abs(base['profit']/count-seen): count *= ratio
    if not count: return dict(why='The number of shares could not be read.')
    paid = [e for e in prices.get('events') or [] if e[1] == 'Dividend' and last and base['end'] < e[0] <= last[0]]
    # Shares sold to large investors since the balance sheet add both cash and shares.
    def with_new(equity, held, after, counted): return (equity+sum(r['cash'] for r in dcf.placed(data, after)))/(held+sum(r['count'] for r in dcf.placed(data, counted)))
    book, told, moved = base['equity']/count, ahead((data.get('estimates') or {}).get('eps'), base['end']), None

    # Yahoo's statements can follow another country's rules, as for banks that also report in the United States. Analysts follow the Indian accounts.
    now, stamp = info.get('bookValue'), info.get('mostRecentQuarter')
    quarter = (datetime(1970, 1, 1)+timedelta(seconds=stamp)).date().isoformat() if stamp else None
    if not use and now and told:
        spent = min(1, max(0, days(base['end'], quarter)/365)) if quarter else .5
        back = now-told[0]['average']*spent+sum(e[2] or 0 for e in paid if not quarter or e[0] <= quarter)
        if gap(back, book) > FAR: moved, book = dict(statement=book, now=now, quarter=quarter), back

    # Yahoo's latest book value already has any issue up to its own date.
    after = moved['quarter'] or base['end'] if moved else base['end']
    fresh, book = dcf.placed(data, after), with_new(book*count, count, after, after if moved or not shares else shares['end'])

    # Forecasts can be for the parent company alone. Their growth is then used on the group's own profit.
    each, alone = base['profit']/count if base.get('profit') is not None else None, None
    parent = ((data.get('standalone') or {}).get('annual') or {}).get('income')
    if use and told and told[0].get('before') and each and parent:
        find = dcf.reader(parent, base['end'])
        single = dcf.first(find, r'^Basic earnings.*from continuing operations') if find else None
        if single and gap(told[0]['before'], single) < .06 and gap(told[0]['before'], each) > .08: alone = single
    fit = [dict(end=r['end'], average=each*r['average']/told[0]['before'] if alone else r['average'], analysts=r.get('analysts')) for r in told]

    place = next(((r, v) for r in ('India', 'Emerging', 'Global') if (row := (((averages or {}).get('tables') or {}).get(own) or {}).get(r)) and row['firms'] >= 10 and (v := row['values'].get('Return on equity')) is not None and 0 < v < .6), None)
    stretched = bool((data.get('dcf') or {}).get('stretched'))
    if stretched: base.update(roe=None, profit=None, other=None)
    # Dividends in the last year of prices, for when the accounts do not give enough years.
    recent = sum(e[2] or 0 for e in prices.get('events') or [] if e[1] == 'Dividend' and 0 <= days(e[0], last[0]) < 365) if last else None
    return dict(recent=recent, trailing=info.get('trailingEps'), years=years, raised=fresh, base=base['end'], book=book, count=count, source=source, moved=moved, told=fit, before=told[0].get('before') if told else None, each=each, alone=alone, stretched=stretched, lender=lender, paid=sum(e[2] for e in paid if e[2] is not None),
        price=dict(date=last[0], close=last[1]) if last else None, industry=dict(name=own, region=place[0], roe=place[1]) if place else None)


if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    from . import company
    d = (company.payload(sys.argv[1].upper())['data'] or {}).get('residual')
    if not d: raise SystemExit('Open the company on the site first')
    if d.get('why'): raise SystemExit(d['why'])
    c = lambda x: None if x is None else round(x/1e7)
    print(d['source'], 'book a share', round(d['book'], 1), 'shares', c(d['count']), 'last EPS', d['each'], 'moved', d['moved'], 'alone', d['alone'], 'told', d['told'], 'industry', d['industry'], 'paid', d['paid'])
    for y in d['years']: print(y['end'], {k: c(y.get(k)) for k in ('equity', 'profit', 'dividends', 'other', 'goodwill')}, 'ROE', y['roe'] and round(y['roe'], 3), 'sold' if y['sold'] else '')
