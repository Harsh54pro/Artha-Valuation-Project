"""The Excel workbook against the page. The page's own JavaScript is run on two companies, and every method must agree.
The companies are invented (made_up.py). If test_workbook.json.gz is present, the same tests also run on two real ones. That file holds collected data, so it is never published.
If a valuation rule changes on the page and not in workbook_pages.py, these tests fail."""
from pathlib import Path
import copy, gzip, io, json, re, shutil, subprocess, zipfile
import pytest
from artha import capital, industry, workbook
from demo import made_up
from artha.workbook_calc import Book, XlError
from artha.workbook_trace import CRORE, Cell

ROOT = Path(__file__).parent
REAL = ROOT/'test_workbook.json.gz'
SETS = {'made up': (made_up.saved(), 'EXAMPLE', 'EXBANK')}
if REAL.exists(): SETS['collected'] = (json.loads(gzip.decompress(REAL.read_bytes())), 'HAVELLS', 'HDFCBANK')
COMPANY, BANK = 'company', 'bank'
FIRST, SECOND, PEER = 'first part', 'second part', 'first peer'  # Replaced by each company's own names in picks().
CASES = {
    'plain': (COMPANY, {}),
    'rates': (COMPANY, dict(edits=dict(bond=.07, erp=.075, share=.12, tax=.2, margin=.02), betaPick='peers')),
    'plan': (COMPANY, dict(plan=dict(years=15, g1=.14, g3=.11, margin=.15, capex=.04, depreciation=.02, working=.05, g=.045, roic=.2))),
    'income': (COMPANY, dict(ri=dict(e1=28, e2=33, roe=.17, payout=.4, g=.04, lasts=.8), mix=dict(residual=1, dcf=0))),
    'peers': (COMPANY, dict(comp=dict(peers={PEER: False}, ways=dict(pb=True, pe1=False)))),
    'parts': (COMPANY, dict(sotp=dict(rows={FIRST: dict(multiple=18), SECOND: dict(way='sales', industry='Software (System & Application)')}, discount=.1, extra=5e9, place='Global', basis='half'))),
    'long': (COMPANY, dict(plan=dict(years=20), betaPick='own')),
    'bank': (BANK, {}),
    'bank changed': (BANK, dict(edits=dict(beta=1.3), ri=dict(roe=.15), comp=dict(ways=dict(pe2=True)))),
}


class Saved:
    def __init__(self, name): self.all, *self.symbols = SETS[name]
    def symbol(self, kind): return self.symbols[kind == BANK]
    def get(self, kind=COMPANY): return copy.deepcopy(self.all['companies'][self.symbol(kind)])
    def picks(self, kind, p):
        d = self.all['companies'][self.symbol(kind)]
        if kind == BANK: return p
        own = dict(zip((FIRST, SECOND), (r['key'] for r in d['sum']['rows'])), **{PEER: d['peers']['rows'][0]['symbol']})
        swap = lambda v: {own.get(k, k): swap(x) for k, x in v.items()} if isinstance(v, dict) else v
        return swap(p)


@pytest.fixture(scope='module', params=SETS)
def saved(request): return Saved(request.param)


@pytest.fixture(scope='module')
def states(saved):
    if not shutil.which('node'): pytest.skip('Node is not installed')
    asked = [dict(symbol=saved.symbol(k), data=saved.get(k), picks=saved.picks(k, p)) for k, p in CASES.values()]
    done = subprocess.run(['node', str(ROOT/'test_state.js')], input=json.dumps(asked), capture_output=True, text=True, encoding='utf8', timeout=60)
    assert done.returncode == 0, done.stderr[-800:]
    return dict(zip(CASES, json.loads(done.stdout)))


@pytest.fixture(autouse=True)
def averages(request, monkeypatch):
    if 'saved' in request.fixturenames:
        held = request.getfixturevalue('saved').all
        monkeypatch.setattr(industry, 'load', lambda: held['industry'])
        # The workbook also reads index levels. Without these the invented shares would be measured against whatever is saved on this computer.
        if 'capital' in held: monkeypatch.setattr(capital, 'load', lambda: held['capital'])


def made(case, states, saved): return workbook.build(saved.get(CASES[case][0]), states[case])
def near(a, b): return not isinstance(a, str) and a == pytest.approx(b, rel=1e-6)


@pytest.mark.parametrize('case', CASES)
def test_every_method_gives_the_page_figure(case, states, saved):
    m, s = made(case, states, saved), states[case]
    assert not m.errors
    wanted = {'DCF!$H$48': 'dcf', 'Residual_Income!$C$60': 'residual'}
    for x in s['methods']:
        r = 11+['dcf', 'residual', 'comps', 'parts'].index(x['key'])
        if x.get('value') is None: assert m.book.value('Summary', r, 3) == 'n.a.'; continue
        assert [near(m.book.value('Summary', r, c), x[k]) for c, k in ((3, 'value'), (4, 'low'), (5, 'high'))] == [True]*3, x['key']
    assert near(m.book.value('Summary', 6, 3), s['headline']) and near(m.book.value('WACC', 27, 5), s['equity']) and near(m.book.value('WACC', 25, 5), s['beta'])
    if s['capital'] is not None and case[:4] != 'bank': assert near(m.book.value('WACC', 29, 5), s['capital'])


def test_file_has_tables_charts_and_saved_results(states, saved):
    m = made('plain', states, saved); body = m.save()
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        assert z.testzip() is None
        sheets = {n: z.read(n).decode('utf8') for n in z.namelist() if n.startswith('xl/worksheets/sheet')}
        assert sum(x.count('t="dataTable"') for x in sheets.values()) == 5
        charts = [z.read(n).decode('utf8') for n in z.namelist() if n.startswith('xl/charts/chart')]
        assert len(charts) >= 20 and all(re.search(r'<c:f>', c) for c in charts)
    import openpyxl
    book = openpyxl.load_workbook(io.BytesIO(body), data_only=True)
    names = book.sheetnames
    assert names[0] == 'Cover' and names.index('Checks') < names.index('RAW_DATA') < names.index('NSE_Income')
    assert book['Summary']['C6'].value == pytest.approx(states['plain']['headline'])


def test_colours_say_what_a_cell_is(states, saved):
    m = made('plain', states, saved)
    for n, p in m.pages.items():
        for (r, c), look in p.styles.items():
            v = p.cells.get((r, c)); formula = isinstance(v, str) and v.startswith('=')
            if look.get('font_color') == workbook.BLUE: assert not formula, (n, r, c)
            if look.get('font_color') == workbook.RED: assert not formula, (n, r, c)
    # Projected cash flows, multiples and results are formulas all the way.
    for n, r, c in (('DCF', 20, 9), ('DCF', 48, 8), ('DCF', 8, 8), ('Comparables', 10, 11), ('Sum_of_Parts', 7, 18), ('Residual_Income', 43, 9), ('WACC', 27, 5), ('Summary', 6, 3)): assert str(m.pages[n].cells[r, c]).startswith('=')


def test_a_change_moves_everything_after_it(states, saved):
    m = made('plain', states, saved); was = m.book.value('Summary', 6, 3), m.book.value('DCF', 48, 8)
    row = next(r for (r, c), v in m.pages['NSE_Income'].cells.items() if c == 2 and v == 'Revenue from operations'); last = max(c for r, c in m.pages['NSE_Income'].cells if r == row)
    for key, v in ((('Assumptions', 21, 4), .3), (('Assumptions', 6, 4), 2), (('NSE_Income', row, last), 30000.)):
        now = m.book.when({key: v}, 'Summary', 6, 3), m.book.when({key: v}, 'DCF', 48, 8)
        assert now[0] > was[0] and now[1] > was[1], key


def test_words_from_outside_never_become_formulas(states, saved):
    d = saved.get(); bad = '=HYPERLINK("http://x","y")'
    d['profile']['longBusinessSummary'] = d['peers']['rows'][0]['name'] = d['announcements'][0]['subject'] = d['sum']['rows'][0]['name'] = bad
    m = workbook.build(d, states['plain'])
    assert not [k for p in m.pages.values() for k, v in p.cells.items() if isinstance(v, str) and v.startswith('=HYPER')]


def test_missing_parts_are_left_out_not_zero(states, saved):
    d = saved.get(); d['estimates'] = d['shareholding'] = d['announcements'] = d['events'] = None; d['profile'].pop('longBusinessSummary')
    m = workbook.build(d, states['plain'])
    assert not m.errors and m.book.value('Assumptions', 64, 3) == 'n.a.' and m.save()


def test_cell_remembers_its_source():
    a, b, share = Cell(5e9, 'A!$B$2', 1), Cell(2e9, 'A!$B$3', 1), Cell(4., 'A!$B$4', 0)
    assert float(a-b) == 3e9 and (a-b).p == 1 and Book({('A', 2, 2): 500., ('A', 3, 2): 200., ('X', 1, 1): '='+(a-b).formula}).value('X', 1, 1) == 300
    assert not isinstance(a+share, Cell)  # money and rupees a share do not add up
    assert float(-a) == -5e9 and CRORE == 10**7


@pytest.mark.parametrize('f, want', [('=1+2*3^2', 19), ('=-2^2', 4), ('=IF(A1="",7,A1)', 7), ('=IFERROR(1/0,"n.a.")', 'n.a.'), ('=SUM(B1:B3)', 3), ('=MEDIAN(B1:B3)', 1.5), ('=SUMPRODUCT(B1:B3,B1:B3)', 5), ('=QUARTILE(C1:C5,1)', 2), ('=MATCH(2.5,C1:C5,1)', 2), ('=INDEX(C1:C5,4)', 4), ('=TEXT(1234.5,"#,##0")&"x"', '1,235x'), ('=AND(1<2,"a"="A")', True), ('=MATCH("n.a.",C1:C5,1)', '#N/A'), ('=B2+1', '#VALUE!'), ('=10%*50', 5)])
def test_calculator_follows_excel(f, want):
    cells = {('S', 1, 2): 1., ('S', 2, 2): 'text', ('S', 3, 2): 2., **{('S', i, 3): float(i) for i in range(1, 6)}, ('S', 9, 9): f}
    got = Book(cells).value('S', 9, 9)
    assert got == want if isinstance(want, (str, bool)) else got == pytest.approx(want)
