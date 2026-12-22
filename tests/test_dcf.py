"""Synthetic data only. No request leaves the machine."""
import pytest
from artha import dcf as d

INCOME = {'Revenue from operations': 1000, 'Other income': 20, 'Finance costs': 10, 'Depreciation, depletion and amortisation expense': 50, 'Total profit before exceptional items and tax': 160, 'Exceptional items': -30, 'Total profit before tax': 130}
CASH = {'Net cash flows from (used in) operating activities': 150, 'Purchase of property, plant and equipment': 80, 'Purchase of other long-term assets': 500, 'Proceeds from sales of property, plant and equipment': 5, 'Payments of lease liabilities': 7}
BALANCE = [('Trade receivables, current', 100), ('Inventories', 60), ('Total of other current assets', 20), ('Total of other current financial assets', 999), ('#Non-current liabilities', None), ('Total Trade payable', 3), ('#Current liabilities', None), ('Total Trade payable', 70),
           ('Total of other current liabilities', 10), ('Provisions, current', 5), ('Cash and cash equivalents', 40), ('Bank balance other than cash and cash equivalents', 2), ('Non-current investments', 8), ('Total equity', 500), ('Total assets', 1000), ('Loans, current', 150)]


def table(rows, ends): return dict(cols=[dict(end=e) for e in ends], rows=[dict(label=k.lstrip('#'), role='heading' if k[0] == '#' else 'line', values=[v]*len(ends)) for k, v in rows])


def annual(ends=('2026-03-31', '2025-03-31'), **drop):
    keep = lambda t: [(k, v) for k, v in (t.items() if isinstance(t, dict) else t) if k not in drop.get('without', ())]
    return dict(income=table(keep(INCOME), ends), balance=table(keep(BALANCE), ends), cash=table(keep(CASH), ends))


def test_a_year_is_read_from_the_right_lines():
    y = d.year(annual(), '2026-03-31')
    assert (y['revenue'], y['ebit'], y['depreciation'], y['capex'], y['leases'], y['operating']) == (1000, 150, 50, 75, 7, 150)  # one-off items and unclear long-term assets are left out
    assert y['working'] == 100+60+20-70-10-5  # the payables under current liabilities, not the first row of that name
    assert y['bridge'] == dict(cash=42, current=0, noncurrent=8, associates=0, minority=0) and y['lending'] == .15 and y['equity'] == 500 and not y['split']


def test_missing_figures_are_not_guessed():
    y = d.year(annual(without=('Finance costs', 'Purchase of property, plant and equipment')), '2026-03-31')
    assert y['ebit'] is None and y['capex'] is None and 'working' in y
    assert 'capex' not in d.year(dict(income=annual()['income']), '2026-03-31') and d.year(annual(), '2020-03-31') == dict(end='2020-03-31')


def test_a_changed_year_end_starts_a_new_run():
    ends = lambda *e: [dict(end=x) for x in e]
    assert len(d.run(ends('2026-03-31', '2025-03-31', '2024-03-31'))) == 3
    assert len(d.run(ends('2026-03-31', '2025-09-30', '2024-09-30'))) == 1 and len(d.run(ends('2026-03-31', '2024-03-31'))) == 1


def test_lease_payments_filed_as_zero_beside_real_ones_are_unknown():
    assert [y['leases'] for y in d.run([dict(end='2026-03-31', leases=0), dict(end='2025-03-31', leases=9)])] == [None, 9]
    assert [y['leases'] for y in d.run([dict(end='2026-03-31', leases=0), dict(end='2025-03-31', leases=0)])] == [0, 0]


def paid(end, capital, basic=10, diluted=8.0):
    return dict(income=table([('Paid-up equity share capital', capital), ('Face value of equity share capital', 2), ('Basic earnings (loss) per share from continuing and discontinued operations', basic), ('Diluted earnings (loss) per share from continuing and discontinued operations', diluted)], [end]))


def test_the_newest_share_count_is_used_with_options():
    s = d.shares(dict(annual=paid('2026-03-31', 200, 10, 9.5), interim=paid('2026-09-30', 400)))
    assert s['count'] == 200 and s['end'] == '2026-09-30' and s['dilution'] == pytest.approx(10/9.5)
    assert d.shares(dict(annual=paid('2026-03-31', 200, -5, -5)))['dilution'] == 1 and d.shares({}) is None  # a loss has no dilution


def test_view_adds_the_price_and_dividends_since_the_balance_sheet():
    prices = dict(days=[['2026-12-18', 90.0], ['2026-12-21', 100.0]], events=[['2027-01-05', 'Dividend', 9.0], ['2026-06-01', 'Dividend', 3.0], ['2026-05-01', 'Split', 2.0], ['2026-03-31', 'Dividend', 5.0]])
    data = dict(filed=dict(annual=annual(), basis='Consolidated'), prices=prices)
    v = d.view(data)
    assert v['paid'] == 3 and v['price'] == dict(date='2026-12-21', close=100.0) and v['base'] == '2026-03-31' and not v['broken']
    assert d.view(data, lender=True) is None and d.view(dict(filed=dict(annual={}))) is None
    assert d.view(dict(filed=dict(annual=dict(income=annual()['income']))))['base'] is None


def test_a_stretched_year_is_noticed_from_its_quarters():
    quarter = lambda v: table([('Revenue from operations', v)], ['2026-03-31', '2025-12-31', '2025-09-30', '2025-06-30', '2025-03-31'])
    seen = lambda v: d.view(dict(filed=dict(annual=annual(), interim=dict(income=quarter(v)))))
    assert seen(250)['quarters'] == 1000 and not seen(250)['stretched'] and seen(170)['stretched']
    three = lambda v: d.view(dict(filed=dict(annual=annual(), interim=dict(income=table([('Revenue from operations', v)], ['2026-03-31', '2025-09-30', '2025-06-30'])))))
    assert three(170)['stretched'] and not three(220)['stretched']  # one season may be missing, so the margin is wider
    few = dict(income=table([('Revenue from operations', 100)], ['2026-03-31', '2025-12-31']))
    assert d.view(dict(filed=dict(annual=annual(), interim=few)))['quarters'] is None  # not enough quarters to say


def test_twelve_months_needs_four_quarters_in_a_row():
    ends = ['2026-09-30', '2026-06-30', '2026-03-31', '2025-12-31', '2025-09-30']
    t = d.twelve(dict(interim=dict(income=table(INCOME.items(), ends))))
    assert (t['end'], t['revenue'], t['ebitda'], t['exceptional'], t['before']) == ('2026-09-30', 4000, 800, -120, 640)
    assert d.twelve(dict(interim=dict(income=table(INCOME.items(), [ends[0], *ends[2:]])))) is None and d.twelve({}) is None
    part = table([(k, v) for k, v in INCOME.items() if k != 'Finance costs'], ends)
    assert d.twelve(dict(interim=dict(income=part)))['ebitda'] is None


def told(day, subject, text='', kind='Routine'): return dict(time=day+'T10:00:00', subject=subject, text=text, kind=kind)


QIP = 'Allotment of 7,000 securities pursuant to Qualified Institution Placement at its meeting'
DAYS = [['2026-06-01', 50.0], ['2026-10-23', 90.0], ['2026-10-27', 95.0]]


def test_shares_sold_to_large_investors_after_the_accounts_are_counted_once():
    rows = [told('2026-10-26', 'Allotment of Securities', QIP), told('2026-10-26', 'Allotment of Securities', QIP), told('2026-03-01', 'Allotment of Securities', QIP), told('2026-11-04', 'Allotment of Securities', 'Allotment of 900 securities pursuant to Non Convertible Securities'), told('2026-11-05', 'Allotment of Securities', 'Allotment of 50 securities pursuant to ESOP/ESPS')]
    data = dict(announcements=rows, prices=dict(days=DAYS, events=[]))
    assert d.placed(data, '2026-03-31') == [dict(date='2026-10-26', count=7000, price=90.0, cash=630000.0)]  # the last close on or before that day
    assert d.placed(data, '2026-10-26') == [] and d.placed(dict(announcements=rows), '2026-03-31') == [] and d.placed({}, '2026-03-31') == []
    data['prices']['events'] = [['2026-10-27', 'Split', 2.0]]
    assert d.placed(data, '2026-03-31')[0]['count'] == 14000


def test_an_issue_before_the_share_count_adds_cash_but_no_shares():
    data = dict(announcements=[told('2026-06-01', 'Allotment of Securities', QIP)], prices=dict(days=DAYS, events=[]), filed=dict(annual=dict(annual(), income=table([*INCOME.items(), ('Paid-up equity share capital', 400), ('Face value of equity share capital', 2)], ['2026-03-31', '2025-03-31'])), basis='Consolidated', interim=paid('2026-09-30', 400)))
    v = d.view(data)
    assert v['shares']['count'] == 200 and v['shares']['placed'] == 0 and v['raised'][0]['cash'] == 350000
    data['announcements'] = [told('2026-10-26', 'Allotment of Securities', QIP)]
    assert d.view(data)['shares']['count'] == 7200 and d.enlarge(None, data) is None


def test_the_deal_shown_is_the_completed_one():
    deals = 'Deals and expansion'
    rows = [told('2026-12-20', 'Acquisition', '', deals), told('2026-12-11', 'General Updates', 'Completion of Acquisition of Organon & Co', deals), told('2026-04-27', 'General Updates', 'Definitive Agreement to Acquire Organon', deals)]
    assert d.deal(dict(announcements=rows), '2026-03-31') == dict(date='2026-12-11', text='Completion of Acquisition of Organon & Co')
    assert d.deal(dict(announcements=rows), '2026-12-31') is None and d.deal({}, '2026-03-31') is None
    plain = [told('2026-10-27', 'Acquisition', 'Incorporation of Wholly Owned Subsidiary', deals), told('2026-06-08', 'Amalgamation/Merger', 'Amalgamation/Merger as a part of internal restructuring', deals), told('2026-06-16', 'Disclosure under SEBI Takeover Regulations', 'Substantial Acquisition of Shares')]
    assert d.deal(dict(announcements=plain), '2026-03-31') is None


SHEET = [('Borrowings, non-current', 30), ('Borrowings, current', 10), *BALANCE]


def halfway(rows, end='2026-09-30', year=SHEET, **more):
    return d.view(dict(filed=dict(annual=dict(annual(), balance=table(year, ['2026-03-31', '2025-03-31'])), interim=dict(balance=table(rows, [end])), basis='Consolidated'), **more))


def test_a_newer_balance_sheet_is_used_with_its_own_debt_and_dividends():
    prices = dict(days=[['2026-12-21', 100.0]], events=[['2026-06-01', 'Dividend', 3.0], ['2026-11-01', 'Dividend', 4.0]])
    v = halfway([(k, 70 if k == 'Cash and cash equivalents' else 5 if k == 'Borrowings, current' else x) for k, x in SHEET], prices=prices)
    assert (v['held']['end'], v['held']['cash'], v['held']['loans'], v['held']['lease'], v['held']['equity']) == ('2026-09-30', 72, 35, None, 500) and v['passed'] is None
    assert v['paid'] == 4 and v['base'] == '2026-03-31' and v['years'][0]['bridge']['cash'] == 42  # June's dividend has already left the newer cash


def test_a_balance_sheet_with_a_line_missing_is_passed_over():
    v = halfway([(k, x) for k, x in SHEET if not k.startswith('Borrowings')])
    assert v['held'] is None and v['passed'] == dict(end='2026-09-30', gone=['borrowings'])
    assert halfway([(k, x) for k, x in SHEET if k != 'Total equity'])['passed']['gone'] == ['total equity']
    assert halfway(BALANCE, year=BALANCE)['held']['loans'] == 0  # it had no debt before either
    same = halfway(SHEET, end='2026-03-31')
    assert same['held'] is None and same['passed'] is None and halfway(SHEET, end='2027-03-31')['held'] is None


def test_a_deal_already_in_the_newer_balance_sheet_is_not_reported():
    x = lambda day, text: told(day, 'General Updates', text, 'Deals and expansion')
    closed, signed = x('2026-05-05', 'Completes acquisition of A'), x('2026-04-10', 'Agreement to acquire A')
    ask = lambda *rows: d.deal(dict(announcements=list(rows)), '2026-03-31', '2026-09-30')
    assert ask(closed, signed) is None and ask(signed)['date'] == '2026-04-10'  # signed and not completed, so its cost is still to come
    assert ask(closed, signed, x('2026-12-11', 'Completion of acquisition of B'))['date'] == '2026-12-11' and ask(closed, x('2026-08-31', 'Agreement to acquire C'))['date'] == '2026-08-31'
