"""Synthetic data only. No request leaves the machine."""
from datetime import date, timedelta
import pytest
from artha import capital as k

DAY = date(2026, 12, 21)
PAGE = '''<h3>Exchange Rates</h3><th>INR / 1 USD</th><td>: 90.5000</td><h3>Government Securities Market</h3><th>6.20% GS 2029</th><td>: 6.8000% #</td><th> 6.94% GS 2036 </th><td>: 7.2500% #</td>
<th>7.63% GS 2056</th><td>: 7.7000% #</td><th>91 day T-bills</th><td>: 6.1%*</td> * cut-off at the last auction # as on <!--January 27, 2026--> December 21, 2026 <h3>Capital Market</h3> as on December 22, 2026'''
RATES = [['For large non-financial service firms'], ['>', '≤ to', 'Rating is', 'Spread is'], *[[float(i), i+.99, f'X{i}/R{i}', (12-i)/100] for i in range(11)], ['', '', '', ''],
         ['For smaller and riskier firms'], *[[i*2.0, i*2+1.99, f'X{i}/S{i}', (13-i)/100] for i in range(11)], ['For infrastructure companies'], [0.0, 9.0, 'Aaa/AAA', .5]]


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    def offline(*a, **kw): raise AssertionError('network used')
    monkeypatch.setattr(k.requests, 'get', offline)
    monkeypatch.setattr(k, 'STORE', tmp_path/'capital.json'), monkeypatch.setattr(k.industry, 'STORE', tmp_path/'damodaran.json')


def series(moves, start=date(2021, 1, 15)):
    """One price a month, changing by each move in turn."""
    out, v = {start.isoformat(): 100.0}, 100.0
    for i, m in enumerate(moves, 1):
        v *= 1+m
        out[date(2021+i//12, i % 12+1, 15).isoformat()] = v
    return out


MOVES = [.02, -.03, .05, .01, -.02, .04]*10


def test_beta_is_the_slope_against_the_index():
    m = k.measure(series([2*x+.01 for x in MOVES]), series(MOVES), 'month', 60, 24, DAY)
    assert m['beta'] == pytest.approx(2) and m['error'] == pytest.approx(0, abs=1e-6) and m['count'] == 60 and m['fit'] == pytest.approx(1)
    assert k.measure(series([-x for x in MOVES]), series(MOVES), 'month', 60, 24, DAY)['beta'] == pytest.approx(-1)


def test_too_little_history_gives_no_beta():
    assert k.measure(series(MOVES[:23]), series(MOVES), 'month', 60, 24, DAY) is None
    assert k.measure({}, series(MOVES), 'month', 60, 24, DAY) is None and k.measure(series([0]*60), series(MOVES), 'month', 60, 24, DAY) is None


def test_the_unfinished_month_is_left_out_and_a_gap_uses_the_same_dates_for_both():
    share, index = series([2*x for x in MOVES]), series(MOVES)
    last = max(index)
    assert k.measure(share, index, 'month', 60, 24, date.fromisoformat(last))['end'] < last[:7]
    for d in sorted(share)[20:23]: share.pop(d)  # trading was suspended
    m = k.measure(share, index, 'month', 60, 24, DAY)
    assert m['count'] == 57 and m['beta'] == pytest.approx(2, abs=.05)


def test_rbi_page_gives_the_bond_nearest_ten_years_and_its_own_date():
    found, dollar = k.bond(PAGE, DAY)
    assert found == dict(name='6.94% GS 2036', year=2036, rate=pytest.approx(.0725), date='2026-12-21') and dollar == 90.5


@pytest.mark.parametrize('page', ['', PAGE.replace('GS 2036', 'GS 2040'), PAGE.replace(': 7.2500%', ': 72.500%'), PAGE.replace('December 21, 2026', '')])
def test_a_changed_rbi_page_is_refused(page):
    with pytest.raises(ValueError): k.bond(page, DAY)


def test_rating_table_reads_two_groups_and_refuses_a_changed_layout():
    t = k.spreads(RATES)
    assert len(t['large']) == len(t['small']) == 11 and t['large'][0] == [0.0, 'R0', .12] and t['small'][-1] == [20.0, 'S10', .03]
    with pytest.raises(ValueError): k.spreads(RATES[:6])
    with pytest.raises(ValueError): k.spreads([r if r[0] != 3.0 else [3.0, 4, 'X/R', .5] for r in RATES])


class Reply:
    headers = {'Last-Modified': 'Fri, 09 Jan 2026 10:00:00 GMT'}
    def __init__(self, data=None, text='', content=b''): self.data, self.text, self.content = data, text, content
    def json(self): return self.data


def rows(name, start, end, price=100.0):
    a, b = (k.datetime.strptime(x, '%d-%m-%Y').date() for x in (start, end))
    days = [a+timedelta(days=i) for i in range((b-a).days+1) if (a+timedelta(days=i)).weekday() < 5]
    return [dict(EOD_INDEX_NAME=name.title(), EOD_TIMESTAMP=d.strftime('%d-%b-%Y').upper(), EOD_CLOSE_INDEX_VAL=price) for d in days]


def test_index_history_is_asked_for_in_pieces_nse_can_answer(monkeypatch):
    asked = []
    monkeypatch.setattr(k, 'ask', lambda url, **p: asked.append(p) or Reply(dict(data=rows(p['indexType'], p['from'], p['to']))))
    got = k.closes('NIFTY 50', date(2025, 12, 1), DAY)
    assert len(asked) == 5 and min(got) == '2025-12-01' and max(got) == '2026-12-21' and len(got) == 276
    monkeypatch.setattr(k, 'ask', lambda url, **p: Reply(dict(data=rows('NIFTY 50', '01-01-2026', '30-06-2026')[:70])))
    with pytest.raises(ValueError): k.closes('NIFTY 50', date(2026, 1, 1), date(2026, 3, 31))  # a cut-off reply looks complete
    monkeypatch.setattr(k, 'ask', lambda url, **p: Reply(dict(data=[])))
    with pytest.raises(ValueError): k.closes('NIFTY 50', date(2026, 1, 1), date(2026, 3, 31))


def test_a_failed_source_keeps_the_last_good_copy_and_is_named(monkeypatch):
    def ask(url, **p):
        if url == k.RBI: return Reply(text=PAGE.replace('GS 2036', f'GS {date.today().year+10}'))
        if url == k.RATINGS: return Reply()
        return Reply(dict(data=rows(p['indexType'], p['from'], p['to'])))
    monkeypatch.setattr(k, 'ask', ask), monkeypatch.setattr(k.industry, 'sheets', lambda *a, **kw: [RATES])
    assert k.refresh() == [] and k.load()['ratings']['updated'] == '2026-01-09'
    def down(url, **p): raise OSError
    monkeypatch.setattr(k, 'ask', down)
    assert k.refresh() == []  # nothing is due yet
    monkeypatch.setattr(k, 'old', lambda *a: True)
    failed, held = k.refresh(), k.load()
    assert len(failed) == 4 and 'RBI' in failed[2] and held['bond']['date'] == '2026-12-21' and len(held['index']['NIFTY 50']) > 1200


def filing(extra=(), **change):
    v = {'Total profit before exceptional items and tax': 100, 'Total profit before tax': 80, 'Finance costs': 10, 'Other income': 20, 'Total tax expenses': 20, **change}
    table = lambda items: dict(cols=[dict(end='2026-03-31'), dict(end='2025-03-31')], rows=[dict(label=a, role='line', values=[b, 1]) for a, b in items if b is not None])
    return dict(annual=dict(income=table(v.items()), balance=table([('Borrowings, non-current', 30), ('Borrowings, current', 20), *extra])))


def test_debt_cover_and_tax_come_from_the_filing():
    b = k.borrowing(filing([('Lease liabilities', 5), ('Lease liabilities', 3), ('Net investment in lease', 99), ('Total lease liabilities', 8)]), None, 'INR')
    assert (b['loans'], b['lease'], b['lease_source'], b['ebit'], b['cover'], b['tax']) == (50, 8, 'NSE filing', 90, 9, .25)


def test_missing_figures_stay_missing():
    yahoo = dict(balance=dict(annual=dict(cols=['2026-03-31'], rows=[['Leases', 'Capital Lease Obligations', 7]])))
    assert k.borrowing(filing(), yahoo, 'INR')['lease'] == 7 and k.borrowing(filing(), yahoo, 'USD')['lease'] is None
    assert k.borrowing(filing(), None, 'INR')['lease'] is None and k.borrowing(filing(**{'Finance costs': None}), None, 'INR')['cover'] is None
    assert k.borrowing({}, None, 'INR') is None


def test_view_converts_a_dollar_peers_debt_and_picks_the_size_table():
    k.STORE.write_text(k.json.dumps(dict(usd=dict(rate=100), ratings=k.spreads(RATES))), encoding='utf8')
    peers = [dict(symbol='A', financialCurrency='USD', totalDebt=2, marketCap=1000, beta=1.1), dict(symbol='B', financialCurrency='EUR', totalDebt=2, marketCap=1000), dict(symbol='C', financialCurrency='INR', totalDebt=100, marketCap=1000)]
    v = k.view('X', 'X', dict(profile=dict(marketCap=6e11, financialCurrency='INR'), peers=dict(rows=peers), filed=filing()))
    assert [p['leverage'] for p in v['peers']] == [.2, None, .1] and v['size'] == 'large' and v['betas'] == [] and v['bond'] is None
    v = k.view('X', 'X', dict(profile=dict(marketCap=4e11), filed=filing()), lender=True)
    assert v['size'] == 'small' and v['debt'] is None


def test_the_shared_copy_never_uses_another_modules_file():
    text = (k.industry.CACHE.parent/'artha'/'capital.py').read_text(encoding='utf8')
    assert "CACHE/'capital.json'" in text and 'market.json' not in text  # market.json holds saved tables that cannot be rebuilt
