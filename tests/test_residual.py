import pytest
from artha import residual as r

ENDS = ['2026-03-31', '2025-03-31', '2024-03-31']
INCOME = {'Total profit (loss) for period': 110, 'Profit or loss, attributable to owners of parent': 100, 'Total profit or loss, attributable to non-controlling interests': 10, 'Basic earnings (loss) per share from continuing operations': 10,
          'Basic earnings (loss) per share from discontinued operations': 0, 'Paid-up equity share capital': 20, 'Face value of equity share capital': 2}
BALANCE = {'Total equity attributable to owners of parent': [580, 520, 460], 'Non controlling interest': 40, 'Total equity': [620, 560, 500], 'Goodwill': 5}
CASH = {'Dividends paid': 40}


def table(rows, ends=ENDS): return dict(cols=[dict(end=e) for e in ends], rows=[dict(label=k, role='line', values=v if isinstance(v, list) else [v]*len(ends)) for k, v in rows.items()])


def company(income={}, balance={}, **more):
    annual = dict(income=table({**INCOME, **income}), balance=table({**BALANCE, **balance}), cash=table(CASH))
    return dict(dict(profile=dict(financialCurrency='INR'), filed=dict(basis='Consolidated', annual=annual, interim={}), prices=dict(days=[['2026-12-22', 200, 200, 1]], events=[['2026-06-20', 'Dividend', 3], ['2026-03-01', 'Dividend', 9]]),
        estimates=dict(eps=[dict(end='2027-03-31', average=12, before=10, analysts=4), dict(end='2028-03-31', average=14, before=12, analysts=3)])), **more)


def yahoo(equity=(580, 520), **more):
    ends = ENDS[:2]
    rows = lambda **k: dict(annual=dict(cols=ends, rows=[[0, n.replace('_', ' '), *v] for n, v in k.items()]))
    return dict(income=rows(Net_Income_Common_Stockholders=[100, 90]), balance=rows(Common_Stock_Equity=list(equity), Ordinary_Shares_Number=[10, 10]), cash=rows(Cash_Dividends_Paid=[-40, -30]))


def test_profit_and_book_value_are_the_owners_alone():
    v = r.view(company())
    a = v['years'][0]
    assert (a['equity'], a['profit'], a['dividends'], a['roe'], a['other']) == (580, 100, 40, 100/520, 0) and v['years'][-1]['roe'] is None
    assert v['book'] == 58 and v['count'] == 10 and v['paid'] == 3 and v['recent'] == 12 and [t['average'] for t in v['told']] == [12, 14] and v['alone'] is None  # only the dividend after the balance sheet


def test_an_owners_line_left_at_zero_is_not_a_profit_of_zero():
    assert r.view(company({'Profit or loss, attributable to owners of parent': 0}))['years'][0]['profit'] == 100
    assert r.view(company({'Total profit (loss) for period': None, 'Profit or loss, attributable to owners of parent': None}))['years'][0]['profit'] is None


def test_the_gain_from_splitting_off_a_business_is_left_out():
    y = r.view(company({'Profit or loss, attributable to owners of parent': [900, 100, 100], 'Basic earnings (loss) per share from discontinued operations': [80, 0, 0]}))['years']
    assert y[0]['profit'] == 100 and y[0]['sold'] and not y[1]['sold']


def test_forecasts_for_the_parent_alone_lend_only_their_growth():
    alone = lambda each: dict(annual=dict(income=table({'Basic earnings (loss) per share from continuing operations': each})))
    data = company(standalone=alone(7.1)); data['estimates']['eps'][0]['before'] = 7
    v = r.view(data)
    assert v['alone'] == 7.1 and v['told'][0]['average'] == pytest.approx(10*12/7)
    data['standalone'] = alone(9)  # matches neither, so the forecasts stay as they are
    assert r.view(data)['alone'] is None and r.view(data)['told'][0]['average'] == 12


def test_forecasts_must_follow_the_balance_sheet():
    data = company()
    assert r.ahead(data['estimates']['eps'], '2025-03-31') == []  # the first forecast is two years on
    assert len(r.ahead(data['estimates']['eps'][:1], '2026-03-31')) == 1 and r.ahead(None, '2026-03-31') == []


@pytest.mark.parametrize('before, count', [(10, 10), (5, 20)])  # already restated for the split, and not yet
def test_a_lender_uses_yahoo_and_a_later_split(before, count):
    data = company(vendor=yahoo()); data['prices']['events'].append(['2026-08-01', 'Split', 2]); data['estimates']['eps'][0]['before'] = before
    v = r.view(data, lender=True)
    assert v['source'].startswith('Yahoo') and v['count'] == count and v['book'] == 580/count and v['years'][0]['dividends'] == 40 and v['moved'] is None
    data['profile']['financialCurrency'] = 'USD'
    assert 'why' in r.view(data, lender=True)  # never dollars beside rupees


def test_statements_on_other_accounting_rules_give_way_to_the_latest_book_value():
    data = company(vendor=yahoo((900, 850)), profile=dict(financialCurrency='INR', bookValue=64, mostRecentQuarter=1790726400))
    v = r.view(data, lender=True)
    assert v['moved']['statement'] == 90 and v['moved']['quarter'] == '2026-09-30' and v['book'] == pytest.approx(64-12*183/365+3)
    data['profile']['bookValue'] = 95
    assert r.view(data, lender=True)['moved'] is None


def test_a_stretched_year_and_missing_accounts():
    v = r.view(company(dcf=dict(stretched=True)))
    assert v['years'][0]['profit'] is None and v['years'][0]['roe'] is None and v['years'][1]['roe'] and v['book'] == 58
    assert 'why' in r.view(dict(filed={})) and 'shares' in r.view(company({'Face value of equity share capital': None}))['why']


def test_the_industry_return_needs_enough_companies():
    his = dict(tables=dict(Soap=dict(India=dict(firms=4, values={'Return on equity': .5}), Emerging=dict(firms=40, values={'Return on equity': .2}))))
    assert r.view(company(), 'Soap', averages=his)['industry'] == dict(name='Soap', region='Emerging', roe=.2) and r.view(company(), 'Other', averages=his)['industry'] is None


def test_new_shares_sold_since_the_accounts_raise_book_value():
    data = company(); before = r.view(data)
    data['prices']['days'] = [['2026-10-26', 100.0], *data['prices']['days']]
    data['announcements'] = [dict(time='2026-10-26T10:00:00', subject='Allotment of Securities', text='Allotment of 10 securities pursuant to Qualified Institution Placement', kind='Routine')]
    after = r.view(data)
    assert after['book'] == pytest.approx((before['book']*before['count']+1000)/(before['count']+10)) and after['count'] == before['count'] and after['each'] == before['each'] and before['raised'] == []
