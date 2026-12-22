import pytest
from artha import parts as p

ENDS = ['2026-09-30', '2026-06-30', '2026-03-31', '2025-12-31', '2025-09-30', '2025-06-30']
CR = 10**7


def segments(rows, ends=ENDS, **more):
    """rows: {name: (revenue, result, assets, liabilities)}, each a number or one number a quarter."""
    n, line = len(ends), lambda label, values, role='line': dict(label=label, role=role, level=1, values=values)
    spread = lambda v: [None if x is None else x*CR for x in (v if isinstance(v, list) else [v]*n)]
    out, head = [], lambda t: out.append(line(t, [None]*n, 'heading'))
    for i, (title, total) in enumerate([('Segment Revenue (Income)', 'Total Segment Revenue'), ('Segment Result', 'Total Profit before tax'), ('Segment Asset', 'Total Segment Asset'), ('Segment Liabilities', 'Total Segment Liabilities')]):
        head(title)
        parts = {k: spread(v[i]) for k, v in rows.items()}
        for k, v in parts.items(): out.append(line(k, v))
        out.append(line(total, [sum(v[q] or 0 for v in parts.values()) for q in range(n)], 'total'))
        out += {0: [line('Less: Inter segment revenue', [0]*n), line('Revenue from operations', [sum(v[q] or 0 for v in parts.values()) for q in range(n)])], 1: [line('i. Finance cost', [3*CR]*n), line('Profit before tax', [0]*n)],
            2: [line('Un-allocable Assets', [more.get('free', 50)*CR]*n)], 3: [line('Un-allocable Liabilities', [20*CR]*n)]}[i]
    return dict(cols=[dict(end=e) for e in ends], rows=out)


def filed(table, before=100, ends=ENDS):
    line = lambda label, v: dict(label=label, role='line', level=0, values=[v]*len(ends))
    income = dict(cols=[dict(end=e) for e in ends], rows=[line('Revenue from operations', 1000*CR), line('Other income', 10*CR), line('Finance costs', 5*CR), line('Total profit before exceptional items and tax', before*CR), line('Total profit before tax', before*CR), line('Paid-up equity share capital', 10*CR), line('Face value of equity share capital', 1)])
    return dict(filed=dict(basis='Consolidated', annual={}, interim=dict(income=income, segments=table)))


TWO = {'a) Soap': (600, 80, 300, 100), '(b) Cigarettes': (400, 40, 90, 50)}


def test_four_quarters_are_added_and_shared_costs_found():
    v = p.view(filed(segments(TWO)), 'Household Products')
    a, b = v['rows']
    assert [(r['name'], r['result'], r['revenue'], r['capital'], r['half'], r['industry']) for r in v['rows']] == [('Soap', 320*CR, 2400*CR, 200*CR, 160*CR, 'Household Products'), ('Cigarettes', 160*CR, 1600*CR, 40*CR, 80*CR, 'Tobacco')]
    assert v['shared'] == 4*(120-(100+5-10))*CR and v['shared_half'] == 50*CR and v['apart'] == 0 and a['before'] == a['half'] and not v['lending']


def test_a_name_that_changes_between_quarters_is_one_business():
    turn = lambda v, *on: [v if i in on else None for i in range(6)]
    row = lambda *on: tuple(turn(v, *on) for v in (10, 5, 9, 1))
    v = p.view(filed(segments({'Fiancial Products': row(1), 'Financial Products': row(0, 2, 3, 4, 5), '- Soap': row(0, 2, 4), 'Soap': row(1, 3, 5)})))
    assert sorted((r['name'], r['quarters'], r['result']) for r in v['rows']) == [('Financial Products', 4, 20*CR), ('Soap', 4, 20*CR)]
    both = p.view(filed(segments({'Segment A': (1, 5, 9, 1), 'Segment B': (1, 6, 9, 1)})))
    assert len(both['rows']) == 2  # alike, but filed side by side


@pytest.mark.parametrize('label, name', [('a ) Segment - A ( Unitary Cooling Products )', 'Unitary Cooling Products'), ('(b) Passenger Vehicle', 'Passenger Vehicle'), ('- BFSI', 'BFSI'), ('Building Material $', 'Building Material'), ('Others *', 'Others'), ('FMCG - Others', 'FMCG - Others'), ('A. Consumer care business', 'Consumer care business'), ('Agri Business', 'Agri Business'), ('IT & Technology Services', 'IT & Technology Services')])
def test_names_lose_their_numbering(label, name): assert p.tidy(label) == name


@pytest.mark.parametrize('name, industry', [('FMCG - Cigarettes', 'Tobacco'), ('Paperboards, Paper & Packaging', 'Paper/Forest Products'), ('Oil to Chemicals (O2C)', 'Oil/Gas (Integrated)'), ('Oil and Gas', 'Oil/Gas (Production and Exploration)'), ('Building Material', 'Construction Supplies'), ('Farm Equipment', 'Machinery'), ('Agri Business', 'Farming/Agriculture'), ('Automotive', 'Auto & Truck'), ('Auto Components', 'Auto Parts'), ('Others', p.MIXED), ('Jaguar and Land Rover', 'Own'), ('Switchgears', 'Electrical Equipment')])
def test_a_name_finds_its_industry(name, industry): assert p.match(name, 'Own')[0] == industry


def test_every_rule_names_an_industry_damodaran_has():
    from artha import industry
    his = industry.load()
    if not his: pytest.skip('Damodaran’s tables are not downloaded')
    assert {n for _, n in p.RULES}|{p.MIXED} <= set(his['tables'])


def test_segments_that_are_not_businesses_are_refused():
    v = lambda names, own=None: p.view(filed(segments({n: (10, 5, 9, 1) for n in names})), own).get('why') or ''
    assert 'regions' in v(['Americas', 'UK & Europe', 'Rest of the World'])
    assert 'customers' in v(['Financial Services', 'Retail', 'Manufacturing'], 'Computer Services')
    assert not v(['Financial Services', 'Retail', 'Manufacturing'], 'Diversified') and not v(['Fractal.ai', 'Fractal Alpha'], 'Computer Services')
    assert 'one business' in v(['Paints'])


def test_old_missing_or_wrong_figures_are_refused():
    assert 'no segment' in p.view(filed(None))['why'] and 'Banks' in p.view(filed(segments(TWO)), lender=True)['why']
    d = filed(segments(TWO)); d['filed']['interim']['segments'] = segments(TWO, ['2022-03-31', '2021-12-31', '2021-09-30', '2021-06-30'])
    assert 'too old' in p.view(d)['why'] and 'March 2022' in p.view(d)['why']
    gap = [ENDS[0], ENDS[1], *ENDS[3:]]
    assert 'missing' in p.view(filed(segments(TWO, gap), ends=gap))['why']
    t = segments(TWO); next(r for r in t['rows'] if r['label'] == 'Total Profit before tax')['values'][1] = 500*CR
    assert 'add up' in p.view(filed(t))['why']


def test_eliminations_and_head_office_are_not_businesses():
    v = p.view(filed(segments({**TWO, 'Less: Intra segment eliminations': (-20, -1, 0, 0), 'Corporate/Unallocable': (5, -9, 4, 1)})))
    assert [r['name'] for r in v['rows']] == ['Soap', 'Cigarettes'] and v['result'] == 4*110*CR


def test_a_lender_is_told_from_a_business_that_only_has_finance_in_its_name():
    v = p.view(filed(segments({'Automotive': (900, 90, 300, 200), 'Financial Services': (100, 30, 1000, 850)})))
    lend = next(r for r in v['rows'] if r['lends'])
    assert lend['name'] == 'Financial Services' and lend['capital'] == 150*CR and v['lending'] and v['free'] == dict(assets=50*CR, liabilities=20*CR)
    assert v['shared'] == 4*(120-(100+3-10))*CR  # only the interest outside the lender is added back
    assert not p.view(filed(segments({'Automotive': (900, 90, 300, 200), 'Vehicle financing': (100, 30, 1000, 20)})))['lending']


def test_missing_is_not_zero_and_a_one_off_quarter_is_marked():
    d = filed(segments({'Soap': (10, 50, None, None), 'Paint': (10, [5, 5, -40, 5, 5, 5], 9, 1), 'Solar': (5, [4, 4, None, None, None, None], 9, 1)}))
    soap, solar, paint = (next(r for r in p.view(d)['rows'] if r['name'] == n) for n in ('Soap', 'Solar', 'Paint'))
    assert soap['capital'] is None and solar['quarters'] == 2 and solar['before'] is None and not solar['gone'] and paint['odd'] == dict(end='2026-03-31', value=-40*CR) and soap['odd'] is None
    next(r for r in d['filed']['interim']['income']['rows'] if r['label'] == 'Finance costs')['values'][2] = None
    v = p.view(d)
    assert v['shared'] is None and v['shared_half'] is not None and v['money'] is None


def test_a_discontinued_business_is_left_out_of_profit_and_costs():
    plain, more = p.view(filed(segments(TWO))), p.view(filed(segments({**TWO, 'Discontinued operations': ([None, 90, 90, None, None, None], [None, -30, -43, None, None, None], None, None)})))
    assert [r['name'] for r in more['rows']] == ['Soap', 'Cigarettes'] and more['ended'] == ['Discontinued operations'] and plain['ended'] == []
    assert more['shared'] == plain['shared'] and more['shared_half'] == plain['shared_half'] and more['result'] == plain['result'] and more['apart'] == plain['apart']
