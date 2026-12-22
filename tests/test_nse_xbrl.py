"""Synthetic XBRL filings only. No NSE data is stored in the repository."""
import pytest
from artha import nse as n
from artha import nse_xbrl as x
from test_nse import filing, store  # noqa: F401  (store is the temporary, offline database fixture)

XURL = 'https://nsearchives.nseindia.com/corporate/xbrl/TEST_1_WEB.xml'
Q, Y = ('2026-01-01', '2026-03-31'), ('2025-04-01', '2026-03-31')
INCOME = dict(RevenueFromOperations=(100, 1400), OtherIncome=(10, 40), Income=(110, 1440), CostOfMaterialsConsumed=(0, 0),
    EmployeeBenefitExpense=(50, 700), FinanceCosts=(5, 20), DepreciationDepletionAndAmortisationExpense=(5, 20), OtherExpenses=(10, 100),
    Expenses=(70, 840), ProfitBeforeExceptionalItemsAndTax=(40, 600), ExceptionalItemsBeforeTax=(0, -100), ProfitBeforeTax=(40, 500),
    CurrentTax=(12, 130), DeferredTax=(-2, -5), TaxExpense=(10, 125), ProfitLossForPeriodFromContinuingOperations=(30, 375),
    ProfitLossForPeriod=(30, 375))
CASH = dict(AdjustmentsForFinanceCosts=20, AdjustmentsForReconcileProfitLoss=20, CashFlowsFromUsedInOperations=520,
    IncomeTaxesPaidRefundClassifiedAsOperatingActivities=220, CashFlowsFromUsedInOperatingActivities=300,
    PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities=80, CashFlowsFromUsedInInvestingActivities=-80,
    PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities=5, DividendsPaidClassifiedAsFinancingActivities=15,
    CashFlowsFromUsedInFinancingActivities=-20, IncreaseDecreaseInCashAndCashEquivalentsBeforeEffectOfExchangeRateChanges=200,
    EffectOfExchangeRateChangesOnCashAndCashEquivalents=-1, IncreaseDecreaseInCashAndCashEquivalents=199)
BALANCE = dict(PropertyPlantAndEquipment=300, NoncurrentAssets=300, CashAndCashEquivalents=250, CurrentFinancialAssets=250, OtherCurrentAssets=50,
    CurrentAssets=300, Assets=600, EquityShareCapital=100, OtherEquity=400, Equity=500, OtherNoncurrentLiabilities=0, NoncurrentLiabilities=0,
    OtherCurrentLiabilities=100, CurrentLiabilities=100, Liabilities=100, EquityAndLiabilities=600)


def xbrl(income=INCOME, cash=CASH, balance=None, old=False, cash_column='FourD', isin=n.ISIN, symbol='PERSISTENT', extra='', contexts=None,
         face=('5', '5'), year=2026, currency='iso4217:INR'):
    """old=True copies the files from before 2025: no ISIN, name or approval date, and no usable context dates."""
    out = []
    context = lambda i, a, b, m='': out.append(f'<xbrli:context id="{i}"><xbrli:period>' + (f'<xbrli:startDate>{a}</xbrli:startDate><xbrli:endDate>{b}</xbrli:endDate>'
        if a else f'<xbrli:instant>{b}</xbrli:instant>') + f'</xbrli:period>{m}</xbrli:context>')
    if not old:
        for c in contexts or [('OneD', *Q), ('FourD', *Y), ('OneI', None, Y[1]), ('PY_I', None, '2025-03-31')]: context(*c)
    out += [f'<xbrli:unit id="INR"><xbrli:measure>{currency}</xbrli:measure></xbrli:unit>',
            '<xbrli:unit id="INRPerShare"><xbrli:divide><xbrli:measure>iso4217:INR</xbrli:measure></xbrli:divide></xbrli:unit>']
    word = lambda t, v, c='OneD': out.append(f'<f:{t} contextRef="{c}">{v}</f:{t}>')
    cash_ = lambda t, v, c, u='INR': out.append(f'<f:{t} contextRef="{c}" unitRef="{u}">{v}</f:{t}>')
    million = lambda v: f'{v*10**6}.00'
    for t, v in dict(Symbol=symbol, DescriptionOfPresentationCurrency='INR', DateOfStartOfFinancialYear=Y[0], ReportingQuarter='Yearly',
                     NatureOfReportStandaloneConsolidated='Consolidated').items(): word(t, v)
    if not old: [word(t, v) for t, v in dict(ISIN=isin, NameOfTheCompany='Synthetic Ltd', DateOfBoardMeetingWhenFinancialResultsWereApproved='2026-04-21').items()]
    for c, (a, b) in dict(OneD=Q, FourD=Y).items():
        word('DateOfStartOfReportingPeriod', a, c), word('DateOfEndOfReportingPeriod', b, c), word('WhetherResultsAreAuditedOrUnaudited', 'Audited', c)
    for t, (a, b) in income.items(): cash_(t, million(a), 'OneD'), cash_(t, million(b), 'FourD')
    for c, v in zip(('OneD', 'FourD'), face): cash_('FaceValueOfEquityShareCapital', v, c, 'INRPerShare')
    for t, v in cash.items(): cash_(t, million(v), cash_column)
    if cash: [cash_('CashAndCashEquivalentsCashFlowStatement', million(v), cash_column if old else c) for v, c in ((51, 'PY_I'), (250, 'OneI'))]
    for t, v in (balance or {}).items(): cash_(t, million(v), 'OneI')
    page = ''.join(out)+extra
    if year != 2026: page = page.replace('2026', '#').replace('2025', str(year-1)).replace('#', str(year))
    return ('<?xml version="1.0"?><xbrli:xbrl xmlns:xbrli="http://www.xbrl.org/2003/instance" xmlns:xbrldi="http://xbrl.org/2006/xbrldi" '
            'xmlns:f="http://example.test/form">' + page + '</xbrli:xbrl>').encode()


def own(tag, label, amount, ident, describe, period=(None, Y[1])):
    a, b = period
    when = f'<xbrli:instant>{b}</xbrli:instant>' if a is None else f'<xbrli:startDate>{a}</xbrli:startDate><xbrli:endDate>{b}</xbrli:endDate>'
    return (f'<xbrli:context id="{ident}"><xbrli:period>{when}</xbrli:period><xbrli:scenario><xbrldi:explicitMember dimension="f:Axis">f:M</xbrldi:explicitMember>'
            f'</xbrli:scenario></xbrli:context><f:{describe} contextRef="{ident}">{label}</f:{describe}><f:{tag} contextRef="{ident}" unitRef="INR">{amount*10**6}</f:{tag}>')


def row(p, statement, label): return next(r for r in p['statements'][statement]['rows'] if r['label'] == label)


def test_values_periods_and_names():
    assert n.store(xbrl(balance=BALANCE), XURL, 'download') == dict(id=1, status='validated', new=True)
    p = n.payload()
    assert p['current']['format'] == 'XBRL' and p['current']['rounding'] == 'actuals'
    assert [c['type'] for c in p['statements']['income']['cols']] == ['quarter', 'year']
    assert row(p, 'income', 'Revenue from operations')['values'] == [100e6, 1400e6]
    assert row(p, 'income', 'Revenue from operations')['concept'] == 'revenue'
    assert row(p, 'cash', 'Cash and cash equivalents cash flow statement at beginning of period')['values'] == [51e6]
    assert row(p, 'balance', 'Total assets')['values'] == [600e6]
    assert n.store(xbrl(balance=BALANCE))['new'] is False


def test_every_form_tag_is_used_once_per_statement():
    assert len(x.FORM) > 230 and not [r for r in x.FORM if r[3] and any(' ' in t for t in r[3])]
    tags = [(r[0], t) for r in x.FORM for t in r[3] or [] if t != x.CASH_BALANCE]
    assert len(tags) == len(set(tags))


def test_absent_tag_stays_missing_not_zero():
    n.store(xbrl())
    assert row(n.payload(), 'income', 'Purchases of stock-in-trade')['values'] == [None, None]
    assert row(n.payload(), 'income', 'Cost of materials consumed')['values'] == [0, 0]
    assert 'balance' not in n.payload()['statements']


def test_wrong_total_fails():
    assert n.store(xbrl({**INCOME, 'Income': (110, 1999)}))['status'] == 'failed'
    assert n.payload()['current'] is None


def test_wrong_context_dates_are_replaced_by_the_stated_period():
    contexts = [('OneD', *Q), ('FourD', *Q), ('OneI', None, Y[1]), ('PY_I', None, '2025-03-31')]
    doc = n.parse_xbrl(xbrl(contexts=contexts))
    assert [n.kind(*p) for p in doc['tables']['income']['periods']] == ['quarter', 'year']
    assert 'missing or wrong' in doc['issues'][0]
    assert n.parse_xbrl(xbrl())['issues'] == []


def test_old_file_needs_a_known_company_and_keeps_blank_fields():
    with pytest.raises(n.FilingError, match='states no ISIN'): n.store(xbrl(old=True, year=2021))
    n.store(xbrl())
    assert n.store(xbrl(old=True, year=2021))['status'] == 'validated'
    c = n.payload(2)['current']
    assert (c['isin'], c['company'], c['approved'], c['period_end']) == (n.ISIN, 'Synthetic Ltd', None, '2021-03-31')
    assert any('matched to Synthetic Ltd' in i for i in c['issues'])


def test_renamed_symbol_joins_the_same_company():
    n.store(xbrl(symbol='COFORGE', isin='INE591G01025'))
    n.store(xbrl(symbol='NIITTECH', old=True, year=2020))
    assert [y['end'] for y in n.payload(1)['history']['years']] == ['2020-03-31', '2026-03-31']


def test_history_joins_years_across_a_new_isin():
    n.store(xbrl(symbol='COFORGE', isin='INE591G01025', face=('2', '2')))
    n.store(xbrl(symbol='COFORGE', isin='INE591G01017', year=2025, face=('10', '10')))
    h = n.payload(1)['history']
    assert [y['end'] for y in h['years']] == ['2025-03-31', '2026-03-31'] and h['face_value_changed']
    assert h['years'][1]['values']['revenue'] == 1400e6 and 'total_assets' not in h['years'][1]['values']


def test_quarter_tagged_cash_flow_is_moved_only_when_it_ties_to_the_year():
    doc = n.parse_xbrl(xbrl(old=True, cash_column='OneD'))
    assert n.kind(*doc['tables']['cash']['periods'][0]) == 'year' and any('stored as year to date' in i for i in doc['issues'])
    doc = n.parse_xbrl(xbrl(old=True, cash_column='OneD', cash={**CASH, 'CashFlowsFromUsedInOperations': 60}))
    assert 'cash' not in doc['tables'] and any('left out' in i for i in doc['issues'])


def test_company_lines_keep_their_description_and_column():
    extra = (own('OtherCurrentLiabilities', 'Trade payables', 100, 'I_OtherCurrentLiabilities1', 'DescriptionOfOtherCurrentLiabilities') +
             own('OtherExpenses', 'Travel', 10, 'OneExpenses1D', 'DescriptionOfOtherExpenses', Q) +
             own('OtherExpenses', 'Travel', 100, 'FourOperatingExpenses01D', 'DescriptionOfOtherExpenses', Q))  # old ids carry quarter dates
    n.store(xbrl(balance={**BALANCE, 'TradePayablesCurrent': 0}, extra=extra))
    p = n.payload()
    assert row(p, 'income', 'Travel')['values'] == [10e6, 100e6]
    assert row(p, 'balance', 'Trade payables')['concept'] == 'payables_current'


def test_conflicting_face_value_is_left_blank_and_reported():
    n.store(xbrl(face=('10', '20')))
    p = n.payload()
    assert row(p, 'income', 'Face value of equity share capital')['values'] == [None, None]
    assert any('₹10 and ₹20' in i for i in p['current']['issues']) and 'face_value' in p['history']['years'][0]['caution']


def test_older_finance_lease_line_and_leased_asset_warning():
    cash = {**CASH, 'PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities': 0, 'PaymentsOfFinanceLeaseLiabilitiesClassifiedAsFinancingActivities': 5}
    n.store(xbrl(cash=cash, balance=BALANCE))
    y = n.payload()['history']['years'][0]
    assert y['values']['lease_payments'] == 5e6 and 'ppe' in y['caution']


def test_swapped_capex_stays_blank_but_shows_the_signed_figure():
    cash = {**CASH, 'PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities': -10,
            'ProceedsFromSalesOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities': -90}
    n.store(xbrl(cash=cash))
    h = n.payload()['history']
    note = next(x for x in h['notes'] if x['field'] == 'Capex outflow')
    assert 'capex_ppe' not in h['years'][0]['values'] and note['nse'] is None and note['pdf'] > 0


def test_repeated_related_party_amounts_do_not_reject_the_statements():
    rows = ''.join(f'<f:AmountOfRelatedPartyTransaction contextRef="FourD" unitRef="INR">{v}</f:AmountOfRelatedPartyTransaction>' for v in (5, 6))
    assert n.store(xbrl(extra=rows))['status'] == 'validated'


def test_unknown_amount_is_reported():
    doc = n.parse_xbrl(xbrl(extra='<f:SomethingNew contextRef="OneD" unitRef="INR">7</f:SomethingNew>'))
    assert any('SomethingNew' in i for i in doc['issues'])


def test_xbrl_is_preferred_and_compared_with_the_page():
    n.store(filing(unit='Millions', **{'Name of company': 'Synthetic Ltd'}))
    n.store(xbrl({**INCOME, 'OtherIncome': (10, 41), 'Income': (110, 1441), 'Expenses': (70, 841), 'EmployeeBenefitExpense': (50, 701)}))
    p = n.payload()
    assert p['current']['format'] == 'XBRL' and p['twin']['format'] == 'page' and p['history']['years'][0]['format'] == 'XBRL'
    other = next(d for d in p['twin']['differ'] if d['label'] == 'Other income')
    assert (other['here'], other['there'], other['period_type']) == ([41e6], [40e6], 'year')


def test_reparse_reads_xml_originals(monkeypatch):
    n.store(xbrl(), XURL, 'download')
    monkeypatch.setattr(n, 'XBRL_PARSER', 'xbrl-next')
    n.reparse()
    assert [d['id'] for d in n.payload()['documents']] == [2] and n.payload()['current']['source'] == XURL


@pytest.mark.parametrize('content,message', [
    (xbrl(currency='iso4217:USD'), 'Unsupported unit'),
    (xbrl().replace(b'100000000.00', b'1e8'), 'Unreadable amount'),
    (xbrl()[:-20], 'Not a readable'),
    (xbrl().replace(b'<xbrli:xbrl', b'<!DOCTYPE a [<!ENTITY e SYSTEM "file:///c:/windows/win.ini">]><xbrli:xbrl', 1), 'DOCTYPE'),
    (xbrl().replace(b'RevenueFromOperations', b'InterestEarned'), 'Not an Ind AS'),
    (xbrl().replace(b'contextRef="FourD">2025-04-01', b'contextRef="FourD">2025-07-01'), 'fiscal year'),
    (xbrl(extra='<f:ProfitBeforeTax contextRef="FourD" unitRef="INR">1</f:ProfitBeforeTax>'), 'two values'),
])
def test_unreadable_files_are_rejected(content, message):
    with pytest.raises(n.FilingError, match=message): n.store(content)
    assert n.payload()['documents'] == []


def test_links():
    for good in (XURL, XURL.replace('.com', '.in')): assert n.URL.fullmatch(good)
    for bad in (XURL+'?a=1', XURL.replace('nseindia', 'nseindia.evil'), XURL.replace('https', 'http'), XURL.replace('/xbrl/', '/xbrl/../')): assert not n.URL.fullmatch(bad)


# ---- Quarterly series ----
def part(ends, first, second=None, **kw):
    """A filing for FY2026 ending on `ends`, with a quarter column and, after the first quarter, a year-to-date column."""
    start = {'06-30': '04-01', '09-30': '07-01', '12-31': '10-01', '03-31': '01-01'}
    year = 2026 if ends == '03-31' else 2025
    income = {t: (a*first//100, b*(second or first)//100) for t, (a, b) in dict(
        RevenueFromOperations=(100, 100), OtherIncome=(0, 0), Income=(100, 100), EmployeeBenefitExpense=(60, 60), Expenses=(60, 60),
        OtherExpenses=(0, 0), ProfitBeforeExceptionalItemsAndTax=(40, 40), ExceptionalItemsBeforeTax=(0, 0), ProfitBeforeTax=(40, 40), CurrentTax=(10, 10),
        DeferredTax=(0, 0), TaxExpense=(10, 10), ProfitLossForPeriodFromContinuingOperations=(30, 30), ProfitLossForPeriod=(30, 30)).items()}
    content = xbrl(income, kw.pop('cash', {}), **kw).decode()
    content = content.replace('2026-01-01', f'{year}-{start[ends]}').replace('2026-03-31', f'{year}-{ends}').replace('2026-04-21', f'{year}-{ends}')
    return content.encode()


def flows(op, invest): return {**{t: 0 for t in CASH}, 'AdjustmentsForFinanceCosts': 0, 'CashFlowsFromUsedInOperatingActivities': op,
    'CashFlowsFromUsedInOperations': op, 'CashFlowsFromUsedInInvestingActivities': -invest, 'PurchaseOfPropertyPlantAndEquipmentClassifiedAsInvestingActivities': invest,
    'IncreaseDecreaseInCashAndCashEquivalentsBeforeEffectOfExchangeRateChanges': 199, 'CashFlowsFromUsedInFinancingActivities': 199-op+invest,
    'IncreaseDecreaseInCashAndCashEquivalents': 199}


def test_quarters_and_half_year_cash_flow():
    n.store(part('09-30', 200, 300, cash=flows(120, 30)))
    n.store(part('12-31', 400, 700))
    n.store(part('03-31', 500, 1200, cash=flows(400, 90)))
    q = n.payload()['quarterly']
    assert [(x['fy'], x['q'], x['values']['revenue'], x['calculated']) for x in q['quarters']] == [
        (2026, 1, 100e6, True), (2026, 2, 200e6, False), (2026, 3, 400e6, False), (2026, 4, 500e6, False)]
    assert 'eps_basic' not in q['quarters'][0]['values'] and q['gaps'] == []
    first, second = q['halves']
    assert (first['values']['cash_from_operations'], first['calculated']) == (120e6, [])
    assert (second['values']['cash_from_operations'], second['values']['capex_ppe']) == (280e6, 60e6)
    assert 'cash_from_operations' in second['calculated']


def test_missing_quarters_are_not_filled_across_filings():
    n.store(part('12-31', 400, 700))
    n.store(part('03-31', 500, 1200, cash=flows(400, 90)))
    q = n.payload()['quarterly']
    assert [x['q'] for x in q['quarters']] == [3, 4] and q['halves'] == []


def test_restated_year_is_reported_not_forced_to_add_up():
    for ends, a, b in (('06-30', 100, None), ('09-30', 200, 300), ('12-31', 400, 700), ('03-31', 500, 1300)): n.store(part(ends, a, b))
    gap = next(g for g in n.payload()['quarterly']['gaps'] if g['concept'] == 'revenue')
    assert (gap['fy'], gap['quarters'], gap['year']) == (2026, 1200e6, 1300e6)


@pytest.mark.parametrize('year_total,shown', [(1200, [3, 4]), (1300, [3])])
def test_last_quarter_dated_as_six_months_needs_proof(year_total, shown):
    n.store(part('12-31', 400, 700))
    n.store(part('03-31', 500, year_total).replace(b'contextRef="OneD">2026-01-01', b'contextRef="OneD">2025-10-01'))
    q = n.payload()['quarterly']['quarters']
    assert [x['q'] for x in q] == shown and (len(q) == 1 or 'October to March' in q[1]['note'])


@pytest.mark.parametrize('order', [(0, 1), (1, 0)])
def test_revised_filing_replaces_the_earlier_one_in_any_order(order):
    link = 'https://nsearchives.nseindia.com/corporate/xbrl/INTEGRATED_FILING_INDAS_%s_WEB.xml'
    files = [(part('09-30', 200, 300), link % '1_23102026093306'), (part('09-30', 210, 310), link % '2_03112026040619')]
    for i in order: n.store(*files[i])
    p = n.payload()
    assert row(p, 'income', 'Revenue from operations')['values'][0] == 210e6 and p['quarterly']['quarters'][-1]['values']['revenue'] == 210e6
    assert [bool(d['replaced_by']) for d in p['documents']] == [False, True]


def test_isin_decides_when_the_symbol_is_wrong():
    n.store(xbrl())
    n.store(part('12-31', 400, 700, symbol='NUCLEUS'))
    p = n.payload(2)
    assert p['current']['symbol'] == 'PERSISTENT' and any('NUCLEUS' in i for i in p['current']['issues'])
    assert len(p['quarterly']['quarters']) == 2


def test_incomplete_expense_breakdown_is_kept_with_a_note():
    extra = own('OtherExpenses', 'Travel', 7, 'OneExpenses1D', 'DescriptionOfOtherExpenses', Q)+own('OtherExpenses', 'Travel', 90, 'FourExpenses1D', 'DescriptionOfOtherExpenses', Y)
    assert n.store(xbrl(extra=extra))['status'] == 'validated'
    assert any('itemised other expenses add up to ₹9.00 crore, not the stated total of ₹10.00 crore' in i for i in n.payload()['current']['issues'])


def test_misplaced_current_assets_leave_receivables_and_cash_blank():
    n.store(xbrl(balance={**BALANCE, 'TradeReceivablesCurrent': 20, 'CashAndCashEquivalents': 90, 'BankBalanceOtherThanCashAndCashEquivalents': 250,
                          'CurrentFinancialAssets': 360, 'CurrentAssets': 410, 'Assets': 710, 'OtherEquity': 510, 'Equity': 610, 'EquityAndLiabilities': 710}))
    p = n.payload()
    year = p['history']['years'][0]
    assert row(p, 'balance', 'Cash and cash equivalents')['values'] == [90e6] and row(p, 'balance', 'Trade receivables, current')['values'] == [20e6]
    assert not {'cash', 'receivables_current'} & {k for k, v in year['values'].items() if v is not None}
    assert {'cash', 'receivables_current'} <= set(year['caution']) and any(i.startswith(n.MISPLACED) for i in p['current']['issues'])


SIGNED = 'period_end,months,revenue,other_income,cash,ppe,capex_ppe,dividends_paid,notes,pages,source\n'


@pytest.fixture
def signed_file(tmp_path, monkeypatch):
    def write(*lines):
        (tmp_path/'signed.csv').write_text(SIGNED+'\n'.join(lines)+'\n', encoding='utf-8')
        monkeypatch.setattr(n, 'SIGNED', {'COFORGE': 'signed.csv'}), monkeypatch.setattr(n, 'DATA', tmp_path)
    return write


def test_second_company_is_compared_with_its_own_signed_file(signed_file):
    signed_file('2026-03-31,12,1400,40,250,200,,20,ppe=NSE adds leased assets.,1,https://example.test/a.pdf')
    n.store(xbrl(balance=BALANCE, symbol='COFORGE', isin='INE591G01025'))
    with n.closing(n.connect()) as db: doc = db.execute('SELECT id FROM documents').fetchone()[0]
    p = n.payload(doc)
    out = {r['concept']: r for r in p['reconcile']}
    assert {c: r['result'] for c, r in out.items()} == dict(revenue='Match', other_income='Match', cash='Match', ppe='Review', dividends_paid='Review')
    year = p['history']['years'][0]
    assert year['pdf'] == dict(ppe=200e6, dividends_paid=20e6) and 'ppe' not in year['caution']  # the known reason replaces the general caution
    assert 'capex_ppe' not in out  # blank in the file means not transcribed, never zero


def test_half_year_is_compared_and_a_confirmed_first_half_keeps_no_caution(signed_file):
    signed_file('2025-09-30,6,,,,,30,0,,1,https://example.test/a.pdf', '2026-03-31,12,,,,,120,99,,1,https://example.test/b.pdf')
    n.store(part('09-30', 200, 300, cash=flows(120, 30), symbol='COFORGE', isin='INE591G01025'))
    doc = n.store(part('03-31', 500, 1200, cash=flows(300, 80), symbol='COFORGE', isin='INE591G01025'))['id']
    first, second = n.payload(doc)['quarterly']['halves']
    assert 'dividends_paid' not in first['caution'] and 'dividends_paid' in first['confirmed'] and 'dividends_paid' in second['caution']
    assert 'full year' in second['caution']['capex_ppe']


def test_signed_coforge_file_is_consistent():
    d = n.pd.read_csv(n.DATA/'coforge_signed.csv', index_col='period_end')
    z = d.fillna(0)
    assert d.index.is_unique and set(d.months) == {6, 12} and d.source.str.startswith('https://').all() and d.pages.notna().all()
    assert ((z.profit_before_tax-z.tax_expense+z.discontinued-z.net_profit).abs() <= 1).all()
    assert ((z.total_equity+z.current_liabilities+z.noncurrent_liabilities+z.liabilities_held_for_sale-z.total_assets).abs() <= 1).all()


def test_zero_first_half_leases_are_not_subtracted():
    leases = lambda v: {**flows(120, 30), 'PaymentsOfLeaseLiabilitiesClassifiedAsFinancingActivities': v}
    n.store(part('09-30', 200, 300, cash=leases(0)))
    n.store(part('03-31', 500, 1200, cash=leases(5)))
    n.store(part('09-30', 200, 300, cash=leases(4)).replace(b'2025', b'2024').replace(b'2026', b'2025'))
    halves = n.payload()['quarterly']['halves']
    assert 'lease_payments' not in halves[-1]['values'] and 'lease_payments' in halves[-1]['caution']


def test_subject_company_stays_first_when_a_filing_carries_its_older_isin():
    n.store(xbrl())
    n.store(xbrl(symbol='COFORGE', isin='INE591G01025'))
    n.store(part('12-31', 400, 700, isin='INE262H01016'))
    p = n.payload()
    assert [d['symbol'] for d in p['documents']] == ['PERSISTENT', 'PERSISTENT', 'COFORGE'] and p['current']['id'] == 1
    assert [q['q'] for q in p['quarterly']['quarters']] == [3, 4]
