"""Numbers that remember which cell of the workbook they came from.

The site's own readers (dcf.py, parts.py, residual.py, capital.py) are given these in place of plain numbers. Whatever they add, subtract or divide
then carries its own Excel formula, so the workbook links back to the filed line without a second copy of the reading rules.

p counts powers of a crore. Money is shown in crore on the sheets (p=1) but the readers work in rupees. A per-share figure has p=0."""
CRORE = 10**7
ATOM, TIMES, PLUS = 3, 2, 1  # how tightly a formula holds together, to know when it needs brackets


def text(n):
    """A plain number as Excel would write it."""
    return repr(int(n)) if float(n) == int(n) and abs(n) < 1e15 else repr(float(n))


class Cell(float):
    def __new__(cls, value, formula, p=0, hold=ATOM):
        self = super().__new__(cls, value)
        self.formula, self.p, self.hold = formula, p, hold
        return self

    @property
    def shown(self):
        """What the cell should display."""
        return float(self)/CRORE**self.p

    def inside(self, need): return self.formula if self.hold >= need else f'({self.formula})'

    def plus(self, other, sign, back=False):
        a, b = (other, self) if back else (self, other)
        value = float(a)+sign*float(b)
        if not isinstance(other, Cell):
            if other == 0 and (sign > 0 or not back): return self
            if other == 0: return Cell(value, '-'+self.inside(TIMES), self.p, PLUS)
            other = Cell(other, text(other/CRORE**self.p), self.p)
            a, b = (other, self) if back else (self, other)
        if a.p != b.p: return value  # rupees and a per-share figure have no common unit, so the link is dropped and not guessed
        return Cell(value, a.formula+('+' if sign > 0 else '-')+(b.formula if sign > 0 else b.inside(TIMES)), a.p, PLUS)

    def scale(self, other, divide=False, back=False):
        if not isinstance(other, Cell):
            if other == 1 and not back: return self
            other = Cell(other, text(other))
        a, b = (other, self) if back else (self, other)
        value = float(a)/float(b) if divide else float(a)*float(b)
        return Cell(value, a.inside(TIMES)+('/' if divide else '*')+b.inside(ATOM if divide else TIMES), a.p-b.p if divide else a.p+b.p, TIMES)

    def __add__(self, o): return self.plus(o, 1)
    def __radd__(self, o): return self.plus(o, 1, True)
    def __sub__(self, o): return self.plus(o, -1)
    def __rsub__(self, o): return self.plus(o, -1, True)
    def __mul__(self, o): return self.scale(o)
    def __rmul__(self, o): return self.scale(o, back=True)
    def __truediv__(self, o): return self.scale(o, True)
    def __rtruediv__(self, o): return self.scale(o, True, True)
    def __neg__(self): return Cell(-float(self), '-'+self.inside(TIMES), self.p, PLUS)
    def __abs__(self): return Cell(abs(float(self)), f'ABS({self.formula})', self.p)
    def __pos__(self): return self


def put(v):
    """What to write in a cell for a figure from the readers: its formula, or the bare number in crore or rupees when it has no source."""
    return '='+v.formula if isinstance(v, Cell) else v
