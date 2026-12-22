"""The businesses inside a group, from the segment note of its NSE filings, with the figures a sum of the parts needs.

    python -m artha.parts ITC

Only four quarters in a row that add up to the filed totals are used. Nothing is spread, estimated or carried forward."""
from datetime import date
from difflib import SequenceMatcher
import re, sys
from . import capital, dcf, industry

TAKEN = re.compile(r'inter.?segment|intra.?segment|eliminat|^less\b|exceptional', re.I)
SHARED = re.compile(r'un-? ?alloc|\bcorporate\b(?!.*\b(bank|lend|loan|finance))', re.I)
ENDED = re.compile(r'discontinued', re.I)
REGION = re.compile(r'americas?\b|europe|asia|africa|\bindia\b|\bu\.?k\b|\bu\.?s\.?a?\b|rest of (the )?world|middle east|domestic|overseas|international|export|\bemea\b|\bapac\b|australia|china|japan|canada|germany|outside|within', re.I)
CLIENT = re.compile(r'bfsi|bank|financ|insur|health|life scien|manufactur|retail|consumer|communicat|telecom|media|energy|utilit|resource|hi-? ?tech|travel|hospitality|transport|technology compan|public serv|emerging', re.I)
LENDER = re.compile(r'financ|lending|nbfc|credit|\bbank|\bloans?\b', re.I)
SERVES = ('Computer Services', 'Software (System & Application)', 'Information Services')
# The first rule that fits a segment's name gives the closest of Damodaran's industries. The reader can change it.
RULES = [(re.compile(p, re.I), n) for p, n in [
    (r'cigar|tobacco|bidi', 'Tobacco'), (r'\bo2c\b|oil to chem|refin|downstream', 'Oil/Gas (Integrated)'), (r'explor|upstream|\boil (and|&) gas', 'Oil/Gas (Production and Exploration)'), (r'hotel|hospitality|resort', 'Hotel/Gaming'), (r'paper|pulp', 'Paper/Forest Products'), (r'packag', 'Packaging & Container'), (r'cement|concrete|building (material|product)', 'Construction Supplies'),
    (r'\btiles?\b|plywood|laminate|sanitary|\bpipes?\b', 'Building Materials'), (r'insurance', 'Insurance (General)'), (r'asset management|wealth|investment', 'Investments & Asset Management'), (r'broking|brokerage|capital market', 'Brokerage & Investment Banking'),
    (r'financ|lending|nbfc|credit|leasing', 'Financial Svcs. (Non-bank & Insurance)'), (r'\bbank', 'Bank (Money Center)'), (r'tractor|farm equip|machine|pumps?\b|compressor|industrial product', 'Machinery'), (r'fertili[sz]er|petrochem|caustic|soda|chlor|basic chem', 'Chemical (Basic)'),
    (r'agro.?chem|crop (care|protect)|pesticide|chemical|paint|coating|pigment|adhesive|fluor|carbon black', 'Chemical (Specialty)'), (r'pharma|formulation|\bdrugs?\b|\bapis?\b|generics|biosimilar|vaccine', 'Drugs (Pharmaceutical)'), (r'diagnost|patholog', 'Healthcare Support Services'), (r'hospital|health', 'Hospitals/Healthcare Facilities'),
    (r'\bfoods?\b|fmcg|dairy|edible|sugar|bakery|snack|biscuit|confection', 'Food Processing'), (r'liquor|spirits|beer|wine|alcohol', 'Beverage (Alcoholic)'), (r'beverage|juice|\btea\b|coffee', 'Beverage (Soft)'), (r'agri|\bcrops?\b|seeds?\b|plantation|farm', 'Farming/Agriculture'),
    (r'consumer care|personal care|home care|household|skin|beauty|soap|detergent|hygiene', 'Household Products'), (r'durable|appliance|air condition|cooling|refrigerat|television', 'Electronics (Consumer & Office)'), (r'quick service|restaurant', 'Restaurant/Dining'),
    (r'e-?commerce', 'Retail (General)'), (r'retail', 'Retail (General)'), (r'renewable|solar|wind\b|green', 'Green & Renewable Energy'), (r'switchgear|cable|wires?\b|lighting|fixture|electrical|transformer|electrification|smart infra|\bmotors?\b.*\bgenerat', 'Electrical Equipment'),
    (r'tyre|\btires?\b|rubber', 'Rubber& Tires'), (r'auto\w* (comp|part|ancill)|component|bearing|batter', 'Auto Parts'), (r'vehicle|automotive|automobile|two.?wheel|motorcycle|\bcars?\b', 'Auto & Truck'), (r'defen[cs]e|aerospace', 'Aerospace/Defense'), (r'airline|aviation|air transport', 'Air Transport'),
    (r'\bports?\b|shipping|shipbuild|marine', 'Shipbuilding & Marine'), (r'rail|metro', 'Transportation (Railroads)'), (r'logistic|transport|airport|supply chain', 'Transportation'), (r'real estate|realty|propert|residential|housing', 'Real Estate (Development)'), (r'construct|\bepc\b|engineering|infrastructure|\broads?\b|project', 'Engineering/Construction'),
    (r'\bgas\b', 'Oil/Gas Distribution'), (r'coal', 'Coal & Related Energy'), (r'\bpower\b|electricity|thermal|transmission|energy', 'Power'), (r'steel|\biron\b', 'Steel'),
    (r'alumin|copper|zinc|\bmetal|mining|mineral', 'Metals & Mining'), (r'textile|apparel|garment|yarn|fabric|denim|fib(re|er)', 'Apparel'), (r'footwear|shoe', 'Shoe'), (r'jewel|watch|eyewear|eyecare', 'Retail (Special Lines)'), (r'film|entertain|music|gaming', 'Entertainment'), (r'media|broadcast', 'Broadcasting'),
    (r'publish|newspaper|printing', 'Publishing & Newspapers'), (r'educat|learning', 'Education'), (r'digital services|telecom|mobile services|broadband', 'Telecom. Services'), (r'semiconductor', 'Semiconductor'), (r'electronic', 'Electronics (General)'), (r'software|information tech|\bit\b|digital', 'Computer Services'), (r'plastic|polymer|film', 'Packaging & Container')]]
OTHER = re.compile(r'^(all )?others?\b|miscellan|^other |unspecified|diversified|industrial business|consumer services', re.I)
MIXED = 'Total Market (without financials)'
FEW, LEAST, MOST = 10, 3, 60


def tidy(label):
    """The name without the numbering and dashes that change from one filing to the next."""
    name = re.sub(r'^\s*(\(?[a-z0-9ivx]{1,3}\s?[).]\s*|[-–•*]+\s*)+', '', label, flags=re.I).strip(' *:-$#@^~')
    # Some file the name inside a letter, as in Segment - A (Cooling Products).
    inner = re.match(r'segment\s*[-–:]?\s*[a-z0-9]\s*[-–:(]+\s*(.{3,}?)\s*\)?$', name, re.I)
    return re.sub(r'\s+', ' ', inner[1] if inner else name)


def key(label): return re.sub(r'[^a-z0-9]', '', tidy(label).lower().replace('&', 'and'))


def blocks(table):
    """The segment form split into its four lists. The same names repeat in each, so a line is known only by the list it sits in."""
    out, name = dict(revenue=[], result=[], assets=[], liabilities=[]), None
    for r in table['rows']:
        if r['role'] == 'heading':
            t = r['label'].lower()
            name = 'revenue' if t.startswith('segment revenue') else 'result' if t.startswith('segment result') else 'assets' if re.match(r'segment assets?$', t) else 'liabilities' if re.match(r'segment liabilit', t) else name
        elif name: out[name].append(r)
    return out


def quarter(split, at):
    """One period: each segment's figures, what was taken off between them, and the totals filed beside them."""
    out = dict(segments={}, names={}, gaps=[])
    for part, rows in split.items():
        total, run, ended = None, 0, False
        for r in rows:
            v, label = r['values'][at], r['label']
            if v is None: continue
            low = label.lower()
            if r['role'] == 'total' or re.match(r'total (segment|profit)', low):
                if total is None: total = v
                ended = True; continue
            if ended or re.match(r'(i+\. )?(finance cost|other unalloc)|revenue from operations|profit before tax|un-?allocable (assets|liabilit)|net segment', low):
                k = 'finance' if 'finance cost' in low else 'unallocated' if 'other unalloc' in low else 'before' if low.startswith('profit before tax') else 'sales' if low.startswith('revenue from') else 'free_assets' if re.match(r'un-?allocable assets', low) else 'free_liabilities' if re.match(r'un-?allocable liab', low) else None
                if k: out[k] = v
                ended = True; continue
            run += v
            if TAKEN.search(label): continue
            k = 'shared' if SHARED.search(label) else key(label)
            if k != 'shared': out['names'].setdefault(k, tidy(label))
            row = out['segments'].setdefault(k, {})
            row[part] = row.get(part, 0)+v
        if total is not None: out[part] = total
        if total is not None and abs(run-total) > max(.02*abs(total), 1e7) : out['gaps'].append(part)
    return out


def merge(rows):
    """Join a name spelt slightly differently in another quarter, as in Fiancial and Financial. Two names filed together are two businesses."""
    seen = {}
    for q in rows:
        for k in list(q['names']):
            if k in seen: continue
            twin = next((s for s in seen if SequenceMatcher(None, s, k).ratio() >= .88 and not any(s in r['names'] and k in r['names'] for r in rows)), None)
            seen[k] = twin or k
    for q in rows:
        q['names'] = {seen[k]: n for k, n in q['names'].items()}
        q['segments'] = {seen.get(k, k): v for k, v in q['segments'].items()}
    return rows


def match(name, own):
    """(industry, how). A plain word match, shown to the reader and easy to change."""
    if OTHER.search(name): return MIXED, 'Mixed or not described, so the average of all companies is used'
    found = next((n for p, n in RULES if p.search(name)), None)
    if found: return found, 'Matched by its name'
    return (own, 'Name not recognised, so the group’s own industry is used') if own else (MIXED, 'Name not recognised, so the average of all companies is used')


def tables(data):
    """{industry: {region: [companies, EV/EBIT, EV/sales, P/B]}}"""
    return {n: {r: [row.get('firms', 0), *(row.get('values', {}).get(k) for k in ('EV / EBIT', 'EV / sales', 'P/B'))] for r, row in regions.items()} for n, regions in data['tables'].items()}


def stop(why, **more): return dict(why=why, **more)


def view(data, own=None, lender=False, averages=None):
    """What the page needs, or the reason the method does not fit. Figures are the last four quarters added up."""
    filed = data.get('filed') or {}
    interim = filed.get('interim') or {}
    table, income = interim.get('segments'), interim.get('income')
    if lender: return stop('Banks, finance companies and insurers file their segments on a different form, which is not read yet.')
    if not table or not income: return stop('It files no segment figures with NSE. Companies that see themselves as one business do not have to, so there are no parts to value.')
    ends, newest = [c['end'] for c in table['cols']], income['cols'][0]['end']
    if (date.fromisoformat(newest)-date.fromisoformat(ends[0])).days > 100: return stop(f'It last filed segment figures for {date.fromisoformat(ends[0]):%B %Y}. They are too old to value the business today.')
    if len(ends) < 4 or not 270 <= (date.fromisoformat(ends[0])-date.fromisoformat(ends[3])).days <= 280: return stop('Four quarters in a row of segment figures are needed, and at least one is missing from its filings.')
    split = blocks(table)
    rows = merge([quarter(split, i) for i in range(len(ends))])
    use = rows[:4]
    names = {}
    for q in use:
        for k, n in q['names'].items(): names.setdefault(k, n)
    live = [k for k in names if any((q['segments'].get(k) or {}).get('result') or (q['segments'].get(k) or {}).get('revenue') for q in use)]
    # A business that was sold or closed is outside the group's own profit, so it must not be in the segments either.
    ended = [k for k in live if ENDED.search(names[k])]
    live = [k for k in live if k not in ended]
    if len(live) < 2: return stop('It reports only one business, so there is nothing to add up.')
    labels = [names[k] for k in live]
    if sum(bool(REGION.search(n)) for n in labels)*2 >= len(labels): return stop('Its segments are regions, not businesses: '+', '.join(labels)+'. The same work is done in each, so one multiple fits them all and the DCF and Comparables tabs already do that.', labels=labels)
    if own in SERVES and sum(bool(CLIENT.search(n)) for n in labels)*2 >= len(labels): return stop('Its segments are groups of customers, not separate businesses: '+', '.join(labels)+'. It sells the same services to each, so one multiple fits them all and the DCF and Comparables tabs already do that.', labels=labels)
    if any('result' in q['gaps'] for q in use) or any('result' not in q for q in use): return stop('Its segment profits do not add up to the total it filed, so they cannot be relied on.')

    for q in use:
        q['result'] -= sum((q['segments'].get(k) or {}).get('result') or 0 for k in ended)
        if q.get('sales'): q['sales'] -= sum((q['segments'].get(k) or {}).get('revenue') or 0 for k in ended)
    span = lambda k, part, qs: [v for q in qs if (v := (q['segments'].get(k) or {}).get(part)) is not None]
    whole = lambda k, part, qs: sum(v) if (v := span(k, part, qs)) else None
    out = []
    for k in live:
        held = use[0]['segments'].get(k) or {}
        assets, owed = held.get('assets'), held.get('liabilities')
        year_ago = rows[4:6] if len(ends) >= 6 and 360 <= (date.fromisoformat(ends[0])-date.fromisoformat(ends[4])).days <= 370 else []
        # Half-years are compared only when the business was reported in all four quarters involved.
        now, then = span(k, 'result', use[:2]), span(k, 'result', year_ago)
        four = span(k, 'result', use)
        # One quarter against the other three, and larger than all of them, is usually a one-off.
        odd = next((dict(end=ends[i], value=v) for i, v in enumerate(four) if len(four) == 4 and all(v*w < 0 for j, w in enumerate(four) if j != i) and abs(v) > abs(sum(four)-v)), None)
        used = assets-owed if assets is not None and owed is not None else None
        lends = bool(LENDER.search(names[k]) and assets and owed and assets > 0 and owed/assets > .6)
        to, how = match(names[k], own)
        out.append(dict(key=k, name=names[k], revenue=whole(k, 'revenue', use), result=whole(k, 'result', use), half=sum(now) if len(now) == 2 else None, before=sum(then) if len(then) == 2 else None, quarters=len(span(k, 'result', use)), gone=not held.get('result'), odd=odd, capital=used, lends=lends,
            industry='Financial Svcs. (Non-bank & Insurance)' if lends else to, how='A lending business, so it is valued on its own capital' if lends else how))
    out.sort(key=lambda r: -(r['result'] or 0))

    # Costs the head office keeps to itself: what the segments earn less what the group earns before other income and interest.
    lending = any(r['lends'] for r in out)
    def shared(i):
        q, f = use[i], dcf.reader(income, ends[i])
        if not f: return None
        profit, other = dcf.first(f, r'^Total profit before exceptional', r'^Total profit before tax'), dcf.first(f, r'^Other income$')
        interest = q.get('finance') if lending else dcf.first(f, r'^Finance costs')
        return q['result']-(profit+interest-(other or 0)) if profit is not None and interest is not None else None
    costs = [shared(i) for i in range(4)]
    sales = [dcf.first(f, r'^Revenue from operations') if (f := dcf.reader(income, e)) else None for e in ends[:4]]
    pair = [(q['sales'], s) for q, s in zip(use, sales) if q.get('sales') and s]
    free = [use[0].get('free_assets'), use[0].get('free_liabilities')]
    held = dcf.money(filed)
    return dict(end=ends[0], ends=ends[:4], rows=out, ended=[names[k] for k in ended], raised=sum(r['cash'] for r in dcf.placed(data, held['end'])) if held else 0, result=sum(q['result'] for q in use), shared=sum(costs) if all(c is not None for c in costs) else None, shared_half=sum(costs[:2]) if all(c is not None for c in costs[:2]) else None,
        apart=sum(a for a, _ in pair)/sum(b for _, b in pair)-1 if len(pair) == 4 else None, money=held, free=dict(assets=free[0], liabilities=free[1]) if all(v is not None for v in free) and any(free) else None, lending=lending,
        shares=dcf.enlarge(dcf.shares(filed), data), basis=filed.get('basis'), own=own, tables=tables(averages) if averages else None, dated=(averages or {}).get('updated'), few=FEW, least=LEAST, most=MOST)


if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    from . import nse
    s, d = sys.argv[1].upper(), industry.load()
    v = view(dict(filed=nse.detailed(s)), industry.match(d, s, '')[0] if d else None, averages=d)
    if v.get('why'): raise SystemExit(v['why'])
    c = lambda x: None if x is None else round(x/1e7)
    print(v['ends'], 'shared', c(v['shared']), 'sales gap', v['apart'], 'free', v['free'], {k: c(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else x for k, x in v['money'].items()})
    for r in v['rows']: print(f"{r['name'][:42]:44}", *(f'{str(c(r[k])):>8}' for k in ('revenue', 'result', 'half', 'before', 'capital')), r['quarters'], 'LENDS' if r['lends'] else '', r['industry'], '|', r['how'])
