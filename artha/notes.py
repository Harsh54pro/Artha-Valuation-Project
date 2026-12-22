"""Read the notes a valuation needs from a company's annual report PDF.

    python -m artha.notes report.pdf SYMBOL

A note is found by its total: the figure NSE already holds for that balance sheet or income line must appear in it. That also proves the right
table was read. Tables are copied as printed, in the report's own unit. Nothing is added up, filled in or corrected. A note whose total cannot
be found is shown as not confirmed, or left out."""
from collections import Counter
import re, sys

READER = 'notes-3'
SCALES = [(1e7, '₹ crore'), (1e6, '₹ million'), (1e5, '₹ lakh'), (1e3, '₹ thousand'), (1, '₹')]
NUMBER = re.compile(r'[(\[]?[-–−]?(?:\d{1,3}(?:,\d{2,3})+|\d+)(?:\.\d+)?[)\]]?%?')
DASH = {'-', '–', '—', '−', 'nil', 'Nil', 'NIL', '--', '*', '-*', '0.00*'}
YEAR = re.compile(r'(?:19|20)\d\d')
WORD = re.compile(r'[A-Za-z]{2,}|[A-Za-z]\)')
PERIOD = re.compile(r'\b(as at|as on|particulars|year ended|march|december|september|june|less than|not due|within|years?|months|total|₹|crores?|million|lakhs?|lacs)\b', re.I)
HEADING = re.compile(r'(?:(?i:notes?\s*(?:no\.?)?)\s*[-–:]?\s*)?(?!\d+\s*(?i:months?|years?|yrs?|days?)\b)\(?\d{1,2}(?:\s?\(?[A-Za-z]\)?(?![A-Za-z])|(?:\.\d{1,2})+)?\s*[.):\-–]*\s*[A-Z(]')  # the title starts with a capital: "6 months" is no heading
CONTINUED = re.compile(r'\(?cont(?:d|inued)\b', re.I)
# key, title, words in its heading, filed lines whose value must appear, pages a note may run to,
# words expected inside the note, lines that introduce further tables on the subject
TOPICS = [
    ('fixed', 'Property, plant and equipment', r'property,? ?plant,? ?(and|&) ?equipment', ['Property, plant and equipment'], 3, r'addition|gross', None),
    ('cwip', 'Capital work in progress', r'capital[- ]work[- ]in[- ]progress|\bcwip\b', ['Capital work-in-progress'], 2, r'progress|addition', r'(work[- ]in[- ]progress|cwip).*age?ing|age?ing.*(work[- ]in[- ]progress|cwip)'),
    ('intangible', 'Goodwill and other intangible assets', r'intangible|goodwill', ['Other intangible assets', 'Goodwill'], 3, r'addition|software|goodwill', None),
    ('leases', 'Leases', r'\bleases?\b|right[- ]of[- ]use', ['Lease liabilities'], 3, r'lease|right|one year|1 year|later than|balance', r'(undiscounted|maturit|movement|change|break-?up).*(lease|right[- ]of[- ]use)|(lease|right[- ]of[- ]use).*(undiscounted|maturit|movement|carrying)'),
    ('stock', 'Inventories', r'inventor(y|ies)', ['Inventories'], 2, r'raw|finished|stores|stock|spares', None),
    ('receivables', 'Trade receivables and ageing', r'trade receivables?', ['Trade receivables, current'], 2, r'considered good|unsecured|impaired', r'receivables?.*age?ing|age?ing.*receivables?'),
    ('longdebt', 'Long-term borrowings', r'borrowings?', ['Borrowings, non-current'], 3, r'loan|debenture|bank|year|repay', r'(repayment|maturit|terms).*(borrowing|loan)|(borrowing|loan).*(repayment|maturit)'),
    ('shortdebt', 'Short-term borrowings', r'borrowings?', ['Borrowings, current'], 2, r'loan|debenture|bank|commercial paper', None),
    ('payables', 'Trade payables and ageing', r'trade payables?', ['Total Trade payable'], 2, r'micro|creditor|payable', r'payables?.*age?ing|age?ing.*payables?'),
    ('provisions', 'Provisions', r'provisions?', ['Provisions, non-current', 'Provisions, current'], 2, r'employee|gratuity|leave|warrant|compensated', None),
    ('interest', 'Finance costs', r'finance costs?', ['Finance costs'], 1, r'interest', None),
    ('otherincome', 'Other income', r'other income', ['Other income'], 1, r'interest|dividend|gain', None),
    ('otherexpense', 'Other expenses', r'other expenses?', ['Total other expenses'], 2, r'repair|rent|travel|freight|power', None),
    ('tax', 'Income tax', r'\btax(es|ation)?\b', ['Total tax expenses'], 3, r'current tax|tax expense', r'(reconciliation|effective).*tax|tax.*reconciliation'),
    ('deferredtax', 'Deferred tax', r'deferred (income )?tax', ['Deferred tax liabilities (net)', 'Deferred tax assets (net)'], 2, r'deferred', None),
    ('maturity', 'When liabilities fall due', r'liquidity risk|contractual maturit|maturity (analysis|profile|pattern)', [], 2, r'borrowings|trade payables|lease liabilit', r'contractual maturit.*financial liabilit'),
    ('contingent', 'Contingent liabilities and commitments', r'contingent liabilit|commitments', [], 2, r'claim|dispute|guarantee|demand|tax|contracts', r'remaining to be executed'),
    ('shares', 'Earnings per share', r'earnings? per (equity )?share', [], 1, r'weighted', None),
]


def value(text):
    """Number as printed, None when it is not one. Brackets mean negative."""
    if not NUMBER.fullmatch(text) or (text[0] in '([') != (text.rstrip('%')[-1] in ')]'): return None
    n = float(re.sub(r'[^\d.]', '', text))
    return -n if text[0] in '([-–−' else n


def decimals(text): return len(text.split('.')[1].strip(')]%')) if '.' in text else 0


# ---- Page layout ----
def lines_of(words):
    """Words grouped into printed lines, each left to right."""
    out = []
    for w in sorted(words, key=lambda w: (w[1]+w[3])/2):
        mid, high = (w[1]+w[3])/2, w[3]-w[1]
        if out and mid-out[-1][0] <= max(2, high*.32): out[-1][1].append(w)
        else: out.append([mid, [w]])
    return [sorted(ws) for _, ws in out]


def halves(words, width):
    """Two columns of text are read one after the other. A column shows as many lines that start at the same place near the middle, after a gap."""
    rows, starts = lines_of(words), Counter()
    for r in rows:
        for a, b in zip([None]+r, r):
            if width*.4 < b[0] < width*.62 and (a is None or b[0]-a[2] > 7) and WORD.search(b[4]): starts[round(b[0]/2)] += 1
    if not starts: return [rows]
    at = max(starts, key=lambda k: starts[k]+starts[k+1])
    if starts[at]+starts[at+1] < 7: return [rows]
    edge = at*2-2
    clear = [not any(w[0] < edge and w[2] > edge+1 for w in r) for r in rows]
    aligned = [any(abs(w[0]-edge-2) <= 3.5 and WORD.search(w[4]) for w in r) for r in rows]
    blocks, full, i = [], [], 0
    while i < len(rows):
        j = i
        while j < len(rows) and clear[j] == clear[i]: j += 1
        flat = [w for r in rows[i:j] for w in r]
        left, right = [w for w in flat if w[0] < edge], [w for w in flat if w[0] >= edge]
        if clear[i] and j-i >= 6 and sum(aligned[i:j]) >= 5 and left:
            if full: blocks.append(full); full = []
            blocks += [lines_of(left), lines_of(right)]
        else: full = full+rows[i:j]
        i = j
    if full: blocks.append(full)
    return blocks


def blocks_of(page, spread):
    m = page.rotation_matrix
    words, upright = [], []
    if page.rotation:  # margin text runs across the page. Keep only lines that read left to right once turned.
        for line in (l for b in page.get_text('dict')['blocks'] for l in b.get('lines', ())):
            dx, dy = line['dir']
            if dx*m.a+dy*m.c > .9: upright.append(line['bbox'])
    for x0, y0, x1, y1, t, *_ in page.get_text('words'):
        if page.rotation:
            if not any(a-1 <= (x0+x1)/2 <= c+1 and b-1 <= (y0+y1)/2 <= d+1 for a, b, c, d in upright): continue
            r = type(page.rect)(x0, y0, x1, y1)*m
            x0, y0, x1, y1 = r.x0, r.y0, r.x1, r.y1
        words.append((x0, y0, x1, y1, t.replace('ﬁ', 'fi').replace('ﬂ', 'fl')))
    width = page.rect.width
    tall = [w for w in words if len(w[4]) > 3]
    if tall and sum(w[3]-w[1] > w[2]-w[0] for w in tall) > .5*len(tall):  # a table printed sideways on an upright page
        kept = [l for b in page.get_text('dict')['blocks'] for l in b.get('lines', ()) if abs(l['dir'][1]) > .9]
        up = sum(l['dir'][1] < 0 for l in kept)*2 >= len(kept)
        inside = lambda x, y: any(a-1 <= x <= c+1 and b-1 <= y <= d+1 for a, b, c, d in (l['bbox'] for l in kept))
        high, wide = page.rect.height, page.rect.width
        words = [((high-y1, x0, high-y0, x1, t) if up else (y0, wide-x1, y1, wide-x0, t)) for x0, y0, x1, y1, t in words if inside((x0+x1)/2, (y0+y1)/2)]
        return halves(words, high)
    if spread: return [b for side in (0, 1) for b in halves([(w[0]-side*width/2, w[1], w[2]-side*width/2, w[3], w[4]) for w in words if (w[0] >= width/2) == bool(side)], width/2)]
    return halves(words, width)


def is_spread(doc):
    """Two printed pages on one sheet: wide sheets where almost nothing crosses the middle."""
    wide = [p for p in doc if p.rect.width > 1.35*p.rect.height]
    if len(wide) < len(doc)*.6: return False
    crossing = total = 0
    for p in wide[len(wide)//2::7][:12]:
        mid = p.rect.width/2
        for w in p.get_text('words'): total += 1; crossing += w[0] < mid-1 and w[2] > mid+1
    return total > 0 and crossing/total < .002


# ---- Lines and tables ----
def split(line):
    """(label, cells). Cells are the numbers after the last word. A number inside a sentence stays in the label."""
    last = -1
    for i, w in enumerate(line):
        if WORD.search(w[4]) and w[4] not in DASH: last = i
    # A dash or a year right after a word belongs to the words: "receivables –", "April 1, 2025".
    while 0 <= last < len(line)-1 and line[last+1][0]-line[last][2] < 6 and (line[last+1][4] in DASH or YEAR.fullmatch(line[last+1][4]) or value(line[last+1][4]) is None): last += 1
    cells = [w for w in line[last+1:] if value(w[4]) is not None or w[4] in DASH]
    if any(YEAR.fullmatch(w[4]) for w in cells) and all(YEAR.fullmatch(w[4]) or w[4] in DASH for w in cells): cells = []
    if len(cells) == 1 and re.fullmatch(r'notes?( no\.?)?', ' '.join(w[4] for w in line[:-1]), re.I): cells = []  # "Note 02"
    if not any(value(w[4]) is not None for w in cells) and len(cells) < 2: cells = []
    keep = {id(w) for w in cells}
    return re.sub(r'\s*[.…]{4,}', '', ' '.join(w[4] for w in line if id(w) not in keep and w[4] not in ('`', '₹'))).strip(), cells


def columns(rows):
    """[left, right] of each number column. Numbers are printed right-aligned. Columns that hold only dashes are added after."""
    spans = []
    for w in (w for cells in rows for w in cells if value(w[4]) is not None):
        hit = min((s for s in spans if abs(s[1]-w[2]) <= 7 or (w[0] < s[1]-1 and w[2] > s[0]+1)), key=lambda s: abs(s[1]-w[2]), default=None)
        if hit: hit[0], hit[1], hit[2] = min(hit[0], w[0]), (hit[1]*hit[2]+w[2])/(hit[2]+1), hit[2]+1
        else: spans.append([w[0], w[2], 1])
    for w in (w for cells in rows for w in cells if value(w[4]) is None):
        if spans and any(s[0]-9 <= (w[0]+w[2])/2 <= s[1]+9 for s in spans): continue
        spans.append([w[0], w[2], 1])
    return sorted(s[:2] for s in spans)


def tables(lines):
    """Cut a run of lines into tables: header words, then rows with numbers. Long text between tables ends one."""
    out, head, rows, lead = [], [], [], ''
    def close():
        nonlocal head, rows, lead
        if any(r[1] for r in rows): out.append(build(head, rows, lead)); lead = ''
        head, rows = [], []
    for k, line in enumerate(lines):
        label, cells = split(line)
        y = (line[0][1]+line[0][3])/2
        if cells: rows.append((label, cells, k, y)); continue
        parts = phrases(line)
        spaced = len(parts) >= 3 and sum(b[0]-a[1] > 6 for a, b in zip(parts, parts[1:])) >= 2  # column titles, however long
        dated = re.match(r'(as (at|on)|for the)\b.{0,30}\d{4}\W*$', label, re.I)
        long = not spaced and not dated and (len(label) > 95 or len(label) > 60 and label.endswith(('.', ':')))
        if rows and (long or heads(label, line) or spaced and PERIOD.search(label)) and not (dated and label.endswith(':') and len(parts) == 1): close()
        if long or not rows and not dated and label.endswith(':') and ' ' in label:
            before = lines[k-1] if k else None
            lead = (' '.join(w[4] for w in before)+' ' if before and label[:1].islower() and not split(before)[1] else '')+label
            head = []
        elif rows or dated and label.endswith(':') and len(parts) == 1: rows.append((label, [], k, y))
        else: head.append((k, line, label))
    close()
    return out


def heads(label, line):
    """A line that starts a new table: periods or units, and no figures."""
    if label[:1].islower() or not PERIOD.search(label): return False
    years = sum(bool(YEAR.search(w[4])) for w in line)
    return bool(years >= 2 or re.search(r'\bparticulars\b|\(?\bin\b.{0,4}(crores?|millions?|lakhs?|lacs)\)?$', label, re.I) or re.match(r'(as (at|on)|for the)\b.*(as (at|on)|for the)\b', label, re.I))


def phrases(line):
    """Header words that stand together."""
    out = []
    for w in line:
        if w[4] in ('`', '₹'): continue
        if out and w[0]-out[-1][1] < .42*(w[3]-w[1]): out[-1][1] = w[2]; out[-1][2] += ' '+w[4]
        else: out.append([w[0], w[2], w[4]])
    return out


def build(head, rows, lead):
    after = []
    while rows and not rows[-1][1]: after.insert(0, rows.pop())
    if after and len(rows) > 1 and after[0][3]-rows[-1][3] < .85*(rows[-1][3]-rows[-2][3]) and len(after[0][0]) < 60: rows.append(after[0])
    cols = columns([r[1] for r in rows])
    centre = [(a+b)/2 for a, b in cols]
    titles, top, over = [[] for _ in cols], '', []
    for k, line, label in head[-16:]:
        if number_of(label) or (label and title_like(label) and not PERIOD.search(label) and line[-1][2] < cols[0][0]): top = label; continue
        parts = phrases(line)
        if len(parts) == 1 and len(cols) > 1 and line[0][0] < cols[0][0]-60 and parts[0][0] < centre[0]-90:  # one phrase from the left margin: a title, a date or a sentence, never a column
            if YEAR.search(label) and len(label) < 50: over.append(label)
            elif title_like(label) and label[:1].isupper(): top, over = label, []
            continue
        for a, b, t in parts:
            if b < cols[0][0]-12 or re.fullmatch(r'\(?in|particulars', t, re.I): continue
            under = [i for i, c in enumerate(centre) if a-2 <= c <= b+2]
            if len(under) > 2 or (len(under) == len(cols) and len(cols) > 1): over.append(t); continue
            for i in under or [min(range(len(cols)), key=lambda i: abs(centre[i]-(a+b)/2))]: titles[i].append(t)
    if top and head and head[-1][2] == top and rows[0][0][:1].islower(): rows[0], top = (top+' '+rows[0][0], *rows[0][1:]), ''
    body = []
    for label, cells, k, _ in joined(rows):
        out = [None]*len(cols) if cells else None
        for p, w in enumerate(cells):
            i = p if len(cells) == len(cols) else min(range(len(cols)), key=lambda i: abs(cols[i][1]-w[2]) if value(w[4]) is not None else abs((cols[i][0]+cols[i][1])/2-(w[0]+w[2])/2))
            out[i] = w[4] if out[i] is None else out[i]+' '+w[4]
        body.append(dict(label=UNIT.sub('', label).strip(), values=out, at=k))
    return dict(title=top, lead=lead, over=' '.join(over), cols=[re.sub(r'\(\s*[`₹]?\s*(?=\s|$)|(?:^|\s)[/`]\s*$', '', ' '.join(UNIT.sub(' ', ' '.join(t)).split())).strip() for t in titles], rows=body)


UNIT = re.compile(r'\(?\s*(?:\b(?:in|rs\.?|inr)\b|₹|`)?\s*[₹`]?\s*\b(?:crores?|millions?|lakhs?|lacs)\b\.?\s*\)?', re.I)


def joined(rows):
    """Put wrapped labels back together. Lines of one label are printed closer than separate rows. Even spacing means a heading."""
    out, i = [], 0
    own = lambda t: number_of(t) or t.endswith(':') or t.isupper()
    while i < len(rows):
        if rows[i][1]: out.append(list(rows[i])); i += 1; continue
        j = i
        while j < len(rows) and not rows[j][1]: j += 1
        run = rows[i:j]
        ys = ([rows[i-1][3]] if i else [])+[r[3] for r in run]+([rows[j][3]] if j < len(rows) else [])
        gaps = [b-a for a, b in zip(ys, ys[1:])]
        if not i: gaps.insert(0, 99)
        if j == len(rows): gaps.append(99)
        cut = max(range(len(gaps)), key=lambda g: gaps[g])
        clear = all(gaps[cut] > 1.15*g for n, g in enumerate(gaps) if n != cut)
        if not clear:  # fall back on the wording
            cut = 0
            while cut < len(run) and out and out[-1][1] and (run[cut][0][:1].islower() or YEAR.fullmatch(run[cut][0])): cut += 1
        if cut and out: out[-1][0] = ' '.join([out[-1][0], *(r[0] for r in run[:cut])]).strip()
        rest, tail = run[cut:], []
        if j < len(rows):
            below = rows[j][0]
            while rest and not own(rest[-1][0]) and (clear and len(tail) < 5 or below[:1].islower() or rest[-1][0].endswith((',', '-', '–', ' and', ' of', ' for', ' to', ' from', ' the', '&', '/'))):
                tail.insert(0, rest.pop()); below = tail[0][0]
        out += [list(r) for r in rest]
        if tail: rows[j] = (' '.join([*(r[0] for r in tail), rows[j][0]]).strip(), *rows[j][1:])
        i = j
    return out


# ---- Finding the notes ----
def same(text, target):
    v = value(text)
    return v is not None and not text.endswith('%') and abs(abs(v)-abs(target)) <= .51*10**-decimals(text)+.006*(abs(target) > 100)


def read(path, filed, standalone=False):
    """filed: nse.detailed(symbol)['annual']. Returns dict(end, unit, spread, notes) or raises ValueError."""
    import pymupdf
    doc = pymupdf.open(path)
    text = [p.get_text() for p in doc]
    total = next(r['values'] for r in filed['balance']['rows'] if r['label'] == 'Total assets')
    equity = next(r['values'] for r in filed['balance']['rows'] if r['label'] == 'Total equity')
    tokens = [set(re.findall(r'\d[\d,]*(?:\.\d+)?', t)) for t in text]
    found = None
    for i, col in enumerate(filed['balance']['cols']):
        if found or not total[i]: continue
        for scale, unit in SCALES:
            near = lambda n, v: bool(v) and any(same(x, v/scale) for x in tokens[n] | (tokens[n+1] if n+1 < len(tokens) else set()))
            hits = [n for n, t in enumerate(tokens) if any(same(x, total[i]/scale) for x in t) and (near(n, equity[i]) or i+1 < len(total) and near(n, total[i+1])) and re.search(r'balance\s+sheet', text[n], re.I) and re.search(r'inventories|receivables', text[n], re.I)
                    and str(int(col['end'][:4])+1) not in text[n]]  # a later year on the page means this is only its comparative column
            if hits: found = (i, col['end'], scale, unit, hits[0]); break
    if not found: raise ValueError('The filed balance sheet was not found in this report')
    i, end, scale, unit, start = found
    opening = lambda n: text[n][:500].lower()
    # Consolidated and standalone accounts are never mixed. The section ends where pages stop saying one and start saying the other.
    ours, theirs = ('standalone', 'consolidated') if standalone else ('consolidated', 'standalone')
    other = [theirs in t.lower() and ours not in t.lower() for t in text]
    stop = next((n for n in range(start+1, len(doc)) if other[n] and sum(other[n:n+6]) >= 4), len(doc))
    # The statements themselves repeat every total, so the search starts after the cash flow and equity statements.
    begin = start+1
    for n in range(start+1, min(start+14, stop)):
        t = text[n].lower()
        if ('investing activities' in t or 'financing activities' in t) and re.search(r'cash\s+flow', t) or re.search(r'changes\s+in\s+equity', opening(n)) and 'retained' in t or 'total comprehensive income' in t and 'total expenses' in t: begin = n+1
    spread = is_spread(doc)
    pages = [(n+1, blocks_of(doc[n], spread)) for n in range(begin, stop)]
    return dict(end=end, unit=unit, reader=READER, pages=[begin+1, stop], notes=find(without_margins(pages), filed, i, scale))


def without_margins(pages):
    """Drop running headers and footers: lines at a page's edge that repeat, apart from numbers, on many pages."""
    key = lambda line: re.sub(r'\d+', '#', ' '.join(w[4] for w in line)).strip()
    def edge(blocks):
        ys = [l[0][1] for b in blocks for l in b]
        low, high = (min(ys), max(ys)) if ys else (0, 0)
        return lambda l: l[0][1] < low+.09*(high-low) or l[0][1] > high-.05*(high-low)
    seen = Counter(k for _, blocks in pages for k in {key(l) for b in blocks for l in b if edge(blocks)(l)})
    often = {k for k, c in seen.items() if c >= max(4, len(pages)*.2) and (re.search(r'financial statements|annual report', k, re.I) or not re.search(r'particulars|as at|total|₹|`|crore|million|lakh|year ended', k, re.I))}
    out = []
    for n, blocks in pages:
        at_edge = edge(blocks)
        out.append((n, [b for b in ([l for l in block if not (at_edge(l) and key(l) in often)] for block in blocks) if b]))
    return out


def number_of(label):
    """The printed number of a note as a sortable key: "5.1." is (5, 1), "3B" is (3, 2)."""
    m = re.match(r'(?:notes?\s*(?:no\.?)?\s*[-–:]?\s*)?\(?(\d{1,2})(?:\s?\(?([A-Za-z])\)?(?![A-Za-z])|((?:\.\d{1,2})+))?', label, re.I)
    if not m or not HEADING.match(label): return None
    return (int(m[1]), *([ord(m[2].lower())-96] if m[2] else [int(x) for x in m[3][1:].split('.')] if m[3] else []))


def title_like(label): return len(label) < 110 and not label.rstrip().endswith('.') and len(label.split()) <= 16


def find(pages, filed, i, scale):
    """Each topic: its place by filed total where there is one, otherwise by heading, then every table of that note."""
    flat = [(n, b, line, *split(line)) for n, blocks in pages for b, block in enumerate(blocks) for line in block]
    for k in range(1, len(flat)):  # "Note 02" printed beside a two-line title
        if re.fullmatch(r'notes?( no\.?)? ?\d{1,2}', flat[k][3], re.I):
            other = next((x[3] for x in (flat[k-1], flat[min(k+1, len(flat)-1)]) if x[:2] == flat[k][:2] and not x[4] and re.search('[A-Za-z]{4}', x[3]) and title_like(x[3].rstrip(':'))), '')
            flat[k] = (*flat[k][:3], flat[k][3]+' '+other, [])
    at = {}
    for k, x in enumerate(flat): at.setdefault((x[0], x[1]), k)
    begin = 0
    rows = {r['label']: r['values'] for part in ('balance', 'income') for r in filed.get(part, dict(rows=[]))['rows']}
    cache, out = {}, []
    def tables_at(n, b):
        if (n, b) not in cache: cache[n, b] = tables(next(bl for p, bl in pages if p == n)[b])
        return cache[n, b]
    for key, title, words, labels, limit, must, also in TOPICS:
        named, inside = re.compile(words, re.I), re.compile(must, re.I)
        ties = [(l, rows[l][i]/scale, rows[l][i+1]/scale if len(rows[l]) > i+1 and rows[l][i+1] else None) for l in labels if rows.get(l) and rows[l][i]]
        spots = []
        for l, now, before in ties:
            best = None
            for k in range(begin, len(flat)):
                n, b, line, label, cells = flat[k]
                if not any(same(c[4], now) for c in cells): continue
                near = [c[4] for x in flat[k:k+2] if x[:2] == (n, b) for c in x[4]]
                both, head = before is not None and any(same(t, before) for t in near), heading(flat, k, named)
                if head is None and (not named.search(label) or key in ('interest', 'otherincome', 'otherexpense', 'tax')): continue
                score = 3*both+2*(head is not None)+(head is not None and number_of(flat[head][3]) is not None)+bool(named.search(label))+(len(cells) > 1)-.0001*k
                if best is None or score > best[0]: best = (score, k, head, dict(label=l, value=now, page=n, both=both))
            if best: spots.append(best)
        matched = bool(spots)
        if not spots and labels and not ties and key != 'leases': continue  # the company reports no such line
        if not spots and (k := by_heading(flat, named, inside)) is not None: spots = [(0, k, k, None)]
        if not spots and not also: continue
        picked = {}
        for _, k, head, tie in spots:
            a, z = extent(flat, k, head, named, limit)
            for n, b in dict.fromkeys(x[:2] for x in flat[a:z+1]):
                lo, hi = max(a, at[n, b])-at[n, b], z-at[n, b]
                for t, table in enumerate(tables_at(n, b)):
                    keep = [r for r in table['rows'] if lo <= r['at'] <= hi]
                    if any(r['values'] for r in keep): picked.setdefault((n, b, t), dict(table, page=n, rows=[]))['rows'] += [r for r in keep if r not in picked[n, b, t]['rows']] if (n, b, t) in picked else keep
        leading = re.compile(also, re.I) if also else None
        for k in range(len(flat)) if leading else ():
            n, b, _, label, cells = flat[k]
            if cells or not leading.search(label+(' '+flat[k+1][3] if k+1 < len(flat) and not flat[k+1][4] else '')): continue
            for t, table in enumerate(tables_at(n, b)):
                spot = k-at[n, b]
                if table['rows'][-1]['at'] >= spot and table['rows'][0]['at'] <= spot+9 and inside.search(' '.join([table['lead'], *(r['label'] for r in table['rows'])])):
                    if (n, b, t) not in picked: picked[n, b, t] = {**table, 'page': n}
                    break
        found = [dict(t, rows=[dict(label=r['label'], values=r['values']) for r in t['rows']]) for _, t in sorted(picked.items())]
        said = []
        if key == 'contingent':
            for k, x in enumerate(flat):
                if re.search(r'remaining to be executed', x[3], re.I) and not x[4]: said.append(dict(page=x[0], text=' '.join(' '.join(w[4] for w in y[2]) for y in flat[max(0, k-1):k+3] if y[:2] == x[:2])))
        said = [q for q in said if 'capital' in q['text'].lower() and re.search(r'\d[\d,]{2,}', q['text'])]
        found = [t for t in found if sum(bool(r['values']) for r in t['rows']) > 1 or len(found) == 1 or any(same(v, s[3]['value']) for s in spots if s[3] for r in t['rows'] for v in r['values'] or [] if v)]
        if found or said: out.append(dict(key=key, title=title, said=said[:3], ties=[s[3] for s in spots if s[3]], filed=[dict(label=l, value=v) for l, v, _ in ties], confirmed=matched, tables=found))
    return out


def by_heading(flat, named, inside):
    """For a note with no filed total to look for: the title that names it and has the expected rows beneath."""
    best = None
    for k, (n, b, line, label, cells) in enumerate(flat):
        if cells or not named.search(label) or not title_like(label): continue
        number = number_of(label)
        if number is None and len(label) > 60: continue
        below = [x for x in flat[k+1:k+90] if x[0] <= n+1]
        rows = sum(bool(x[4]) and bool(inside.search(x[3])) for x in below)
        if not rows or sum(bool(x[4]) for x in below) < 3: continue
        words = re.sub(r'^[^A-Za-z]*(notes?\s*[\d.]+\s*)?', '', label, flags=re.I)
        score = (number is not None)*20+bool(named.match(words))*12+min(rows, 8)-.0001*k
        if best is None or score > best[0]: best = (score, k)
    return best and best[1]


def heading(flat, k, named, back=70):
    """The nearest title above that names the topic, preferring a numbered one."""
    spare = None
    for j in range(k, max(-1, k-back), -1):
        n, b, line, label, cells = flat[j]
        if cells or not named.search(label) or not title_like(label): continue
        if number_of(label): return j
        if spare is None and len(label) < 60 and label[:1].isupper(): spare = j
    return spare


def extent(flat, k, head, named, limit):
    """First and last line of the note around line k."""
    if head is None:
        if number_of(flat[k][3]): return k, k
        same_block = [j for j in range(len(flat)) if flat[j][:2] == flat[k][:2] and abs(j-k) < 40]
        return same_block[0], min(same_block[-1], k+3)
    number, page = number_of(flat[head][3]), flat[k][0]
    start = head
    if number:  # the same note may begin on an earlier page and be repeated as "Contd."
        for j in range(head-1, -1, -1):
            if flat[j][0] < page-limit: break
            if number_of(flat[j][3]) == number and named.search(flat[j][3]): start = j
    end = k
    for j in range(max(k, head)+1, len(flat)):
        if flat[j][0] >= max(page, flat[start][0]+limit) and flat[j][0] > page or flat[j][0] >= page+limit: break
        label, other = flat[j][3], number_of(flat[j][3])
        if title_like(label) and other and not named.search(label):
            if re.match('note', label, re.I) and not re.match('note', flat[head][3], re.I) and len(other) == 1: break
            if number and other > number and other[:len(number)] != number and other[0] <= number[0]+4: break
            if not number: break
        end = j
    return start, end


if __name__ == '__main__':
    from . import nse
    if len(sys.argv) != 3: raise SystemExit(__doc__)
    held = nse.detailed(sys.argv[2].upper())
    result = read(sys.argv[1], held['annual'], held['basis'] == 'Standalone')
    print(result['end'], result['unit'])
    for note in result['notes']: print(f"{note['title']:42}", 'confirmed    ' if note['confirmed'] else 'not confirmed', sorted({t['page'] for t in note['tables']}))
