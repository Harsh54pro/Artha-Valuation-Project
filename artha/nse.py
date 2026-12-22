"""Import NSE Ind AS results into a local, versioned store. XBRL (.xml) is preferred, the rendered page (.html) is a cross-check.

    python -m artha.nse <saved filing.xml or .html> [source URL]
    python -m artha.nse <https://nsearchives.nseindia.com/corporate/xbrl/....xml> [more links]
    python -m artha.nse --reparse          read every stored original again after a parser change

XBRL is read by nse_xbrl.py. The rendered page carries no tags, so its facts come from tables. Raw text, signs and labels
are kept as filed. A filing that fails a blocking check is stored for review but never served as current.
"""
from collections import Counter
from contextlib import closing
from datetime import date, datetime, timedelta
from decimal import Decimal
import hashlib, json, re, sqlite3, sys
import pandas as pd
import requests
from lxml import html
from .audit import CACHE, DATA, ISIN, now
from . import nse_xbrl
from .nse_xbrl import FilingError

PARSER = '3'  # rendered pages
XBRL_PARSER = 'xbrl-2'
STORE = CACHE/'filings'
MAX_BYTES = 8_000_000
URL = re.compile(r'https://nsearchives\.nseindia\.(?:com|in)/corporate/(?:ixbrl/[\w.-]+\.html|xbrl/[\w.-]+\.xml)')
SCALES = {'lakhs': 10**5, 'crores': 10**7, 'millions': 10**6, 'thousands': 10**3, 'actuals': 1}
# Rounding allowed per added line, in INR. Issuers publish to 0.01 million, or 0.01 crore when filing in crores.
STEP = {'crores': 10**5}
STATEMENTS = {'Financial Results Ind-AS': 'income', 'Statement of Asset and Liabilities': 'balance',
              'Cash flow statement, indirect': 'cash', 'Other Comprehensive Income': 'oci',
              'Format for Reporting Segme': 'segments'}
TITLES = dict(income='Profit and loss', balance='Balance sheet', cash='Cash flow',
              segments='Segments', oci='Other comprehensive income')
START, END = 'Date of start of reporting period', 'Date of end of reporting period'
AUDITED = 'Whether results are audited or unaudited'
BASIS = 'Nature of report standalone or consolidated'
NUMBER = re.compile(r'\(?-?\d[\d,]*(?:\.\d+)?\)?')

# statement, label, section -> normalized name. Labels repeat across sections, so a section must be open above
# the row when one is given. Otherwise only the first occurrence counts. The rest stays reviewable as unmapped.
CONCEPTS = {(s, l, n): c for s, l, n, c in [
    ('income', 'Revenue from operations', None, 'revenue'), ('income', 'Other income', None, 'other_income'),
    ('income', 'Total income', None, 'total_income'), ('income', 'Employee benefit expense', None, 'employee_expense'),
    ('income', 'Finance costs', None, 'finance_costs'),
    ('income', 'Depreciation, depletion and amortisation expense', None, 'depreciation_amortisation'),
    ('income', 'Total other expenses', None, 'other_expenses'), ('income', 'Total expenses', None, 'total_expenses'),
    ('income', 'Total profit before exceptional items and tax', None, 'profit_before_exceptional'),
    ('income', 'Exceptional items', None, 'exceptional_items'), ('income', 'Total profit before tax', None, 'profit_before_tax'),
    ('income', 'Current tax', None, 'current_tax'), ('income', 'Deferred tax', None, 'deferred_tax'),
    ('income', 'Total tax expenses', None, 'tax_expense'), ('income', 'Total profit (loss) for period', None, 'net_profit'),
    ('income', 'Profit or loss, attributable to owners of parent', None, 'net_profit_owners'),
    ('income', 'Paid-up equity share capital', None, 'share_capital'),
    ('income', 'Face value of equity share capital', None, 'face_value'),
    ('income', 'Basic earnings (loss) per share from continuing and discontinued operations', None, 'eps_basic'),
    ('income', 'Diluted earnings (loss) per share from continuing and discontinued operations', None, 'eps_diluted'),
    ('balance', 'Property, plant and equipment', None, 'ppe'), ('balance', 'Capital work-in-progress', None, 'cwip'),
    ('balance', 'Goodwill', None, 'goodwill'), ('balance', 'Other intangible assets', None, 'other_intangibles'),
    ('balance', 'Intangible assets under development', None, 'intangibles_in_development'),
    ('balance', 'Non-current investments', None, 'investments_noncurrent'),
    ('balance', 'Current investments', None, 'investments_current'), ('balance', 'Inventories', None, 'inventories'),
    ('balance', 'Trade receivables, non-current', None, 'receivables_noncurrent'),
    ('balance', 'Trade receivables, current', None, 'receivables_current'),
    ('balance', 'Cash and cash equivalents', None, 'cash'),
    ('balance', 'Bank balance other than cash and cash equivalents', None, 'other_bank_balances'),
    ('balance', 'Total non-current assets', None, 'noncurrent_assets'), ('balance', 'Total current assets', None, 'current_assets'),
    ('balance', 'Total assets', None, 'total_assets'), ('balance', 'Total equity', None, 'total_equity'),
    ('balance', 'Non controlling interest', None, 'noncontrolling_interest'),
    ('balance', 'Borrowings, non-current', None, 'borrowings_noncurrent'),
    ('balance', 'Borrowings, current', None, 'borrowings_current'),
    ('balance', 'Lease Liabilities', 'Non-current liabilities', 'lease_liabilities_noncurrent'),
    ('balance', 'Lease Liabilities', 'Current liabilities', 'lease_liabilities_current'),
    ('balance', 'Total Trade payable', 'Current liabilities', 'payables_current'),
    ('balance', 'Total Trade payable', 'Non-current liabilities', 'payables_noncurrent'),
    ('balance', 'Total non-current liabilities', None, 'noncurrent_liabilities'),
    ('balance', 'Total current liabilities', None, 'current_liabilities'),
    ('balance', 'Total liabilities', None, 'total_liabilities'),
    ('cash', 'Net cash flows from (used in) operating activities', None, 'cash_from_operations'),
    ('cash', 'Net cash flows from (used in) investing activities', None, 'cash_from_investing'),
    ('cash', 'Net cash flows from (used in) financing activities', None, 'cash_from_financing'),
    ('cash', 'Income taxes paid (refund)', 'Cash flows from used in operating activities', 'tax_paid_operating'),
    ('cash', 'Payments of lease liabilities', None, 'lease_payments'), ('cash', 'Dividends paid', None, 'dividends_paid'),
    ('cash', 'Purchase of property, plant and equipment', None, 'capex_ppe'),
    ('cash', 'Purchase of intangible assets', None, 'capex_intangibles'),
]}
CONCEPTS = {(s, l.lower(), n): c for (s, l, n), c in CONCEPTS.items()}  # issuers vary the case of their own lines
# Issuers add free-text lines to the balance sheet, sometimes instead of using the standard line.
CUSTOM = [(re.compile(r'right[- ]of[- ]use assets?', re.I), 'Assets', 'right_of_use_assets'),
          (re.compile(r'contract assets', re.I), 'Current assets', 'contract_assets_current'),
          (re.compile(r'trade payables?', re.I), 'Current liabilities', 'payables_current'),
          (re.compile(r'trade payables?', re.I), 'Non-current liabilities', 'payables_noncurrent')]
TOTAL = re.compile(r'Total\b|Net (cash flows|increase|profit|segment)', re.I)
# Lines that issuers may leave blank. Any other row without an amount is a heading.
LEAF = re.compile(r'Total (?!(profit or loss, attributable to|comprehensive income for the period attributable to)$)|'
                  r'.*attributable to (owners|non-controlling)|.* ratio$|i+\. |Reserves', re.I)
MISPLACED = 'Current asset amounts look out of line'
SIGN_SENSITIVE = {'capex_ppe', 'capex_intangibles'}
RENAMED = {'NIITTECH': 'COFORGE'}  # NIIT Technologies became Coforge in 2020. NSE lists both symbols' filings under COFORGE.


def text(node):
    return ' '.join(node.text_content().split())


def day(value):
    for style in ('%d-%m-%Y', '%d-%b-%Y', '%Y-%m-%d'):
        try:
            return datetime.strptime(value.split(' ')[0], style).date()
        except ValueError:
            pass
    raise FilingError(f'Unreadable date: {value[:40]!r}')


def number(value):
    """'(1,339.70)' -> Decimal('-1339.70'). Blank stays None, which is different from zero."""
    if value in ('', '-'): return None
    if not NUMBER.fullmatch(value) or value.startswith('(') != value.endswith(')'):
        raise FilingError(f'Unreadable amount: {value[:40]!r}')
    n = Decimal(value.strip('()').replace(',', ''))
    return -n if value.startswith('(') else n


def key(label):
    """Match a closing total to the heading that it closes."""
    s = re.sub(r'[^a-z ]', ' ', label.lower().replace(', non-current', '').replace(', current', ''))
    s = re.sub(r'^\s*(total|net)\s+(of\s+)?', '', s)
    return ' '.join(w.rstrip('s') for w in s.split())


def cells(tr, n):
    """Return (code, label, value texts). Values are None for a heading spanning the value columns."""
    grid = [c for c in tr.xpath('./td|./th') for _ in range(int(c.get('colspan') or 1))]
    if len(grid) <= n: return None
    label, values = grid[-n-1], grid[-n:]
    row = list(dict.fromkeys(grid))
    if label in values and len(row) > n and all(not text(c) or NUMBER.fullmatch(text(c)) for c in row[-n:]):
        label, values = row[-n-1], row[-n:]  # some cash flow rows widen the amount cell instead of the label
    code = text(grid[0]) if grid[0] is not label else ''
    return code, text(label), None if label in values else [text(c) for c in values]


def place(statement, code, label, heading, stack):
    """Update the open headings and return the path above this row. The page has no explicit hierarchy."""
    if statement == 'cash' and re.match(r'Net increase|Cash and cash equivalents cash flow', label): del stack[1:]
    elif TOTAL.match(label) and not heading:
        for i in range(len(stack)-1, -1, -1):
            if key(stack[i]) == key(label):
                del stack[i:]
                break
    if code.isdigit() and statement in ('income', 'segments'):
        if heading or (statement == 'income' and stack and stack[0] not in ('Expenses', 'Tax expense')): stack.clear()
    if heading and code in ('i', 'ii') and stack: del stack[1:]
    path = list(stack)
    if heading: stack.append(label)
    return path


def describe(statement, label, path, heading, nth, default_unit):
    """Unit, role and normalized name of a row."""
    return dict(unit='INR/share' if re.search(r'per share|^Face value', label) else 'ratio' if label.endswith('ratio') else default_unit,
        role='heading' if heading else 'total' if TOTAL.match(label) else 'line',
        concept=None if heading else next((c for (s, l, section), c in CONCEPTS.items() if (s, l) == (statement, label.lower())
            and (section in path if section else nth == 1)), None))


def read_table(statement, table, title, default_unit):
    trs = table.xpath('.//tr')
    first = next((r for r in trs if any(text(c) == START for c in r.xpath('./td|./th'))), None)
    if first is None: raise FilingError(f'{TITLES[statement]}: no reporting period')
    row = [text(c) for c in first.xpath('./td|./th')]
    n = len(row)-row.index(START)-1
    meta, rows, stack, seen = {}, [], [], Counter()
    for tr in trs:
        got = cells(tr, n)
        if not got: continue
        code, label, values = got
        if label in ('', 'Particulars', title) or code.startswith('Part ') or label.startswith('Disclosure of notes'): continue
        if label.startswith('Whether accounts are audited'): label = AUDITED
        if label in (START, END, AUDITED, BASIS):
            meta[label] = values
            continue
        heading = values is None or (not any(values) and not LEAF.match(label))
        path = place(statement, code, label, heading, stack)
        if not heading: seen[label] += 1
        rows.append(dict(statement=statement, seq=len(rows), label=label, path=path,
            **describe(statement, label, path, heading, seen[label], default_unit),
            text=[None]*n if heading else values, raw=[None]*n if heading else [number(v) for v in values]))
    if not {START, END, BASIS} <= meta.keys(): raise FilingError(f'{TITLES[statement]}: incomplete header')
    periods = [(day(a), day(b)) for a, b in zip(meta[START], meta[END])]
    if any(a > b for a, b in periods): raise FilingError(f'{TITLES[statement]}: period ends before it starts')
    return dict(rows=rows, periods=periods, basis=set(meta[BASIS]), audited=meta.get(AUDITED))


def kind(start, end):
    """Use the dates. The page's own column heading says '3 months/ 6 months' for either length."""
    days = (end-start).days+1
    return next((k for k, lo, hi in [('quarter', 88, 94), ('half-year', 180, 185), ('nine months', 272, 277),
                                     ('year', 364, 367)] if lo <= days <= hi), 'other')


def instant(row, start, end):
    """Balance dates for stock figures, None for flows over the period."""
    s, label = row['statement'], row['label']
    if s == 'cash' and label.startswith('Cash and cash equivalents cash flow'):
        return start-timedelta(days=1) if label.endswith('beginning of period') else end
    if s == 'balance' or (s == 'segments' and re.search('Segment (Asset|Liabilities)', [*row['path'], label][0])) or \
       (s == 'income' and re.match('Paid-up|Face value|Reserves', label)): return end
    return None


def parse_xbrl(content):
    """Read an XBRL filing into the same form as a page. Older files state no ISIN, so store() supplies it."""
    doc = nse_xbrl.parse(content)
    meta = dict(doc['meta'], rounding='actuals')
    if meta['basis'] not in ('Consolidated', 'Standalone'): raise FilingError('Missing reporting basis')
    if meta['isin'] and not re.fullmatch(r'INE[A-Z0-9]{9}', meta['isin']): raise FilingError('Missing or invalid ISIN')
    for k in ('fy_start', 'approved'): meta[k] = str(day(meta[k])) if meta[k] else None
    if not meta['fy_start'] or any(str(t['periods'][-1][0]) != meta['fy_start'] for t in doc['tables'].values()):
        raise FilingError('Period does not start with the fiscal year')
    for name, t in doc['tables'].items():
        seen = Counter()
        for r in t['rows']:
            heading = r.pop('heading')
            if not heading: seen[r['label']] += 1
            r.update(describe(name, r['label'], r['path'], heading, seen[r['label']], 'INR actuals'))
    return dict(meta=meta, tables=doc['tables'], scale=1, step=doc['step'], issues=doc['issues'])


def identify(doc, db, owner=None):
    """Files before 2025 give only an exchange symbol. Match it to a company already stored under its ISIN.

    A later file states both. The ISIN decides, so a wrong symbol cannot move a filing to another company.
    owner is the company whose NSE filing list named this file. It places a file that names no known company, such as one under an old symbol."""
    m, issues = doc['meta'], doc.setdefault('issues', [])
    symbol = RENAMED.get(m['symbol'], m['symbol'])
    if m['isin']:
        known = db.execute('SELECT symbol,company FROM documents WHERE isin=? ORDER BY id LIMIT 1', (m['isin'],)).fetchone()
        if known and known['symbol'] != symbol:
            issues.append(f'This file gives the NSE symbol {symbol or "(blank)"}, but its ISIN belongs to {known["company"]} ({known["symbol"]}). '
                          f'It was filed under {known["symbol"]}.')
            m['symbol'] = known['symbol']
        elif not known and owner and symbol != owner['symbol']:
            issues.append(f'This file gives the NSE symbol {symbol or "(blank)"}. NSE lists it under {owner["symbol"]}, so it was filed there.')
            m['symbol'] = owner['symbol']
        return
    known = db.execute('SELECT isin,company FROM documents WHERE symbol=? ORDER BY period_end DESC LIMIT 1', (symbol,)).fetchone()
    if owner and symbol != owner['symbol'] and not known:
        known = db.execute('SELECT isin,company FROM documents WHERE symbol=? ORDER BY period_end DESC LIMIT 1', (owner['symbol'],)).fetchone() or owner
        symbol = owner['symbol']
    known = known or owner
    if not known: raise FilingError(f'This older file states no ISIN. Import a filing from March 2025 or later for {symbol or "the company"} first')
    was = f' (then {m["symbol"]})' if symbol != m['symbol'] else ''
    issues.append(f'This file states no ISIN. It was matched to {known["company"]} by the NSE symbol {symbol}{was} and carries its current ISIN.')
    m.update(isin=known['isin'], company=known['company'], symbol=symbol)


def parse(content):
    """Read one filing. Raises FilingError instead of guessing units, periods or identity."""
    if not content.strip(): raise FilingError('Empty file')
    if len(content) > MAX_BYTES: raise FilingError('File too large')
    try:
        root = html.fromstring(content, parser=html.HTMLParser(encoding='utf-8', no_network=True))
    except Exception:
        raise FilingError('Not an HTML document') from None
    info, tables = {}, {}
    for table in root.xpath('//table'):
        # 2025 forms put the title inside the table and state the unit once, with the currency.
        heads = [text(h) for h in table.xpath('.//h3')] or [text(h) for h in table.xpath('preceding::h3')]
        titles = [h for h in heads if not h.startswith('Amount in')]
        title = titles[-1] if titles else ''
        if title == 'General information about company' and not info:
            for tr in table.xpath('.//tr'):
                pair = [text(c) for c in tr.xpath('./td|./th')]
                if len(pair) == 2: info[pair[0]] = pair[1]
        name = next((v for k, v in STATEMENTS.items() if title.startswith(k)), None)
        if not name: continue
        if name in tables: raise FilingError(f'{TITLES[name]} appears twice')
        scale = re.fullmatch(r'Amount in \((\w+)\)', heads[-1])
        tables[name] = (table, title, scale and scale.group(1).lower())
    if not info or 'income' not in tables: raise FilingError('Not an NSE integrated Ind AS filing')
    isin, currency = info.get('ISIN', ''), re.fullmatch(r'INR(?: \(in (\w+)\))?', info.get('Description of presentation currency', ''))
    if not re.fullmatch(r'INE[A-Z0-9]{9}', isin): raise FilingError('Missing or invalid ISIN')
    if not currency: raise FilingError('Presentation currency is not INR')
    stated = currency.group(1)
    rounding = (stated or info.get('Level of rounding used in financial results', '')).lower()
    if rounding not in SCALES: raise FilingError(f'Missing or unknown unit: {rounding or "blank"}')
    basis = info.get(BASIS)
    if basis not in ('Consolidated', 'Standalone'): raise FilingError('Missing reporting basis')
    parsed = {}
    for name, (table, title, scale) in tables.items():
        if scale != rounding and (scale or not stated): raise FilingError(f'{TITLES[name]}: unit {scale or "missing"} does not match {rounding}')
        parsed[name] = read_table(name, table, title, 'INR '+rounding)
        if parsed[name]['basis'] != {basis}: raise FilingError(f'{TITLES[name]}: reporting basis does not match')
    ends = {e for t in parsed.values() for _, e in t['periods']}
    if len(ends) != 1: raise FilingError('Statements have mismatched period ends')
    # The year-to-date column must start with the fiscal year. Balance and cash tables carry only that column.
    fy = day(info.get('Date of start of financial year', ''))
    if any(t['periods'][-1][0] != fy for t in parsed.values()): raise FilingError('Period does not start with the fiscal year')
    meta = dict(isin=isin, symbol=info.get('NSE Symbol'), company=info.get('Name of company'), basis=basis,
        fy_start=str(fy), period_end=str(ends.pop()), rounding=rounding,
        reporting=info.get('Reporting Quarter') or info.get('Reporting Type'),
        audited=parsed['income']['audited'][-1] if parsed['income']['audited'] else None,
        approved=str(day(info.get('Date of board meeting when results were approved', ''))))
    return dict(meta=meta, tables=parsed, scale=SCALES[rounding])


def facts(doc):
    out = []
    for name, t in doc['tables'].items():
        for row in t['rows']:
            if row['role'] == 'heading': continue
            dated = {}
            for (start, end), raw, shown in zip(t['periods'], row['raw'], row['text']):
                at = instant(row, start, end)
                period = (None, str(at), 'instant') if at else (str(start), str(end), kind(start, end))
                if period in dated and None not in (raw, dated[period][0]) and raw != dated[period][0]:
                    raise FilingError(f'{row["label"]}: two values for {period[1]}')
                if period not in dated or dated[period][0] is None: dated[period] = (raw, shown)
            scale = doc['scale'] if row['unit'] == 'INR '+doc['meta']['rounding'] else 1
            for (start, end, k), (raw, shown) in dated.items():
                out.append(dict(statement=name, seq=row['seq'], concept=row['concept'], period_start=start, period_end=end,
                    period_type=k, raw_text=shown, raw=None if raw is None else float(raw), unit=row['unit'],
                    value=None if raw is None else float(raw*scale)))
    return out


# ---- Checks. Amounts are compared in the filing's own unit. ----
OUTFLOW = re.compile(r'Purchase|Payment|Repayment|Cash payment|Other cash payments|Dividends paid|Interest paid|'
                     r'Income taxes paid|Cash flows used in|Cash advances')
DEDUCTED = re.compile(r'Adjustments for (dividend|interest) income')


def validate(doc):
    checks, issues, T = [], list(doc.get('issues', [])), doc['tables']
    step = Decimal(doc.get('step') or STEP.get(doc['meta']['rounding'], 10**4))/doc['scale']
    money = lambda n: f'{"-" if n < 0 else ""}₹{abs(n)*doc["scale"]/10**7:,.2f} crore'
    balance = T['balance']['rows'] if 'balance' in T else []
    for pattern, section, concept in CUSTOM:
        own = [r for r in balance if r['role'] == 'line' and pattern.fullmatch(r['label']) and section in r['path'] and r['raw'][-1]]
        standard = next((r for r in balance if r['concept'] == concept), None)
        if len(own) != 1 or (standard and standard['raw'][-1]): continue
        if standard:
            standard['concept'] = None
            issues.append(f'{own[0]["label"]} ({section.lower()}) uses the company\'s own line, {money(own[0]["raw"][-1])}. The standard line is zero.')
        own[0]['concept'] = concept

    def find(statement, label, nth=1):
        hits = [r for r in T[statement]['rows'] if r['label'] == label and r['role'] != 'heading'] if statement in T else []
        if not hits and label.startswith('Total of other '):  # 2025 forms carry one line and no separate total
            return find(statement, label.replace('Total of other', 'Other'), nth)
        return hits[nth-1] if len(hits) >= nth else None

    def between(statement, heading, total):
        """Lines listed under a heading, up to its total."""
        rows = T[statement]['rows']
        a = next((i for i, r in enumerate(rows) if r['label'] == heading and r['role'] == 'heading'), None)
        b = next((i for i, r in enumerate(rows) if a is not None and i > a and r['label'] == total), None)
        return [r for r in rows[a+1:b] if r['role'] == 'line'] if b else []

    def check(name, statement, terms, total, blocking=True):
        """terms: [(sign, row or None)]. A blank term is nil, but a missing row or a blank total cannot pass."""
        for i, (start, end) in enumerate(T[statement]['periods']):
            row = dict(name=name, statement=statement, period=kind(start, end), blocking=blocking)
            if not terms or total is None or any(r is None for _, r in terms) or total['raw'][i] is None:
                row.update(result='missing', difference=None)
            else:
                diff = sum(s*(r['raw'][i] or 0) for s, r in terms)-total['raw'][i]
                row.update(result='pass' if abs(diff) <= step*len(terms) else 'fail', difference=float(diff))
            checks.append(row)

    def lines(s, *labels):
        return [(-1 if l.startswith('-') else 1, find(s, *(l.lstrip('-').split('#')[0:1]), int((l.split('#')+['1'])[1]))) for l in labels]

    def tie(name, a, b):
        """The same figure in two statements, using the year-to-date column of each."""
        if None in (a, b) or None in (a['raw'][-1], b['raw'][-1]): return
        diff = a['raw'][-1]-b['raw'][-1]
        checks.append(dict(name=name, statement=a['statement'], period='year to date', blocking=False,
                           result='pass' if abs(diff) <= step else 'fail', difference=float(diff)))

    I = lambda *l: lines('income', *l)
    one = lambda s, l: find(s, l)
    check('Revenue + other income = total income', 'income', I('Revenue from operations', 'Other income'), one('income', 'Total income'))
    check('Expense lines = total expenses', 'income', I('Cost of materials consumed', 'Purchases of stock-in-trade',
        'Changes in inventories of finished goods, work-in-progress and stock-in-trade', 'Employee benefit expense', 'Finance costs',
        'Depreciation, depletion and amortisation expense', 'Total other expenses'), one('income', 'Total expenses'))
    other = between('income', 'Other Expenses', 'Total other expenses')
    if other:
        # The total itself is tied to total expenses and profit above and below, so a gap here is in the breakdown only.
        whole = one('income', 'Total other expenses')
        check('Itemised other expenses = total', 'income', [(1, r) for r in other], whole, False)
        if checks[-1]['result'] == 'fail':
            issues.append(f'The itemised other expenses add up to {money(sum(r["raw"][-1] or 0 for r in other))}, not the stated total of '
                          f'{money(whole["raw"][-1])}. The total agrees with total expenses and profit, so the breakdown is incomplete.')
    check('Income − expenses = profit before exceptional items', 'income', I('Total income', '-Total expenses'),
          one('income', 'Total profit before exceptional items and tax'))
    check('Exceptional items → profit before tax', 'income', I('Total profit before exceptional items and tax', 'Exceptional items'),
          one('income', 'Total profit before tax'))
    check('Current + deferred tax = tax expense', 'income', I('Current tax', 'Deferred tax'), one('income', 'Total tax expenses'))
    check('Profit before tax − tax = net profit (continuing)', 'income', I('Total profit before tax', '-Total tax expenses',
        'Net movement in regulatory deferral account balances related to profit or loss and the related deferred tax movement'),
          one('income', 'Net Profit Loss for the period from continuing operations'))
    check('Continuing + discontinued + associates = net profit', 'income', I('Net Profit Loss for the period from continuing operations',
        'Net profit (loss) from discontinued operation after tax',
        'Share of profit (loss) of associates and joint ventures accounted for using equity method'), one('income', 'Total profit (loss) for period'))
    owners, minority, net_profit = (one('income', l) for l in ('Profit or loss, attributable to owners of parent',
        'Total profit or loss, attributable to non-controlling interests', 'Total profit (loss) for period'))
    if owners and any(owners['raw']):
        check('Owners + non-controlling interests = net profit', 'income', [(1, owners), (1, minority)], net_profit, False)
        if any(c['result'] == 'fail' for c in checks if c['name'].startswith('Owners +')):
            owners['concept'] = None
            whole, split = one('income', 'Total Comprehensive Income for the period'), owners['raw'][-1]+((minority or owners)['raw'][-1] or 0)
            same = whole and whole['raw'][-1] is not None and abs(whole['raw'][-1]-split) <= 2*step
            issues.append(f'Profit split between owners and non-controlling interests totals {money(split)}, not net profit of '
                          f'{money(net_profit["raw"][-1] or 0)}.' + (' It matches total comprehensive income instead.' if same else '') +
                          ' Owners\' profit left unmapped.')
    if 'balance' in T:
        B = lambda *l: lines('balance', *l)
        for name, terms, total in [
            ('Non-current assets add up', B('Property, plant and equipment', 'Capital work-in-progress', 'Investment property', 'Goodwill',
                'Other intangible assets', 'Intangible assets under development', 'Biological assets other than bearer plants',
                'Investments accounted for using equity method', 'Total non-current financial assets', 'Deferred tax assets (net)',
                'Total of other non-current assets'), 'Total non-current assets'),
            ('Current financial assets add up', B('Current investments', 'Trade receivables, current', 'Cash and cash equivalents',
                'Bank balance other than cash and cash equivalents', 'Loans, current', 'Total of other current financial assets'),
                'Total current financial assets'),
            ('Current assets add up', B('Inventories', 'Total current financial assets', 'Current tax assets (net)',
                'Total of other current assets'), 'Total current assets'),
            ('Total assets add up', B('Total non-current assets', 'Total current assets', 'Non-current assets classified as held for sale',
                'Regulatory deferral account debit balances and related deferred tax Assets'), 'Total assets'),
            ('Equity adds up', B('Equity share capital', 'Other equity', 'Non controlling interest'), 'Total equity'),
            ('Non-current liabilities add up', B('Total non-current financial liabilities', 'Provisions, non-current',
                'Deferred tax liabilities (net)', 'Deferred government grants, Non-current', 'Total of other non-current liabilities'),
                'Total non-current liabilities'),
            ('Current liabilities add up', B('Total current financial liabilities', 'Total of other current liabilities',
                'Provisions, current', 'Current tax liabilities (Net)', 'Deferred government grants, Current'), 'Total current liabilities'),
            ('Assets = equity + liabilities', B('Total equity', 'Total liabilities'), 'Total assets')]:
            check(name, 'balance', terms, one('balance', total))
    if 'cash' in T:
        C = lambda *l: lines('cash', *l)
        flow = 'Net cash flows from (used in) %s activities'
        net = 'Net increase (decrease) in cash and cash equivalents'
        for part in ('investing', 'financing'):
            check(f'{part.capitalize()} lines = net {part} cash', 'cash', [(-1 if OUTFLOW.match(r['label']) else 1, r)
                for r in between('cash', f'Cash flows from used in {part} activities', flow % part)], one('cash', flow % part), False)
        check('Adjustments add up', 'cash', [(-1 if DEDUCTED.match(r['label']) else 1, r) for r in between('cash',
            'Adjustments for reconcile profit (loss)', 'Total adjustments for reconcile profit (loss)')],
            one('cash', 'Total adjustments for reconcile profit (loss)'), False)
        rows = T['cash']['rows']
        a, b = (next((i for i, r in enumerate(rows) if r['label'] == l), None) for l in
                ('Net cash flows from (used in) operations', flow % 'operating'))
        if a is not None and b:
            check('Profit before tax + adjustments = cash from operations', 'cash', C('Profit before tax',
                  'Total adjustments for reconcile profit (loss)'), rows[a], False)
            check('Tax, interest and dividends → net operating cash', 'cash', [(1, rows[a])]+[(-1 if OUTFLOW.match(r['label']) else 1, r)
                  for r in rows[a+1:b] if r['role'] == 'line'], rows[b], False)
        check('Operating + investing + financing = net change', 'cash', C(*(flow % p for p in ('operating', 'investing', 'financing'))),
              one('cash', net+' before effect of exchange rate changes'))
        check('Currency effect → net change', 'cash', C(net+' before effect of exchange rate changes',
              'Effect of exchange rate changes on cash and cash equivalents'), one('cash', net))
        check('Opening cash + change = closing cash', 'cash', C('Cash and cash equivalents cash flow statement at beginning of period', net),
              one('cash', 'Cash and cash equivalents cash flow statement at end of period'))
        tie('Profit before tax: cash flow = profit and loss', one('cash', 'Profit before tax'), one('income', 'Total profit before tax'))
        tie('Closing cash: cash flow = balance sheet', one('cash', 'Cash and cash equivalents cash flow statement at end of period'),
            one('balance', 'Cash and cash equivalents'))
        closing_, held, bank = (one('cash', 'Cash and cash equivalents cash flow statement at end of period'), one('balance', 'Cash and cash equivalents'),
                                one('balance', 'Bank balance other than cash and cash equivalents'))
        if closing_ and held and bank and None not in (closing_['raw'][-1], held['raw'][-1], bank['raw'][-1]) and \
           abs(closing_['raw'][-1]-bank['raw'][-1]) <= step < abs(closing_['raw'][-1]-held['raw'][-1]):
            # Either two labels are swapped or every amount sits a line too low. Only the signed statements can tell, so nothing nearby is trusted.
            issues.append(f'{MISPLACED}. The cash flow statement closes at {money(closing_["raw"][-1])}, which the balance sheet gives as other bank '
                          f'balances. It gives cash as {money(held["raw"][-1])}. Trade receivables, cash and other bank balances left unmapped until confirmed.')
            for r in T['balance']['rows']:
                if r['concept'] == 'receivables_current': r['concept'] = None
            held['concept'] = bank['concept'] = None
        lease, older = one('cash', 'Payments of lease liabilities'), one('cash', 'Payments of finance lease liabilities')
        if lease and older and any(older['raw']) and not any(lease['raw']):
            lease['concept'], older['concept'] = None, 'lease_payments'
            issues.append(f'Lease payments of {money(older["raw"][-1])} were filed on the older finance lease line.')
        # A receipt or payment line already states its direction. A negative amount contradicts it.
        odd = {r['label']: r for r in T['cash']['rows'] if r['role'] == 'line' and (r['raw'][-1] or 0) < 0 and
               re.match(r'Proceeds|Purchase|Payments? |Repayments|Cash receipts|Dividends|Interest (paid|received)', r['label'])}
        buy, sell = (odd.pop(x+' of property, plant and equipment', None) for x in ('Purchase', 'Proceeds from sales'))
        if buy and sell:
            issues.append(f'Property purchase and sale labels look swapped. Filed as purchase {money(buy["raw"][-1])} and sale proceeds '
                          f'{money(sell["raw"][-1])}. Capex is probably {money(abs(sell["raw"][-1]))}. Capex left unmapped until confirmed.')
        for r in [*odd.values(), *(r for r in (buy, sell) if r and not (buy and sell))]:
            issues.append(f'{r["label"]} is negative ({money(r["raw"][-1])}), which contradicts the label.')
        for r in T['cash']['rows']:
            if r['concept'] in SIGN_SENSITIVE and (r['raw'][-1] or 0) < 0: r['concept'] = None
    if 'segments' in T and not any(any(r['raw']) for r in T['segments']['rows']):
        issues.append('The segment table was left empty in this filing.')
    elif 'segments' in T:
        tie('Segment revenue = profit and loss revenue', one('segments', 'Revenue from operations'), one('income', 'Revenue from operations'))
    if 'oci' in T:
        tie('Other comprehensive income ties to profit and loss', one('oci', 'Total Other comprehensive income'),
            one('income', 'Other comprehensive income net of taxes'))
    prop = one('balance', 'Investment property')
    if prop and prop['raw'][-1] and not any(r['concept'] == 'right_of_use_assets' for r in balance) and \
       any((r['concept'] or '').startswith('lease_liabilities') for r in balance):
        issues.append(f'Investment property is {money(prop["raw"][-1])} and the NSE form has no right-of-use asset line. '
                      'It may hold leased assets. Confirm against the signed statements.')
    elif balance and not any(r['concept'] == 'right_of_use_assets' for r in balance) and \
            any(r['concept'] == 'lease_payments' and any(r['raw']) for r in T.get('cash', dict(rows=[]))['rows']):
        issues.append('The company pays leases, but this filing shows no right-of-use asset line. Leased assets sit inside another asset '
                      'line, so do not compare property or intangible assets with other years without the signed statements.')
    return checks, issues


def coverage(doc):
    out = {}
    for name, t in doc['tables'].items():
        lines = [r for r in t['rows'] if r['role'] != 'heading']
        used = [r for r in lines if any(r['raw'])]
        out[name] = dict(rows=len(t['rows']), headings=len(t['rows'])-len(lines), lines=len(lines), nonzero=len(used),
                         mapped=sum(bool(r['concept']) for r in used), unmapped=sum(not r['concept'] for r in used))
    return out


# ---- Storage ----
def connect():
    STORE.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STORE/'filings.db', timeout=10)
    db.row_factory = sqlite3.Row
    db.executescript('''
      CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY, isin TEXT NOT NULL, symbol TEXT, company TEXT, basis TEXT NOT NULL,
        fy_start TEXT, period_end TEXT NOT NULL, rounding TEXT, reporting TEXT, audited TEXT, approved TEXT, source TEXT, method TEXT,
        sha256 TEXT NOT NULL, content_key TEXT NOT NULL, parser TEXT NOT NULL, imported TEXT, status TEXT NOT NULL,
        checks TEXT, issues TEXT, coverage TEXT, UNIQUE(content_key, parser));
      CREATE TABLE IF NOT EXISTS lines(doc INTEGER REFERENCES documents(id), statement TEXT, seq INTEGER, label TEXT, path TEXT,
        role TEXT, concept TEXT, unit TEXT, PRIMARY KEY(doc, statement, seq));
      CREATE TABLE IF NOT EXISTS facts(doc INTEGER REFERENCES documents(id), statement TEXT, seq INTEGER, concept TEXT,
        period_start TEXT, period_end TEXT, period_type TEXT, raw_text TEXT, raw REAL, unit TEXT, value REAL,
        PRIMARY KEY(doc, statement, seq, period_type, period_end));''')
    return db


def store(content, source=None, method='file', owner=None):
    """Parse, check and save one filing. The same file, or the same facts in a re-rendered page, is saved once."""
    if source and not URL.fullmatch(source): raise FilingError('Source must be an nsearchives.nseindia.com filing link')
    sha, xbrl = hashlib.sha256(content).hexdigest(), nse_xbrl.is_xbrl(content)
    parser = XBRL_PARSER if xbrl else PARSER
    if len(content) > MAX_BYTES: raise FilingError('File too large')
    with closing(connect()) as db:
        old = db.execute('SELECT id,status FROM documents WHERE sha256=? AND parser=?', (sha, parser)).fetchone()
        if old: return dict(id=old['id'], status=old['status'], new=False)
        doc = parse_xbrl(content) if xbrl else parse(content)
        identify(doc, db, owner)
        checks, issues = validate(doc)
        rows = facts(doc)
        identity = [doc['meta'], [[f['statement'], f['seq'], f['period_end'], f['period_type'], f['raw_text']] for f in rows],
                    [[r['statement'], r['label']] for t in doc['tables'].values() for r in t['rows']]]
        content_key = hashlib.sha256(json.dumps(identity).encode()).hexdigest()
        old = db.execute('SELECT id,status FROM documents WHERE content_key=? AND parser=?', (content_key, parser)).fetchone()
        if old: return dict(id=old['id'], status=old['status'], new=False)
        status = 'failed' if any(c['blocking'] and c['result'] != 'pass' for c in checks) else 'validated'
        original = STORE/(sha+('.xml' if xbrl else '.html'))
        if not original.exists():
            tmp = original.with_suffix('.tmp')
            tmp.write_bytes(content)
            tmp.replace(original)
        record = dict(doc['meta'], source=source, method=method, sha256=sha, content_key=content_key, parser=parser, imported=now(),
                      status=status, checks=json.dumps(checks), issues=json.dumps(issues), coverage=json.dumps(coverage(doc)))
        with db:
            insert = lambda table, r: db.execute(f'INSERT INTO {table}({",".join(r)}) VALUES({",".join("?"*len(r))})', list(r.values()))
            number_ = insert('documents', record).lastrowid
            for t in doc['tables'].values():
                for r in t['rows']:
                    insert('lines', dict(doc=number_, path=json.dumps(r['path']),
                                         **{k: r[k] for k in ('statement', 'seq', 'label', 'role', 'concept', 'unit')}))
            for f in rows: insert('facts', dict(doc=number_, **f))
        return dict(id=number_, status=status, new=True)


def download(url):
    if not URL.fullmatch(url): raise FilingError('Only nsearchives.nseindia.com filing links are supported')
    try:
        r = requests.get(url, headers={'User-Agent': 'Artha-local-research/0.1', 'Accept': 'application/xml, text/html'}, timeout=(5, 20), allow_redirects=False)
    except requests.RequestException:
        raise FilingError('NSE did not respond. Save the page from your browser and import the file instead') from None
    if r.status_code != 200: raise FilingError(f'NSE returned HTTP {r.status_code}. Save the page from your browser and import the file instead')
    return r.content


# ---- Dashboard ----
RECONCILE = [('revenue', 'filings.csv', 'Revenue from operations'), ('other_income', 'filings.csv', 'Other income'),
    ('finance_costs', 'filings.csv', 'Finance costs'),
    ('depreciation_amortisation', 'filings.csv', 'Depreciation and amortisation expense'),
    ('profit_before_tax', 'filings.csv', 'Profit before tax'), ('tax_expense', 'filings.csv', 'Total tax expense'),
    ('net_profit', 'filings.csv', 'Net profit for the year'), ('total_assets', 'statement_detail.csv', 'Assets'),
    ('current_assets', 'statement_detail.csv', 'Current assets'), ('receivables_current', 'statement_detail.csv', 'Current receivables'),
    ('cash', 'statement_detail.csv', 'Cash and equivalents'), ('current_liabilities', 'statement_detail.csv', 'Current liabilities'),
    ('noncurrent_liabilities', 'statement_detail.csv', 'Non-current liabilities'), ('total_equity', 'statement_detail.csv', 'Equity'),
    ('cash_from_operations', 'statement_detail.csv', 'Operations'), ('cash_from_investing', 'statement_detail.csv', 'Investing'),
    ('cash_from_financing', 'statement_detail.csv', 'Financing'), ('capex_ppe', 'statement_detail.csv', 'Capex outflow')]


# Coforge's statements were transcribed separately. Columns are normalized names, INR million, one row per period, from that period's own report.
SIGNED = {'COFORGE': 'coforge_signed.csv'}
REASONS = {
    ('COFORGE', 2025): ('AdvantageGo was sold and moved to discontinued operations, so the full year leaves it out. The first three quarters as filed include it. '
        'Restated comparatives in later reports lower their revenue by ₹43.70, ₹36.70 and ₹60.10 crore, which is the whole revenue gap of ₹140.50 crore.',
        'https://nsearchives.nseindia.com/corporate/COFORGE_05052025155306_Outcome5525.pdf'),
    ('COFORGE', 2026): ('In the March 2026 quarter Coforge moved realised hedge gains and losses out of revenue (note 9). That raised full-year revenue by ₹163.90 crore, '
        'of which ₹74.00 crore was in that quarter. The other ₹89.90 crore is the revenue gap. Profit is unchanged. The report gives no figure for other income.',
        'https://investors.coforge.com/hubfs/Outcome-of-Board-Meeting-Q4-FY26.pdf')}


def signed(doc, rows):
    """Compare a year-end or half-year filing with a separately transcribed file. INR."""
    table = pd.read_csv(DATA/SIGNED[doc['symbol']], index_col='period_end')
    if doc['period_end'] not in table.index: return []
    line = table.loc[doc['period_end']]
    kinds = ('instant', {12: 'year', 6: 'half-year'}[int(line['months'])])
    have = {f['concept']: f['value'] for f in rows if f['concept'] and f['period_end'] == doc['period_end'] and f['period_type'] in kinds}
    notes = dict(n.split('=', 1) for n in str(line['notes']).split('; ')) if pd.notna(line['notes']) else {}
    out = []
    for concept, label in [c for _, names in HISTORY for c in names]:
        if concept not in table.columns or pd.isna(line[concept]): continue
        pdf, value = round(float(line[concept])*1e6, 2), have.get(concept)
        out.append(dict(concept=concept, field=label, later=False, nse=value, pdf=pdf, why=notes.get(concept),
                        result='Not mapped' if value is None else 'Match' if abs(value-pdf) <= 5*10**5 else 'Review'))
    return out


def reconcile(doc, rows):
    """Compare a filing with the figures transcribed from the signed PDF. INR."""
    if doc['basis'] != 'Consolidated': return []
    if doc.get('symbol') in SIGNED: return signed(doc, rows)
    if doc['isin'] != ISIN or not doc['period_end'].endswith('-03-31'): return []
    year = int(doc['period_end'][:4])
    have = {f['concept']: f['value'] for f in rows if f['concept'] and f['period_end'] == doc['period_end'] and f['period_type'] in ('year', 'instant')}
    files = {n: pd.read_csv(DATA/n, index_col='year') for n in ('filings.csv', 'statement_detail.csv')}
    # A comparative column comes from the next year's report and may have been restated.
    source = str(files['filings.csv']['source'].get(year, ''))
    later, out = source[:4].isdigit() and int(source[:4]) > year, []
    for concept, name, column in RECONCILE:
        if year not in files[name].index: continue
        pdf, value = round(float(files[name].at[year, column])*1e6, 2), have.get(concept)
        near = lambda x: value is not None and abs(value-x) <= 11000
        billed = concept == 'receivables_current' and near(float(files[name].at[year, 'Billed portion'])*1e6)
        out.append(dict(concept=concept, field=column, later=later, nse=value, pdf=pdf, why=None, result='Not mapped' if value is None else
                        'Match' if near(pdf) else 'Billed only' if billed else 'Review'))
    return out


# Year-by-year view: section, normalized name, label. As filed at the time, never restated.
HISTORY = [('Profit and loss', [('revenue', 'Revenue from operations'), ('other_income', 'Other income'), ('employee_expense', 'Employee expense'),
        ('depreciation_amortisation', 'Depreciation and amortisation'), ('finance_costs', 'Finance costs'),
        ('exceptional_items', 'Exceptional items'), ('profit_before_tax', 'Profit before tax'), ('tax_expense', 'Tax expense'),
        ('net_profit', 'Net profit'), ('eps_basic', 'Basic EPS'), ('face_value', 'Face value')]),
    ('Balance sheet', [('total_assets', 'Total assets'), ('current_assets', 'Current assets'), ('receivables_current', 'Trade receivables, current'),
        ('cash', 'Cash and equivalents'), ('ppe', 'Property, plant and equipment'), ('goodwill', 'Goodwill'), ('total_equity', 'Total equity'),
        ('current_liabilities', 'Current liabilities'), ('noncurrent_liabilities', 'Non-current liabilities')]),
    ('Cash flow', [('cash_from_operations', 'Operating cash flow'), ('cash_from_investing', 'Investing cash flow'),
        ('cash_from_financing', 'Financing cash flow'), ('capex_ppe', 'Purchase of property and equipment'),
        ('lease_payments', 'Lease payments'), ('dividends_paid', 'Dividends paid')])]


FILED = re.compile(r'_(\d{2})(\d{2})(20\d{2})\d{6}(?=[_.])')


def filed(source):
    """The date in an NSE file name. A revised filing repeats the approval date, so this is what tells them apart."""
    m = FILED.search(source or '')
    return f'{m[3]}-{m[2]}-{m[1]}' if m else ''


def crore(n): return f'{"-" if n < 0 else ""}₹{abs(n)/1e7:,.2f} crore'


def same_series(d, doc): return (d['symbol'], d['basis'], d['status']) == (doc['symbol'], doc['basis'], 'validated')


def is_year(d): return bool(d['fy_start']) and kind(day(d['fy_start']), day(d['period_end'])) == 'year'


def cautions(db, doc_id, checked):
    """Concepts a filing's own review items cast doubt on. A figure the signed PDF confirms needs no caution."""
    out = {}
    for issue in json.loads(db.execute('SELECT issues FROM documents WHERE id=?', (doc_id,)).fetchone()[0]):
        if 'right-of-use asset line' in issue: out['ppe'] = 'May include or omit leased assets. The filing has no line for them.'
        if issue.startswith('Property purchase and sale labels'): out['capex_ppe'] = issue
        if issue.startswith(MISPLACED): out['cash'] = out['receivables_current'] = issue
        if 'face value per share' in issue: out['face_value'] = issue
    return {c: v for c, v in out.items() if c not in checked}


def history(db, doc, listing):
    """One preferred validated filing per fiscal year for this company and basis. INR.

    Years are joined by NSE symbol, because a share split gives the same company a new ISIN."""
    chosen = {}
    for d in listing:
        if same_series(d, doc) and is_year(d): chosen.setdefault(d['period_end'], d)
    years, notes, faces = [], [], set()
    for end, d in sorted(chosen.items()):
        rows = [dict(r) for r in db.execute('SELECT * FROM facts WHERE doc=? AND concept IS NOT NULL', (d['id'],))]
        have = {f['concept']: f['value'] for f in rows if f['period_end'] == end and f['period_type'] in ('year', 'instant')}
        if have.get('face_value'): faces.add(have['face_value'])
        results = reconcile(d, rows)
        caution = cautions(db, d['id'], {r['concept'] for r in results if r['result'] == 'Match' or r['why']})
        # A figure left blank on purpose still gets its signed PDF value beside it.
        differ = {r['concept']: r for r in results if r['result'] != 'Match' and (r['nse'] is not None or r['why'] or r['concept'] in caution)}
        years.append(dict(end=end, doc=d['id'], format=d['format'], values=have, caution=caution, pdf={c: r['pdf'] for c, r in differ.items()}))
        notes += [dict(end=end, field=r['field'], nse=r['nse'], pdf=r['pdf'], later=r['later'], why=r['why']) for r in differ.values()]
    return dict(years=years, sections=[dict(title=t, rows=[dict(concept=c, label=l) for c, l in rows]) for t, rows in HISTORY],
                notes=notes, face_value_changed=len(faces) > 1)


def quarterly(db, doc, listing):
    """Quarters of profit and loss, and half-years of balance sheet and cash flow, as first filed. INR.

    Calculated figures are listed in 'calculated': a first quarter with no filing is the half-year less the second quarter of one filing,
    and October to March cash flow is the full year less the first half. Nothing else is filled in."""
    chosen, read = {}, {}
    for d in listing:
        if same_series(d, doc): chosen.setdefault(d['period_end'], d)
    for end, d in chosen.items():
        read[end] = {}
        for f in db.execute('SELECT concept,period_start,period_end,period_type,value FROM facts WHERE doc=? AND concept IS NOT NULL AND value IS NOT NULL', (d['id'],)):
            if f['period_end'] == end: read[end].setdefault(f['period_type'], {})[f['concept']] = f['value']
    less = lambda a, b, names: {c: round(a[c]-b[c], 2) for c in names if c in a and c in b}
    income, balance, cash = ([c for c, _ in rows] for _, rows in HISTORY)
    flows = [c for c in income if c not in ('eps_basic', 'face_value')]
    quarters, halves, gaps, years = [], [], [], {}
    for end, d in sorted(chosen.items()):
        start, stop = day(d['fy_start']), day(end)
        months = (stop.year-start.year)*12+stop.month-start.month+1
        n, rest = divmod(months, 3)
        if rest or not 1 <= n <= 4: continue
        fy, have, at = start.year+1, read[end], read[end].get('instant', {})
        before = lambda q: read.get(str((pd.Timestamp(start)+pd.offsets.MonthEnd(q*3)).date()), {})
        own, note = have.get('quarter', {}), None
        if n == 4 and not own and 'half-year' in have:
            # A column dated October to March is the quarter if its net profit completes the nine months already filed.
            # Lines above net profit may not tie, because a business sold later moves to discontinued operations.
            nine, half, whole = before(3).get('nine months', {}), have['half-year'], have.get('year', {})
            if all('net_profit' in x for x in (nine, half, whole)) and abs(nine['net_profit']+half['net_profit']-whole['net_profit']) <= 10**5:
                own, note = half, 'The filing dates this column October to March, but its net profit plus the first nine months equals the full year. It is shown as the quarter.'
        if n == 2 and own and not before(1):
            quarters.append(dict(fy=fy, q=1, doc=d['id'], values=less(have.get('half-year', {}), own, flows), calculated=True, note=None))
        if own:
            values = {c: own[c] for c in income if c in own}
            if 'face_value' in at: values['face_value'] = at['face_value']
            quarters.append(dict(fy=fy, q=n, doc=d['id'], values=values, calculated=False, note=note))
        if n == 4 and 'year' in have: years[fy] = have['year']
        if n in (2, 4):
            results = reconcile(d, [dict(concept=c, value=v, period_end=end, period_type=k) for k in ('year', 'half-year', 'instant') for c, v in have.get(k, {}).items()])
            confirmed = [x['concept'] for x in results if x['result'] == 'Match']
            caution = {c: v for c, v in cautions(db, d['id'], confirmed).items() if c != 'face_value'}
            values = {c: at[c] for c in balance if c in at}
            part = {c: have.get('half-year', {})[c] for c in cash if c in have.get('half-year', {})} if n == 2 else \
                less(have.get('year', {}), before(2).get('half-year', {}), cash)
            for x in results:
                if x['concept'] in income or x['result'] == 'Match' or x['result'] == 'Not mapped' and not x['why']: continue
                year = n == 4 and x['concept'] in cash
                warn = ('Left blank' if x['nse'] is None else f'{"The full year was filed as" if year else "NSE gives"} {crore(x["nse"])}') + \
                       f'. The signed PDF gives {crore(x["pdf"])}'+(', taken from the next year\'s report.' if x['later'] else '.')+(f' {x["why"]}' if x['why'] else '')
                caution[x['concept']] = warn
                first = next((h for h in halves if (h['fy'], h['half']) == (fy, 1)), None)
                if first and year and x['concept'] not in first['confirmed']: first['caution'][x['concept']] = warn
            if values or part: halves.append(dict(fy=fy, half=n//2, end=end, doc=d['id'], values={**values, **part}, calculated=sorted(part) if n == 4 else [], caution=caution, confirmed=confirmed))
    # A zero lease payment beside real ones elsewhere means the amount sits in another line, so nothing is calculated from it.
    if any(h['values'].get('lease_payments') for h in halves):
        for h in halves:
            if h['half'] == 1 and h['values'].get('lease_payments') == 0:
                warn = 'The first half was filed as zero. Lease payments probably sit in other financing cash flows.'
                h['caution']['lease_payments'] = warn
                second = next((x for x in halves if (x['fy'], x['half']) == (h['fy'], 2)), None)
                if second:
                    second['values'].pop('lease_payments', None)
                    second['caution']['lease_payments'] = warn+' The second half was left blank.'
    for fy, whole in years.items():
        four = [q['values'] for q in quarters if q['fy'] == fy]
        for c in flows:
            if len(four) == 4 and c in whole and all(c in v for v in four):
                total = round(sum(v[c] for v in four), 2)
                if abs(total-whole[c]) > 5*10**5: gaps.append(dict(fy=fy, concept=c, quarters=total, year=whole[c]))
    sections = [dict(title=t, rows=[dict(concept=c, label=l) for c, l in rows]) for t, rows in HISTORY]
    reasons = [dict(fy=y, text=REASONS[doc['symbol'], y][0], source=REASONS[doc['symbol'], y][1]) for y in sorted({g['fy'] for g in gaps}) if (doc['symbol'], y) in REASONS]
    return dict(quarters=quarters, halves=halves, gaps=gaps, sections=sections, reasons=reasons)


def detailed(symbol, basis=None):
    """Every line with an amount, as filed, across all stored filings of one company. Annual, and quarters with half-year balance sheet and cash flow.

    Lines join across filings by section and label. A line that a filing does not carry stays None, never zero."""
    out = dict(basis=basis, annual={}, interim={})
    if not (STORE/'filings.db').exists(): return out
    with closing(connect()) as db:
        found = [dict(r) for r in db.execute("""SELECT id,basis,fy_start,period_end,source,parser FROM documents d WHERE symbol=? AND status='validated' AND NOT EXISTS
            (SELECT 1 FROM documents n WHERE n.sha256=d.sha256 AND n.id>d.id AND n.status='validated')""", (symbol,))]
        if not found: return out
        out['basis'] = basis = basis or ('Consolidated' if any(d['basis'] == 'Consolidated' for d in found) else found[0]['basis'])
        chosen = {}
        for d in sorted(found, key=lambda d: (not d['parser'].startswith('xbrl'), [-ord(c) for c in filed(d['source'])], -d['id'])):
            if d['basis'] == basis: chosen.setdefault(d['period_end'], d)
        for view in ('annual', 'interim'):
            docs = [d for _, d in sorted(chosen.items(), reverse=True) if view == 'interim' or is_year(d)]
            for name, title in TITLES.items():
                flow = 'year' if view == 'annual' else 'quarter' if name in ('income', 'other_income', 'segments') else 'half-year'
                cols, table, order = [], {}, []
                for d in docs:
                    have, lines, seen = {}, [], {}
                    for f in db.execute('SELECT seq,period_end,period_type,value,unit FROM facts WHERE doc=? AND statement=?', (d['id'], name)):
                        if f['period_end'] == d['period_end'] and f['period_type'] in (flow, 'instant'): have[f['seq']] = f['value']
                    if not any(have.values()): continue
                    for l in db.execute('SELECT seq,label,path,role,unit FROM lines WHERE doc=? AND statement=? ORDER BY seq', (d['id'], name)):
                        k = (l['path'].lower(), l['label'].lower())
                        seen[k] = seen.get(k, 0)+1
                        lines.append(((*k, seen[k]), l))
                    at, last = len(cols), -1
                    cols.append(dict(end=d['period_end'], doc=d['id'], source=d['source']))
                    for k, l in lines:
                        if k not in table:
                            table[k] = dict(label=l['label'], level=len(json.loads(l['path'])), role=l['role'], unit=l['unit'], values={})
                            order.insert(last+1, k)
                        last = order.index(k)
                        if have.get(l['seq']) is not None: table[k]['values'][at] = have[l['seq']]
                rows = [dict(table[k], values=[table[k]['values'].get(i) for i in range(len(cols))]) for k in order]
                keep = [r['role'] != 'heading' and any(r['values']) for r in rows]
                for i in range(len(rows)-1, -1, -1):
                    if rows[i]['role'] == 'heading':
                        for j in range(i+1, len(rows)):
                            if rows[j]['level'] <= rows[i]['level']: break
                            if keep[j]: keep[i] = True; break
                if cols: out[view][name] = dict(title=title, cols=cols, rows=[r for r, k in zip(rows, keep) if k])
    return out


def compare(db, doc, rows, listing):
    """The same filing read from the page and from XBRL. Compares every non-zero amount by line, period and section order."""
    twin = next((d for d in listing if d['format'] != doc['format'] and d['status'] == 'validated' and
                 all(d[k] == doc[k] for k in ('symbol', 'basis', 'period_end', 'approved'))), None)
    if not twin: return None
    def index(doc_id):
        out = {}
        for r in db.execute('''SELECT f.statement,l.label,f.period_end,f.period_type,f.value FROM facts f JOIN lines l USING(doc,statement,seq)
                WHERE f.doc=? AND f.value<>0 ORDER BY f.statement,f.seq''', (doc_id,)):
            label = re.sub('^total of other ', 'other ', r['label'].lower())
            out.setdefault((r['statement'], label, r['period_end'], r['period_type']), (r['label'], []))[1].append(r['value'])
        return out
    mine, other = index(doc['id']), index(twin['id'])
    differ = [dict(statement=k[0], label=(mine.get(k) or other[k])[0], period_end=k[2], period_type=k[3],
                   here=mine.get(k, (0, []))[1], there=other.get(k, (0, []))[1])
              for k in sorted({*mine, *other}) if set(mine.get(k, (0, []))[1]) != set(other.get(k, (0, []))[1])]
    return dict(doc=twin['id'], format=twin['format'], lines=len({*mine, *other}), differ=differ)


def payload(doc_id=None):
    """Serve stored facts only. Defaults to the newest validated filing for the subject company, XBRL before page.

    A validated re-read of the same original hides the earlier read. A failed re-read does not."""
    if not (STORE/'filings.db').exists(): return dict(documents=[], current=None)
    with closing(connect()) as db:
        listing = [dict(r) for r in db.execute('''SELECT id,isin,symbol,company,basis,fy_start,period_end,reporting,approved,status,imported,parser,source,
            CASE WHEN parser LIKE 'xbrl%' THEN 'XBRL' ELSE 'page' END format
            FROM documents d WHERE NOT EXISTS (SELECT 1 FROM documents n WHERE n.sha256=d.sha256 AND n.id>d.id AND n.status='validated')
            ORDER BY symbol, period_end DESC, basis, approved DESC, format='page', id DESC''')]
        # One company can appear under several ISINs, so the subject company is every filing under its symbol.
        subject = {d['symbol'] for d in listing if d['isin'] == ISIN}
        # Newest filing first within a period, so a revised filing replaces the one before it.
        rank = {k: i for i, k in enumerate(dict.fromkeys((d['symbol'], d['period_end'], d['basis']) for d in listing))}
        listing.sort(key=lambda d: filed(d['source']), reverse=True)
        listing.sort(key=lambda d: (d['symbol'] not in subject, rank[d['symbol'], d['period_end'], d['basis']], d['format'] == 'page'))
        newest = {}
        for d in listing:
            first = newest.setdefault((d['symbol'], d['period_end'], d['basis'], d['format']), d) if d['status'] == 'validated' else d
            d['replaced_by'] = first['id'] if first is not d else None
        pick = next((d['id'] for d in listing if (d['id'] == doc_id if doc_id else d['status'] == 'validated' and d['symbol'] in subject)), None)
        if pick is None: return dict(documents=listing, current=None)
        doc = dict(db.execute('SELECT * FROM documents WHERE id=?', (pick,)).fetchone())
        doc['format'] = next(d['format'] for d in listing if d['id'] == pick)
        for k in ('checks', 'issues', 'coverage'): doc[k] = json.loads(doc[k])
        rows = [dict(r) for r in db.execute('SELECT * FROM facts WHERE doc=?', (pick,))]
        lines = [dict(r) for r in db.execute('SELECT * FROM lines WHERE doc=? ORDER BY statement,seq', (pick,))]
        past, recent, twin = history(db, doc, listing), quarterly(db, doc, listing), compare(db, doc, rows, listing)
    index, statements = {}, {}
    for f in rows: index.setdefault((f['statement'], f['seq']), []).append(f)
    for name, title in TITLES.items():
        mine = [l for l in lines if l['statement'] == name]
        if not mine: continue
        flows = sorted({(f['period_start'], f['period_end'], f['period_type']) for f in rows if f['statement'] == name and f['period_start']}, reverse=True)
        # Stock figures belong to the filing date, so show them in the year-to-date column.
        cols = flows or [(None, doc['period_end'], 'instant')]
        ytd = min(range(len(cols)), key=lambda i: cols[i][0] or '')
        out = []
        for l in mine:
            values, shown = [None]*len(cols), [None]*len(cols)
            for f in index.get((name, l['seq']), []):
                at = ytd if f['period_type'] == 'instant' else cols.index((f['period_start'], f['period_end'], f['period_type']))
                values[at], shown[at] = f['value'], f['raw_text']
            out.append(dict(label=l['label'], level=len(json.loads(l['path'])), role=l['role'], concept=l['concept'], unit=l['unit'],
                            values=values, shown=shown))
        statements[name] = dict(title=title, cols=[dict(start=a, end=b, type=k) for a, b, k in cols], rows=out)
    return dict(documents=listing, current=doc, statements=statements, reconcile=reconcile(doc, rows), history=past, quarterly=recent, twin=twin)


def reparse():
    """Read every stored original again with the current parser. Earlier reads are kept."""
    with closing(connect()) as db:
        found = db.execute('SELECT sha256,source,method FROM documents GROUP BY sha256 ORDER BY MIN(id)').fetchall()
    for d in found:
        path = next(iter(STORE.glob(d['sha256']+'.*ml')), STORE/(d['sha256']+'.html'))
        try: print(d['sha256'][:12], store(path.read_bytes(), d['source'], d['method']))
        except (FilingError, OSError) as e: print(d['sha256'][:12], 'not read:', e)


def main(args):
    if args == ['--reparse']: return reparse()
    if len(args) > 1 and all(a.startswith('https://') for a in args):
        for a in args: main([a])
        return
    if not 1 <= len(args) <= 2: raise SystemExit(__doc__)
    try:
        if args[0].startswith('https://'): result = store(download(args[0]), args[0], 'download')
        else:
            with open(args[0], 'rb') as f: result = store(f.read(MAX_BYTES+1), *args[1:])
    except (FilingError, OSError) as e: raise SystemExit(f'Not imported: {e}')
    with closing(connect()) as db: doc = db.execute('SELECT * FROM documents WHERE id=?', (result['id'],)).fetchone()
    checks = json.loads(doc['checks'])
    print(f'{"Imported" if result["new"] else "Already imported"} #{doc["id"]} {doc["company"]} {doc["basis"]} {doc["period_end"]}: {doc["status"]}')
    print(f'Checks: {sum(c["result"] == "pass" for c in checks)} of {len(checks)} passed')
    for c in checks:
        if c['result'] != 'pass': print('  ', c['result'], '|', c['name'], '|', c['period'], '|', c['difference'])
    for i in json.loads(doc['issues']): print('Review:', i)
    for name, c in json.loads(doc['coverage']).items(): print(f'{TITLES[name]:28}', c)


if __name__ == '__main__': main(sys.argv[1:])
