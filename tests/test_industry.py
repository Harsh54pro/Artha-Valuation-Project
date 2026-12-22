"""Synthetic data only. No request leaves the machine."""
import io, json
import openpyxl
import pytest
from artha import industry as i

HEAD = ['Industry  Name', 'Number of firms', 'Beta ', 'D/E Ratio', 'EV/EBIT', 'EV/EBIT']


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    def offline(*a, **k): raise AssertionError('network used')
    monkeypatch.setattr(i.requests, 'get', offline), monkeypatch.setattr(i.requests, 'head', offline)
    monkeypatch.setattr(i, 'STORE', tmp_path/'damodaran.json'), i.held.clear(), i.state.update(running=False, text='', error=None)


def test_columns_are_found_by_heading_and_repeats_are_kept_apart():
    t = i.table([['Date updated:', 46027.0], [], HEAD, ['Paint', 12.0, 1.1, 0.2, 9.0, 8.0], ['Rope', 3.0, 'NA', '', float('nan'), 0.0]])
    assert t['Paint']['values'][('beta', 0)] == 1.1 and (t['Paint']['values'][('ev/ebit', 0)], t['Paint']['values'][('ev/ebit', 1)]) == (9.0, 8.0)
    assert t['Rope']['values'][('beta', 0)] is None and t['Rope']['values'][('ev/ebit', 0)] is None and t['Rope']['values'][('ev/ebit', 1)] == 0
    assert i.table([['Variables', 'x']]) is None


def test_an_industry_with_no_company_has_no_figures():
    assert i.table([HEAD, ['Water', 0.0, 0.0, 0.0, 0.0, 0.0]])['Water'] == dict(firms=0, values={})


def test_labels_with_a_gap_before_the_number():
    rows = [['Long Term Treasury bond rate =', '', '', .04], ['Risk Premium to Use for Equity =', '', '', .07, 'text', '', 0.0], ['Expected inflation rate in Rupees =', '', .05], ['Expected inflation rate in US $ =', '', 'n/a']]
    assert i.assumptions(rows) == dict(riskfree=.04, erp=.07, inflation=.05, us_inflation=None)
    assert i.dated([['Date updated:', 46027.0]]) == '2026-01-05' and i.dated([['Date updated:', 'soon']]) is None


def listing():
    return [['Company Name', 'Exchange:Ticker', 'Industry Group', 'Country'], ['Test Co Limited (NSEI:TESTCO)', 'NSEI:TESTCO', 'Paint', 'India'], ['Rope & Twine Ltd (BSE:500001)', 'BSE:500001', 'Rope', 'India'],
            ['Test Abroad (NYSE:TESTAB)', 'NYSE:TESTAB', 'Banks', 'United States'], *([f'Peer {n} (NSEI:P{n})', f'NSEI:P{n}', 'Rope' if n < 4 else 'Paint', 'India'] for n in range(1, 6))]


def test_company_is_matched_by_ticker_then_name_then_agreeing_peers():
    data = dict(zip(('tickers', 'names'), i.companies(listing())))
    assert i.match(data, 'TESTCO', 'Renamed Limited')[0] == 'Paint'
    assert i.match(data, 'ROPE', 'Rope and Twine Limited')[0] == 'Rope'
    assert i.match(data, 'TESTAB', 'Test Abroad Limited')[0] is None
    found, how = i.match(data, 'NEW', 'New Limited', ['P1', 'P2', 'P3', 'P4'])
    assert found == 'Rope' and '3 of its 4' in how
    assert i.match(data, 'NEW', 'New Limited', ['P1', 'P2', 'P4', 'P5'])[0] is None and i.match(data, 'NEW', 'New Limited')[0] is None


def country_file(erp=.07):
    book = openpyxl.Workbook()
    s = book.active
    s.title = 'ERPs by country'
    for r in (['Date of update:', '2026-07-01'], ['Enter the current risk premium for a mature equity market', None, None, None, .042],
              ['Country', 'Region', "Moody's rating", 'Rating-based Default Spread', 'Total Equity Risk Premium', 'Country Risk Premium'], ['Indonesia', 'Asia', 'Baa2', .01, .06, .02], ['India', 'Asia', 'Baa3', .0175, erp, .027]): s.append(r)
    s = book.create_sheet('Regional breakdown')
    for r in (['Country', 'Corporate Tax Rate'], ['India', .3]): s.append(r)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def test_country_risk_reads_india_only_and_refuses_a_file_without_it():
    assert i.country(country_file()) == dict(rating='Baa3', spread=.0175, erp=.07, crp=.027, tax=.3, updated='2026-07-01', mature=.042)
    with pytest.raises(ValueError): i.country(country_file(None))


class Reply:
    def __init__(self, url, content=b''): self.url, self.content, self.headers = url, content, {'Last-Modified': 'then'}


@pytest.fixture
def site(monkeypatch):
    seen = []
    def ask(url, method='get'):
        seen.append((method, url.rsplit('/', 1)[1]))
        if url == i.PAGE: return Reply(url, b'<a href="x/ctryprem.xlsx">a</a><a href="x/ctrypremJan26.xlsx">b</a><a href="x/ctrypremJuly26.xlsx">c</a><a href="x/ctrypremJuly25.xlsx">d</a>')
        return Reply(url, country_file() if 'ctryprem' in url else url.encode())
    def sheets(body, first=False):
        file = body.decode().rsplit('/', 1)[1]
        if file == 'indname.xls': return [listing()]
        if file == 'peGlobal.xls': raise i.xlrd.XLRDError('damaged')
        return [[['Notes']], [['Date updated:', 46027.0], HEAD, *([n, 30.0, 1.5, .2, 9.0, 8.0] for n in ['Paint', 'Rope']+[f'I{k}' for k in range(60)])]]
    monkeypatch.setattr(i, 'ask', ask), monkeypatch.setattr(i, 'sheets', sheets)
    return seen


def test_one_copy_is_built_then_reused_until_a_new_edition(site, monkeypatch):
    d = i.refresh()
    assert ('get', 'ctrypremJuly26.xlsx') in site and d['updated'] == '2026-01-05' and d['missing'] == ['peGlobal'] and d['tables']['Paint']['India']['values']['Beta (with debt)'] == 1.5
    assert d['tables']['Paint']['India']['values']['Gross margin'] is None  # heading not in that file
    site.clear(); i.refresh(); assert site == []
    i.save(dict(i.load(), checked='2020-01-01T00:00:00+00:00')); i.held.clear()
    i.refresh(); assert len(site) == 3 and ('get', 'indname.xls') not in site  # only asked whether anything changed
    i.save(dict(i.load(), checked='2020-01-01T00:00:00+00:00', edition=dict(version=0))); i.held.clear()
    i.refresh(); assert ('get', 'indname.xls') in site


def test_view_shows_the_match_or_the_readers_choice(site):
    assert 'groups' not in i.view('TESTCO', 'Test Co Limited')
    i.refresh()
    v = i.view('TESTCO', 'Test Co Limited')
    assert v['industry'] == v['found'] == 'Paint' and v['firms'] == dict(India=30, Emerging=30, Global=30) and v['groups'][0]['rows'][0]['values'] == [1.5]*3
    assert i.view('TESTCO', 'Test Co Limited', (), 'Rope')['industry'] == 'Rope' and i.view('TESTCO', 'Test Co Limited', (), '<script>')['industry'] == 'Paint'
    none = i.view('NEW', 'New Limited')
    assert none['industry'] is None and none['groups'] == [] and none['country']['rating'] == 'Baa3'
    json.dumps(v, allow_nan=False)
