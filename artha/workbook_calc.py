"""Works out the workbook's formulas in Python.

Excel does not calculate a downloaded file until the reader allows editing, and phones and previewers never do. So every formula is saved with its
result. The same sums let the tests compare the workbook with the site. Only the functions the workbook uses are here. Anything else is an error."""
import re, statistics
from decimal import ROUND_HALF_UP, Decimal
from datetime import date, datetime

TOKEN = re.compile(r"""\s*(?:(?P<num>\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)|(?P<str>"(?:[^"]|"")*")|(?P<ref>(?:(?:'[^']+'|[A-Za-z_][A-Za-z0-9_]*)!)?\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?(?![A-Za-z0-9_(]))|(?P<name>[A-Za-z_][A-Za-z0-9_.]*)|(?P<op><>|<=|>=|[-+*/^&=<>(),%]))""")
ZERO = date(1899, 12, 30)


class XlError(Exception): pass


def column(letters):
    n = 0
    for c in letters: n = n*26+ord(c)-64
    return n


def letters(n):
    out = ''
    while n: n, r = divmod(n-1, 26); out = chr(65+r)+out
    return out


def split(ref, home):
    sheet, _, at = ref.rpartition('!')
    a, _, b = at.replace('$', '').partition(':')
    spot = lambda x: (int(re.sub(r'\D', '', x)), column(re.sub(r'\d', '', x)))
    return (sheet.strip("'") or home, *spot(a), *(spot(b) if b else (None, None)))


def number(v):
    if v is None or v == '': 
        if v == '': raise XlError('#VALUE!')
        return 0.0
    if isinstance(v, bool): return float(v)
    if isinstance(v, (int, float)): return float(v)
    if isinstance(v, (date, datetime)): return float((v if type(v) is date else v.date()).toordinal()-ZERO.toordinal())
    if isinstance(v, list): return number(v[0][0]) if len(v) == 1 and len(v[0]) == 1 else fail('#VALUE!')
    raise XlError('#VALUE!')


def fail(code): raise XlError(code)


def truth(v): return v if isinstance(v, bool) else number(v) != 0


def flat(args):
    """The numbers in the arguments. Excel leaves out text and empty cells found inside a range."""
    out = []
    for a in args:
        if isinstance(a, list): out += [number(v) for r in a for v in r if v is not None and not isinstance(v, (str, bool))]
        elif a is not None: out.append(number(a))
    return out


def pairs(y, x):
    rows = [(number(a), number(b)) for a, b in zip((v for r in y for v in r), (v for r in x for v in r)) if not isinstance(a, str) and not isinstance(b, str) and a is not None and b is not None]
    if len(rows) < 3: fail('#DIV/0!')
    my, mx = (sum(c)/len(rows) for c in zip(*rows))
    return len(rows), sum((b-mx)**2 for _, b in rows), sum((a-my)**2 for a, _ in rows), sum((a-my)*(b-mx) for a, b in rows)


def quartile(v, q):
    v = sorted(v)
    if not v: fail('#NUM!')
    i = (len(v)-1)*q/4; low = int(i)
    return v[low]+(v[min(low+1, len(v)-1)]-v[low])*(i-low)


def match(want, where, kind=1):
    line = [v for r in where for v in r]
    if kind == 0:
        for i, v in enumerate(line, 1):
            if v is not None and (v.lower() == want.lower() if isinstance(v, str) and isinstance(want, str) else not isinstance(v, str) and not isinstance(want, str) and v == want): return i
        fail('#N/A')
    if not isinstance(want, (int, float)): fail('#N/A')
    hit = [i for i, v in enumerate(line, 1) if isinstance(v, (int, float)) and v <= want]
    return hit[-1] if hit else fail('#N/A')


def index(area, row, col=None):
    row = int(number(row))
    if col is None: row, col = (row, 1) if len(area) > 1 else (1, row)
    col = int(number(col))
    if not (1 <= row <= len(area) and 1 <= col <= len(area[0])): fail('#REF!')
    v = area[row-1][col-1]
    return 0 if v is None else v


def half_up(v, n):
    """Excel rounds a half away from zero, Python to the even digit."""
    return float(Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-n), ROUND_HALF_UP))


def shape(v, form):
    """TEXT, for the few forms used in titles."""
    v = number(v)
    if form in ('d mmm yyyy', 'mmm yyyy', 'mmm-yy'): 
        d = date.fromordinal(int(v)+ZERO.toordinal()); return {'d mmm yyyy': f'{d.day} {d:%b %Y}', 'mmm yyyy': f'{d:%b %Y}', 'mmm-yy': f'{d:%b-%y}'}[form]
    plus, body = form.startswith('+'), form.split(';')[0].lstrip('+')
    pct, body = body.endswith('%'), body.rstrip('%')
    n = len(body.partition('.')[2]); v = half_up(v*100 if pct else v, n)
    out = f'{abs(v):,.{n}f}' if ',' in body else f'{abs(v):.{n}f}'
    return ('-' if v < 0 else '+' if plus else '')+out+('%' if pct else '')


def product(args):
    line = [[number(v) if v is not None and not isinstance(v, str) else 0 for r in a for v in r] for a in args]
    out = 0
    for t in zip(*line):
        x = 1
        for v in t: x *= v
        out += x
    return out


def mean(v): return sum(v)/len(v) if v else fail('#DIV/0!')


FUNCTIONS = dict(SUM=lambda *a: sum(flat(a)), AVERAGE=lambda *a: mean(flat(a)), MEDIAN=lambda *a: statistics.median(v) if (v := flat(a)) else fail('#NUM!'),
    MIN=lambda *a: min(flat(a), default=0), MAX=lambda *a: max(flat(a), default=0), COUNT=lambda *a: len(flat([x for x in a if not isinstance(x, str)])), ABS=lambda x: abs(number(x)), SQRT=lambda x: number(x)**.5, ROUND=lambda x, n: half_up(number(x), int(n)),
    AND=lambda *a: all(truth(x) for x in a), OR=lambda *a: any(truth(x) for x in a), NOT=lambda x: not truth(x), ISNUMBER=lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
    QUARTILE=lambda a, q: quartile(flat([a]), number(q)), INDEX=index, MATCH=lambda w, a, k=1: match(w, a, number(k)), SUMPRODUCT=lambda *a: product(a), TEXT=shape,
    SLOPE=lambda y, x: (p := pairs(y, x))[3]/p[1], RSQ=lambda y, x: (p := pairs(y, x))[3]**2/p[1]/p[2], STEYX=lambda y, x: ((p := pairs(y, x))[2]-p[3]**2/p[1])**.5/(p[0]-2)**.5, DEVSQ=lambda *a: sum((x-mean(v))**2 for x in v) if (v := flat(a)) else fail('#NUM!'), NA=lambda: fail('#N/A'))


class Reader:
    """Turns one formula into nested functions of the book."""
    def __init__(self, source, home):
        self.home, self.at, self.items = home, 0, []
        spot, body = 0, source.lstrip('=').strip()
        while spot < len(body):
            m = TOKEN.match(body, spot)
            if not m: raise ValueError(f'Cannot read {source!r} at {body[spot:spot+20]!r}')
            self.items.append((m.lastgroup, m[m.lastgroup])); spot = m.end()
        self.run = self.compare()
        if self.at < len(self.items): raise ValueError(f'Left over in {source!r}: {self.items[self.at:]}')

    def peek(self, *ops): return self.at < len(self.items) and self.items[self.at][0] == 'op' and self.items[self.at][1] in ops
    def take(self): self.at += 1; return self.items[self.at-1]
    def need(self, op):
        if not self.peek(op): raise ValueError(f'Expected {op} in {self.items}')
        self.at += 1

    def chain(self, lower, table):
        left = lower()
        while self.peek(*table):
            work, a, b = table[self.take()[1]], left, lower()
            left = lambda book, work=work, a=a, b=b: work(a(book), b(book))
        return left

    def compare(self):
        def same(a, b):
            a, b = ('' if x is None and isinstance(y, str) else 0 if x is None else x for x, y in ((a, b), (b, a)))
            if isinstance(a, str) and isinstance(b, str): return a.lower() == b.lower()
            return not isinstance(a, str) and not isinstance(b, str) and number(a) == number(b)
        def less(a, b):  # Excel puts every text after every number
            if isinstance(a, str) != isinstance(b, str): return isinstance(b, str)
            return a < b if isinstance(a, str) else number(a) < number(b)
        return self.chain(self.join, {'=': same, '<>': lambda a, b: not same(a, b), '<': less, '>': lambda a, b: less(b, a), '<=': lambda a, b: not less(b, a), '>=': lambda a, b: not less(a, b)})

    def join(self):
        word = lambda v: '' if v is None else ('TRUE' if v else 'FALSE') if isinstance(v, bool) else f'{v:.15g}' if isinstance(v, (int, float)) else str(v)
        return self.chain(self.add, {'&': lambda a, b: word(a)+word(b)})

    def add(self): return self.chain(self.times, {'+': lambda a, b: number(a)+number(b), '-': lambda a, b: number(a)-number(b)})
    def times(self): return self.chain(self.power, {'*': lambda a, b: number(a)*number(b), '/': lambda a, b: number(a)/number(b) if number(b) else fail('#DIV/0!')})

    def power(self):
        def up(a, b):
            v = number(a)**number(b)
            return fail('#NUM!') if isinstance(v, complex) else v
        return self.chain(self.sign, {'^': up})

    def sign(self):
        if self.peek('-'): self.at += 1; a = self.sign(); return lambda book: -number(a(book))
        if self.peek('+'): self.at += 1; return self.sign()
        a = self.one()
        while self.peek('%'): self.at += 1; a = (lambda a: lambda book: number(a(book))/100)(a)
        return a

    def one(self):
        kind, v = self.take()
        if kind == 'num': n = float(v); return lambda book: n
        if kind == 'str': s = v[1:-1].replace('""', '"'); return lambda book: s
        if kind == 'ref':
            sheet, r, c, r2, c2 = split(v, self.home)
            if r2 is None:
                one = lambda book: book.get(sheet, r, c)
                one.spot = (sheet, r, c)
                return one
            return lambda book: [[book.get(sheet, i, j) for j in range(c, c2+1)] for i in range(r, r2+1)]
        if kind == 'op' and v == '(':
            a = self.compare(); self.need(')'); return a
        if kind == 'name' and v in ('TRUE', 'FALSE'): return lambda book: v == 'TRUE'
        if kind != 'name': raise ValueError(f'Unexpected {v}')
        self.need('('); args = []
        while not self.peek(')'):
            args.append(self.compare())
            if self.peek(','): self.at += 1
        self.need(')')
        if v == 'IF': return lambda book: args[1](book) if truth(args[0](book)) else args[2](book) if len(args) > 2 else False
        if v == 'IFERROR':
            def attempt(book):
                try: return args[0](book)
                except XlError: return args[1](book)
            return attempt
        if v == 'CHOOSE': return lambda book: args[int(number(args[0](book)))](book)
        work = FUNCTIONS[v]
        # Text in a cell is passed over by these, even when the cell is named on its own.
        if v in ('SUM', 'AVERAGE', 'MEDIAN', 'MIN', 'MAX', 'COUNT'): args = [(lambda k: lambda book: [[book.get(*k)]])(a.spot) if hasattr(a, 'spot') else a for a in args]
        return lambda book: work(*(a(book) for a in args))


class Book:
    """cells: {(sheet, row, column): value or '=formula'}. Results are kept until an input is changed."""
    def __init__(self, cells): self.cells, self.done, self.read = cells, {}, {}

    def get(self, *key):
        if key in self.done:
            v = self.done[key]
            if v is Book: raise RuntimeError(f'{key} depends on itself')
            if isinstance(v, XlError): raise v
            return v
        v = self.cells.get(key)
        if isinstance(v, str) and v.startswith('='):
            if key not in self.read: self.read[key] = Reader(v, key[0]).run
            self.done[key] = Book
            try: v = self.read[key](self)
            except XlError as e:
                self.done[key] = e
                raise
            if isinstance(v, list): v = v[0][0]
            if v is None: v = 0
        elif isinstance(v, (date, datetime)): v = number(v)
        self.done[key] = v
        return v

    def value(self, *key):
        """The result, or the error's name."""
        try: return self.get(*key)
        except XlError as e: return e.args[0]

    def when(self, changes, *key):
        """The result if some inputs were different, as an Excel data table works it out."""
        held, self.done, old = self.done, {}, {k: self.cells.get(k) for k in changes}
        for k, v in changes.items(): self.cells[k] = v; self.read.pop(k, None)
        try: return self.value(*key)
        finally:
            self.done = held
            for k, v in old.items():
                if v is None: self.cells.pop(k)
                else: self.cells[k] = v
                self.read.pop(k, None)
