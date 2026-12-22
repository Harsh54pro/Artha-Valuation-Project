"""Synthetic data only. No request leaves the machine."""
import json
import pandas as pd
import pytest
from artha import company as c
from artha import nse as n
from test_nse_xbrl import BALANCE, INCOME, part, xbrl

LINK = 'https://nsearchives.nseindia.in/corporate/xbrl/INDAS_%s_WEB.xml'
WHO = dict(symbol='TESTCO', name='Test Company Limited', isin='INE000A01010', industry='Chemicals')


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    def offline(*a, **k): raise AssertionError('network used')
    monkeypatch.setattr(c.requests, 'get', offline)
    monkeypatch.setattr(c.capital, 'STORE', tmp_path/'capital.json'), monkeypatch.setattr(c.capital, 'refresh', lambda: [])
    monkeypatch.setattr(c.industry, 'STORE', tmp_path/'damodaran.json'), monkeypatch.setattr(c.industry, 'start', lambda: None), c.news.held.clear()
    monkeypatch.setattr(n, 'STORE', tmp_path/'filings'), monkeypatch.setattr(c, 'FOLDER', tmp_path/'companies'), monkeypatch.setattr(c, 'UNIVERSE', tmp_path/'universe.json')
    others = [dict(symbol='TESTCOB', name='Another Test Limited', isin='INE000B01010', industry=None), dict(symbol='A&B', name='Alpha and Beta Limited', isin='INE000C01010', industry=None)]
    (tmp_path/'universe.json').write_text(json.dumps([*others, WHO]), encoding='utf8')


def test_search_puts_the_exact_ticker_first_and_finds_names():
    assert [x['symbol'] for x in c.search('testco')] == ['TESTCO', 'TESTCOB']
    assert [x['symbol'] for x in c.search('testco.NS')][0] == 'TESTCO' and c.search('beta')[0]['symbol'] == 'A&B'
    assert c.search('  ') == [] and c.search('zzz') == []


@pytest.mark.parametrize('symbol', ['../x', 'NOPE', '', 'a b'])
def test_unknown_or_unsafe_symbols_are_refused(symbol):
    with pytest.raises(c.CompanyError): c.company(symbol)
    assert c.load(symbol) is None


def test_vendor_statement_keeps_every_line_and_missing_values():
    d = pd.DataFrame({pd.Timestamp('2026-03-31'): [5.0, float('nan'), 100.0], pd.Timestamp('2025-03-31'): [4.0, 3.0, 90.0], pd.Timestamp('2021-03-31'): [None]*3},
                     index=['Net Income', 'Investmentin Financial Assets', 'Total Revenue'])
    s = c.statement(d)
    assert s['cols'] == ['2026-03-31', '2025-03-31'] and [r[0] for r in s['rows']] == ['Total Revenue', 'Investment in Financial Assets', 'Net Income']
    assert s['rows'][1][2:] == [None, 3.0]
    assert c.statement(pd.DataFrame()) is None


def test_peers_are_the_closest_in_size_and_leave_out_the_company():
    quotes = [dict(symbol=s+'.NS', marketCap=m) for s, m in (('BIG', 9000), ('TESTCO', 100), ('NEAR', 120), ('SMALL', 1), ('HALF', 50))]+[dict(symbol='X.BO', marketCap=100), dict(symbol='NOCAP.NS')]
    assert c.nearest('TESTCO', 100, quotes, 3) == ['NEAR', 'HALF', 'BIG'][:3]


def test_filing_index_reads_every_page(monkeypatch):
    row = lambda q, basis='Consolidated', kind='Integrated Filing- Financials': dict(qe_Date=q, consolidated=basis, type=kind, xbrl=LINK % q, pdf_attach=None, broadcast_Date='02-Nov-2026 18:55:59')
    pages = {1: [row('30-SEP-2026'), row('30-SEP-2026', None, 'Integrated Filing- Governance')], 2: [row('31-MAR-2025')]}
    class Reply:
        def __init__(self, d): self.d = d
        def json(self): return self.d
    def fetch(url, page=None, **k): return Reply(dict(data=pages.get(page, []), totalCount=3)) if 'integrated' in url else Reply([dict(toDate='31-Dec-2024', consolidated='Non-Consolidated', xbrl='https://evil.test/x.xml', broadCastDate='06-Feb-2025 19:20:20')])
    monkeypatch.setattr(c, 'fetch', fetch)
    assert [(r['end'], r['filed']) for r in c.filings_index('TESTCO')] == [('2026-09-30', '2026-11-02'), ('2025-03-31', '2026-11-02')]
    pages.pop(2)
    with pytest.raises(ValueError): c.filings_index('TESTCO')  # a short list is reported, not taken as complete


def index(*names, basis='Consolidated'): return [dict(end='2026-03-31', basis=basis, xbrl=LINK % x, pdf=None, filed=None) for x in names]


def test_import_is_repeatable_and_skips_bank_files(monkeypatch):
    calls = []
    monkeypatch.setattr(n, 'download', lambda u: calls.append(u) or xbrl(balance=BALANCE, symbol='TESTCO', isin=WHO['isin']))
    rows = index('1')+index('2', basis='Standalone')+[dict(index('x')[0], xbrl='https://nsearchives.nseindia.in/corporate/xbrl/INTEGRATED_FILING_BANKING_9_WEB.xml')]
    first = c.import_filings(WHO, rows, lambda t: None)
    assert (first['basis'], first['listed'], first['new'], len(first['failed'])) == ('consolidated', 2, 1, 1) and 'Bank' in first['failed'][0]['reason']
    assert c.import_filings(WHO, rows, lambda t: None)['new'] == 0 and len(calls) == 1


@pytest.mark.parametrize('name, lender', [('INTEGRATED_FILING_NBFC_INDAS_1_2_WEB.xml', True), ('BANKING_1_2.xml', True), ('INTEGRATED_FILING_INDAS_1_2_WEB.xml', False), ('INDAS_1_2.xml', False)])
def test_lender_forms_are_told_apart(name, lender): assert bool(c.LENDER.search(name)) == lender


def test_a_file_that_fails_its_checks_is_reported(monkeypatch):
    monkeypatch.setattr(n, 'download', lambda u: xbrl({**INCOME, 'ProfitBeforeTax': (40, 999)}, symbol='TESTCO', isin=WHO['isin']))
    for _ in range(2):  # also when the file is already stored
        out = c.import_filings(WHO, index('1'), lambda t: None)
        assert len(out['failed']) == 1 and 'left out' in out['failed'][0]['reason']
    assert n.detailed('TESTCO')['annual'] == {}


def test_longer_standalone_history_is_read_as_well(monkeypatch):
    seen = []
    monkeypatch.setattr(n, 'download', lambda u: seen.append(u) or xbrl(symbol='TESTCO', isin=WHO['isin']))
    old = [dict(index(f'old{i}', basis='Standalone')[0], end=f'2020-0{i}-28') for i in range(1, 5)]
    assert c.import_filings(WHO, index('1')+old, lambda t: None)['basis'] == 'consolidated and standalone' and len(seen) == 5
    assert c.import_filings(WHO, index('1')+old[:3], lambda t: None)['basis'] == 'consolidated'


def test_old_file_under_a_former_symbol_goes_to_the_company_nse_lists_it_under(monkeypatch):
    monkeypatch.setattr(n, 'download', lambda u: xbrl(old=True, symbol='FORMER'))
    assert c.import_filings(WHO, index('1'), lambda t: None)['new'] == 1
    d = n.detailed('TESTCO')
    assert d['annual']['income']['cols'][0]['end'] == '2026-03-31'
    with pytest.raises(n.FilingError): n.store(xbrl(old=True, symbol='UNKNOWN', face=('9', '9')))  # without a list naming it, it is still refused


def test_detailed_view_joins_years_and_keeps_missing_lines_blank():
    n.store(xbrl(balance=BALANCE, symbol='TESTCO', isin=WHO['isin']))
    n.store(xbrl({**INCOME, 'OtherIncome': (10, 41), 'Income': (110, 1441), 'Expenses': (70, 841), 'EmployeeBenefitExpense': (50, 701)}, symbol='TESTCO', isin=WHO['isin'], year=2025))
    d = n.detailed('TESTCO')['annual']
    find = lambda s, t: next(r for r in d[s]['rows'] if r['label'] == t)
    assert [x['end'] for x in d['income']['cols']] == ['2026-03-31', '2025-03-31'] and find('income', 'Other income')['values'] == [40e6, 41e6]
    assert [x['end'] for x in d['balance']['cols']] == ['2026-03-31'] and find('balance', 'Property, plant and equipment')['values'] == [300e6]
    assert not any(r['label'] == 'Goodwill' for r in d['balance']['rows'])
    assert n.detailed('NOPE') == dict(basis=None, annual={}, interim={})


def test_failed_part_keeps_the_last_good_copy(monkeypatch):
    class Yahoo:
        def Ticker(self, s): return self
        def __getattr__(self, k): raise RuntimeError('down')
    monkeypatch.setattr(c, 'yahoo', Yahoo)
    for f in ('filings_index', 'annual_reports', 'shareholding'): monkeypatch.setattr(c, f, lambda s: [])
    c.write(c.FOLDER/'TESTCO.json', dict(symbol='TESTCO', parts=dict(profile=dict(status='Loaded', time='2026-01-05T00:00:00')), profile=dict(longName='Kept'), reports=['old']))
    for _ in range(2):  # the date stays that of the good copy, however often the source fails
        d = c.collect('TESTCO')
        assert d['parts']['profile']['good'] == '2026-01-05T00:00:00' and d['reports'] == []
    assert d['profile'] == dict(longName='Kept') and d['parts']['profile']['stale'] and not d['parts']['prices']['stale'] and d['parts']['reports']['status'] == 'Loaded'


def test_a_new_collection_never_shows_the_old_copy_while_running(monkeypatch):
    c.write(c.FOLDER/'TESTCO.json', dict(symbol='TESTCO', parts={}, profile=dict(longName='Old')))
    assert c.payload('TESTCO')['data']['profile']['longName'] == 'Old'
    monkeypatch.setitem(c.jobs, 'TESTCO', dict(running=True, text='Starting'))
    assert c.payload('TESTCO')['data'] is None
    monkeypatch.setitem(c.live, 'TESTCO', dict(symbol='TESTCO', parts={}))
    assert 'profile' not in c.payload('TESTCO')['data']
    with pytest.raises(c.CompanyError): c.change_peers('TESTCO', 'A&B', True)


def test_refresh_keeps_the_readers_peer_list(monkeypatch):
    class Yahoo:
        def Ticker(self, s): return type('T', (), dict(info=dict(longName='Test', industry='Any', marketCap=100)))()
        def __getattr__(self, k): raise AssertionError('peers were searched again')
    monkeypatch.setattr(c, 'yahoo', Yahoo)
    monkeypatch.setattr(c, 'peer', lambda yf, s: dict(symbol=s, marketCap=7))
    for f in ('filings_index', 'annual_reports', 'shareholding'): monkeypatch.setattr(c, f, lambda s: [])
    c.write(c.FOLDER/'TESTCO.json', dict(symbol='TESTCO', parts={}, peers=dict(industry='Any', in_industry=2, rows=[dict(symbol='TESTCOB', marketCap=1)])))
    c.change_peers('TESTCO', 'A&B', True), c.change_peers('TESTCO', 'TESTCOB', False)
    d = c.collect('TESTCO')
    assert d['parts']['peers']['status'] == 'Loaded' and d['peers']['rows'] == [dict(symbol='A&B', marketCap=7, chosen=True)]
    with pytest.raises(c.CompanyError): c.change_peers('TESTCO', 'TESTCO', True)


def test_crosscheck_reports_differences_without_changing_them():
    n.store(xbrl(balance=BALANCE, symbol='TESTCO', isin=WHO['isin']))
    table = lambda *rows: dict(annual=dict(cols=['2026-03-31'], rows=[[k, k, v] for k, v in rows]), interim=None)
    data = dict(profile=dict(financialCurrency='INR'), vendor=dict(income=table(('Total Revenue', 1300e6), ('Pretax Income', 500e6)), balance=table(('Total Assets', 600e6)), cash=dict(annual=None)))
    out = {r['field']: (r['nse'], r['yahoo'], r['match']) for r in c.crosscheck('TESTCO', data)}
    assert out == {'Revenue': (1400e6, 1300e6, False), 'Profit before tax': (500e6, 500e6, True), 'Total assets': (600e6, 600e6, True)}
    assert c.crosscheck('TESTCO', dict(data, profile=dict(financialCurrency='USD'))) == []


def test_a_year_of_announcements_is_asked_for_and_an_odd_reply_is_refused(monkeypatch):
    class Reply:
        def __init__(self, d): self.d = d
        def json(self): return self.d
    asked = {}
    monkeypatch.setattr(c, 'fetch', lambda url, **k: asked.update(k) or Reply([dict(desc='Dividend', attchmntText='', an_dt='01-Dec-2026 10:00:00', attchmntFile=None)]))
    assert c.announcements('TESTCO')[0]['kind'] == 'Capital and dividends'
    day = lambda v: c.datetime.strptime(v, '%d-%m-%Y')
    assert (day(asked['to_date'])-day(asked['from_date'])).days == 365
    monkeypatch.setattr(c, 'fetch', lambda url, **k: Reply({'error': 'x'}))
    with pytest.raises(ValueError): c.announcements('TESTCO')


class Shares:
    """A share Yahoo knows, with its forecasts."""
    info = dict(longName='Test', beta=-.05, totalDebt=5, nextFiscalYearEnd=1806451200)
    analyst_price_targets = dict(mean=None)
    revenue_estimate = pd.DataFrame(dict(avg=[9.0, 200.0, 240.0], low=[9.0, 190.0, float('nan')], high=[9.0, 210.0, 260.0], numberOfAnalysts=[1, 4, 3], yearAgoRevenue=[8.0, 160.0, 200.0]), index=['0q', '0y', '+1y'])
    earnings_estimate = pd.DataFrame(index=['0y', '+1y'])
    def Ticker(self, s): return self
    def history(self, **k): return pd.DataFrame(dict(Close=[1.0]), index=[pd.Timestamp('2026-12-01')])


def test_forecasts_carry_their_year_and_missing_ones_stay_missing():
    e = c.estimates(Shares())
    assert [(r['end'], r['average'], r['low'], r['analysts'], r['before']) for r in e['revenue']] == [('2027-03-31', 200, 190, 4, 160), ('2028-03-31', 240, None, 3, 200)] and e['eps'] == [] and e['target'] is None
    none = Shares()
    none.revenue_estimate, none.info = pd.DataFrame(dict(avg=[0, 0], numberOfAnalysts=[0, 0]), index=['0y', '+1y']), {}
    assert c.estimates(none)['revenue'] == []


def test_yahoos_beta_is_never_used(monkeypatch):
    assert 'beta' not in c.PROFILE+c.PEER and 'beta' not in c.peer(Shares(), 'TESTCO')
    monkeypatch.setattr(c.capital, 'betas', lambda share: [dict(key='monthly', beta=1.1, error=.2, count=60)])
    assert c.peer(Shares(), 'TESTCO')['beta'] == 1.1


def test_thin_peer_lists_are_topped_up_with_similar_sizes():
    q = lambda **k: [dict(symbol=s+'.NS', marketCap=m) for s, m in k.items()]
    narrow, wide = q(ME=1000, NEAR=500, TINY=3), q(ME=1000, NEAR=500, BIG=9000, HUGE=90000, MID=1500, NONE=None)
    assert c.fill('ME', 1000, narrow, wide) == (['NEAR', 'MID', 'BIG'], True)
    assert c.fill('ME', 1000, narrow, wide, 2) == (['NEAR', 'MID'], True)
    assert c.fill('ME', 1000, narrow, []) == (['NEAR', 'TINY'], False)  # better than nothing, and shown as very small


@pytest.mark.parametrize('state, when, added', [('CLOSED', 1797933600, True), ('REGULAR', 1797933600, False), ('CLOSED', 1797847200, False)])
def test_a_finished_day_missing_from_the_history_is_added(state, when, added):
    class Ticker:
        info = dict(regularMarketTime=when, currentPrice=448.2, marketState=state, regularMarketVolume=5)
        def history(self, **k): return pd.DataFrame({'Close': [388.8], 'Adj Close': [388.8], 'Volume': [9]}, index=[pd.Timestamp('2026-12-21')])
    days = c.prices(Ticker())['days']
    assert days == [['2026-12-21', 388.8, 388.8, 9]]+([['2026-12-22', 448.2, 448.2, 5]] if added else [])


def test_a_peer_carries_its_earnings_forecast():
    row = Shares()
    row.earnings_estimate = row.revenue_estimate
    assert [r['average'] for r in c.peer(row, 'TESTCO')['eps']] == [200, 240] and c.peer(Shares(), 'TESTCO')['eps'] == []


def test_the_page_is_told_while_the_first_averages_download_runs(monkeypatch):
    held = dict(running=True, text='Downloading', error=None)
    monkeypatch.setattr(c.industry, 'state', held); monkeypatch.setattr(c.industry, 'load', lambda: None)
    assert c.status('TESTCO')['averages']['running'] and c.payload('TESTCO')['averages']['text'] == 'Downloading'
    held.update(running=False, error='No connection')
    assert c.waiting() == dict(running=False, text='Downloading', error='No connection')
    monkeypatch.setattr(c.industry, 'load', lambda: dict(tables={}))  # a saved copy is used while a newer one downloads
    assert c.waiting() is None and c.status('TESTCO')['averages'] is None
