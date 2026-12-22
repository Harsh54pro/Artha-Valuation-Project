"""Synthetic filings only. No NSE data is stored in the repository."""
from contextlib import closing
import pytest
from artha import nse as n

URL = 'https://nsearchives.nseindia.com/corporate/ixbrl/TEST_1_iXBRL_WEB.html'


@pytest.fixture(autouse=True)
def store(tmp_path, monkeypatch):
    monkeypatch.setattr(n, 'STORE', tmp_path/'filings')
    def offline(*a, **k): raise AssertionError('network used')
    monkeypatch.setattr(n.requests, 'get', offline)


def table(title, unit, rows, columns=2, span=1):
    """rows: (code, label, *values). No values means a heading."""
    periods = [('01-01-2026', '31-03-2026'), ('01-04-2025', '31-03-2026')][-columns:]
    head = [('A', n.START, *(p[0] for p in periods)), ('B', n.END, *(p[1] for p in periods)),
            ('C', n.AUDITED, *['Audited']*columns), ('D', n.BASIS, *['Consolidated']*columns)]
    body = ''.join(f'<tr><th>{r[0]}</th>' + (f'<th colspan="{span}">{r[1]}</th>' + ''.join(f'<td>{v}</td>' for v in r[2:]) if len(r) > 2
                   else f'<th colspan="{span+columns}">{r[1]}</th>') + '</tr>' for r in head+rows)
    return f'<h3>{title}</h3><h3>Amount in ({unit})</h3><table>{body}</table>'


INCOME = [('1', 'Income'), ('', 'Revenue from operations', '100.00', '1,400.00'), ('', 'Other income', '10.00', '40.00'),
    ('', 'Total income', '110.00', '1,440.00'), ('2', 'Expenses'), ('', 'Cost of materials consumed', '0.00', '0.00'),
    ('', 'Purchases of stock-in-trade', '0.00', '0.00'),
    ('', 'Changes in inventories of finished goods, work-in-progress and stock-in-trade', '0.00', '0.00'),
    ('', 'Employee benefit expense', '50.00', '700.00'), ('', 'Finance costs', '5.00', '20.00'),
    ('', 'Depreciation, depletion and amortisation expense', '5.00', '20.00'), ('', 'Other Expenses'),
    ('1', 'Rent', '4.00', '30.00'), ('2', 'Other Expenses', '6.00', '70.00'), ('', 'Total other expenses', '10.00', '100.00'),
    ('', 'Total expenses', '70.00', '840.00'), ('3', 'Total profit before exceptional items and tax', '40.00', '600.00'),
    ('4', 'Exceptional items', '0.00', '(100.00)'), ('5', 'Total profit before tax', '40.00', '500.00'),
    ('6', 'Tax expense', '', ''), ('7', 'Current tax', '12.00', '130.00'), ('8', 'Deferred tax', '(2.00)', '(5.00)'),
    ('9', 'Total tax expenses', '10.00', '125.00'),
    ('10', 'Net movement in regulatory deferral account balances related to profit or loss and the related deferred tax movement', '0.00', '0.00'),
    ('11', 'Net Profit Loss for the period from continuing operations', '30.00', '375.00'),
    ('14', 'Net profit (loss) from discontinued operation after tax', '0.00', '0.00'),
    ('15', 'Share of profit (loss) of associates and joint ventures accounted for using equity method', '0.00', '0.00'),
    ('16', 'Total profit (loss) for period', '30.00', '375.00'), ('21', 'Details of equity share capital', '', ''),
    ('', 'Face value of equity share capital', '5', '5')]
CASH = [('', 'Profit before tax', '500.00'), ('', 'Net cash flows from (used in) operating activities', '300.00'),
    ('', 'Cash flows from used in investing activities'), ('', 'Proceeds from sales of property, plant and equipment', '10.00'),
    ('', 'Purchase of property, plant and equipment', '90.00'), ('', 'Net cash flows from (used in) investing activities', '(80.00)'),
    ('', 'Cash flows from used in financing activities'), ('', 'Dividends paid', '20.00'),
    ('', 'Net cash flows from (used in) financing activities', '(20.00)'),
    ('', 'Net increase (decrease) in cash and cash equivalents before effect of exchange rate changes', '200.00'),
    ('', 'Effect of exchange rate changes on cash and cash equivalents', '(1.00)'),
    ('', 'Net increase (decrease) in cash and cash equivalents', '199.00'),
    ('', 'Cash and cash equivalents cash flow statement at beginning of period', '51.00'),
    ('', 'Cash and cash equivalents cash flow statement at end of period', '250.00')]


def filing(income=INCOME, cash=CASH, unit='Lakhs', approved='21-04-2026', extra='', **info):
    general = {'NSE Symbol': 'PERSISTENT', 'ISIN': n.ISIN, 'Name of company': 'Synthetic Ltd', 'Date of start of financial year': '01-04-2025',
        'Date of board meeting when results were approved': approved, 'Description of presentation currency': 'INR',
        'Level of rounding used in financial results': unit, 'Reporting Quarter': 'Fourth quarter', n.BASIS: 'Consolidated', **info}
    return ('<html><body><h3>General information about company</h3><table>' +
        ''.join(f'<tr><td>{k}</td><td>{v}</td></tr>' for k, v in general.items()) + '</table>' +
        table('Financial Results Ind-AS', unit, income) + table('Cash flow statement, indirect', unit, cash, 1, 3) + extra + '</body></html>').encode()


def swap(rows, label, *values):
    out = [(r[0], label, *values) if r[1] == label and len(r) > 2 else r for r in rows]
    assert out != rows
    return out


def counts():
    with closing(n.connect()) as db: return [db.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0] for t in ('documents', 'lines', 'facts')]


def test_values_units_and_periods():
    result = n.store(filing(), URL, 'download')
    assert result == dict(id=1, status='validated', new=True)
    p = n.payload()
    rows = {r['label']: r for r in p['statements']['income']['rows']}
    assert [c['type'] for c in p['statements']['income']['cols']] == ['quarter', 'year']
    assert rows['Revenue from operations']['values'] == [100*1e5, 1400*1e5]
    assert rows['Exceptional items']['values'][1] == -100*1e5 and rows['Exceptional items']['shown'][1] == '(100.00)'
    assert rows['Face value of equity share capital']['values'] == [None, 5]
    assert p['current']['source'] == URL
    with closing(n.connect()) as db:
        opening = db.execute("SELECT * FROM facts WHERE statement='cash' AND value=5100000").fetchone()
    assert (opening['period_end'], opening['period_type']) == ('2025-03-31', 'instant')


def test_reimport_is_ignored_even_when_page_is_rerendered():
    n.store(filing())
    before = counts()
    assert n.store(filing())['new'] is False
    assert n.store(filing().replace(b'<body>', b'<body>\n<!-- rendered later -->'))['new'] is False
    assert counts() == before


def test_revision_is_kept_and_becomes_current():
    n.store(filing())
    revised = swap(swap(INCOME, 'Rent', '4.00', '20.00'), 'Other Expenses', '6.00', '80.00')
    assert n.store(filing(revised, approved='30-04-2026'))['new']
    p = n.payload()
    assert p['current']['id'] == 2 and [d['id'] for d in p['documents']] == [2, 1]
    assert n.payload(1)['current']['approved'] == '2026-04-21'


def test_failed_filing_never_replaces_the_validated_one():
    n.store(filing())
    bad = n.store(filing(swap(INCOME, 'Total income', '110.00', '1,999.00'), approved='30-04-2026'))
    assert bad['status'] == 'failed'
    assert n.payload()['current']['id'] == 1
    assert n.payload(bad['id'])['current']['status'] == 'failed'


def test_missing_line_and_blank_total_do_not_pass():
    assert n.store(filing([r for r in INCOME if r[1] != 'Total tax expenses']))['status'] == 'failed'
    assert n.store(filing(swap(INCOME, 'Total income', '110.00', '')))['status'] == 'failed'


def test_swapped_capex_labels_are_flagged_and_unmapped():
    normal = n.parse(filing())
    n.validate(normal)
    assert next(r for r in normal['tables']['cash']['rows'] if r['label'].startswith('Purchase'))['concept'] == 'capex_ppe'
    odd = swap(swap(CASH, 'Proceeds from sales of property, plant and equipment', '(90.00)'),
               'Purchase of property, plant and equipment', '(10.00)')
    doc = n.parse(filing(cash=odd))
    checks, issues = n.validate(doc)
    # The fixture has no adjustments section, so that non-blocking check is reported as missing.
    assert {c['name'] for c in checks if c['result'] != 'pass'} == {'Adjustments add up'}
    assert 'look swapped' in issues[0] and 'probably ₹0.90 crore' in issues[0]
    assert next(r for r in doc['tables']['cash']['rows'] if r['label'].startswith('Purchase'))['concept'] is None


def test_lease_mapping_uses_the_section():
    rows = [('', 'Liabilities', ''), ('', 'Non-current liabilities', ''), ('', 'Total non-current liabilities', '0.00'),
            ('', 'Current liabilities', ''), ('1', 'Lease Liabilities', '7.00'), ('', 'Total current liabilities', '7.00')]
    doc = n.parse(filing(extra=table('Statement of Asset and Liabilities', 'Lakhs', rows, 1)))
    assert next(r for r in doc['tables']['balance']['rows'] if r['label'] == 'Lease Liabilities')['concept'] == 'lease_liabilities_current'


def old_form():
    """The 2025 layout: titles inside tables, rupees, other date styles and one line for other assets."""
    page = filing(**{'Description of presentation currency': 'INR (in Actuals)', 'Level of rounding used in financial results': ''}).decode()
    page = page.replace('<h3>Amount in (Lakhs)</h3>', '')
    page = n.re.sub(r'<h3>([^<]+)</h3><table>', r'<table><tr><th colspan="5"><h3>\1</h3></th></tr>', page)
    return page.replace('01-04-2025', '01-Apr-2025').replace('<td>31-03-2026</td></tr>', '<td>2026-03-31</td></tr>').encode()


def test_2025_form_in_rupees():
    assert n.store(old_form())['status'] == 'validated'
    p = n.payload()
    assert p['current']['rounding'] == 'actuals'
    assert next(r for r in p['statements']['income']['rows'] if r['label'] == 'Revenue from operations')['values'] == [100, 1400]


def balance(rows): return table('Statement of Asset and Liabilities', 'Lakhs', rows, 1)


def test_single_other_line_replaces_missing_total():
    rows = [('', 'Assets', ''), ('2', 'Current assets', ''), ('', 'Inventories', '1.00'), ('', 'Total current financial assets', '2.00'),
            ('', 'Current tax assets (net)', '0.00'), ('', 'Other current assets', '3.00'), ('', 'Total current assets', '6.00')]
    checks, _ = n.validate(n.parse(filing(extra=balance(rows))))
    assert next(c for c in checks if c['name'] == 'Current assets add up')['result'] == 'pass'


def test_company_payables_line_is_used_when_the_standard_line_is_zero():
    rows = [('', 'Liabilities', ''), ('', 'Current liabilities', ''), ('', 'Total Trade payable', '0.00'),
            ('', 'Other current liabilities', '9.00'), ('1', 'Trade payables', '9.00'), ('', 'Total current liabilities', '9.00')]
    doc = n.parse(filing(extra=balance(rows)))
    _, issues = n.validate(doc)
    mapped = [r for r in doc['tables']['balance']['rows'] if r['concept'] == 'payables_current']
    assert [r['label'] for r in mapped] == ['Trade payables'] and any('own line' in i for i in issues)


def test_expense_line_starting_with_net_is_not_a_total():
    rows = [(r[0], 'Net (gain)/ loss on exchange', *r[2:]) if r[1] == 'Rent' else r for r in INCOME]
    assert n.store(filing(rows))['status'] == 'validated'


def test_wrong_owner_split_is_flagged_and_unmapped():
    def owner(year):
        rows = INCOME+[('', 'Total Comprehensive Income for the period', '30.00', '400.00'), ('19', 'Total profit or loss, attributable to', '', ''),
            ('', 'Profit or loss, attributable to owners of parent', '30.00', year),
            ('', 'Total profit or loss, attributable to non-controlling interests', '0.00', '10.00')]
        doc = n.parse(filing(rows))
        _, issues = n.validate(doc)
        return next(r for r in doc['tables']['income']['rows'] if r['label'].endswith('to owners of parent'))['concept'], issues
    assert owner('365.00') == ('net_profit_owners', [])
    concept, issues = owner('390.00')
    assert concept is None and 'comprehensive income instead' in issues[0]


def test_empty_segment_table_is_reported_once():
    checks, issues = n.validate(n.parse(filing(extra=table('Format for Reporting Segment wise', 'Lakhs',
        [('1', 'Segment Revenue (Income)'), ('', 'Revenue from operations', '0.00', '0.00')]))))
    assert not any(c['name'].startswith('Segment') for c in checks) and issues == ['The segment table was left empty in this filing.']


def test_reparse_supersedes_only_when_validated(monkeypatch):
    n.store(filing(), URL, 'download')
    monkeypatch.setattr(n, 'PARSER', 'next')
    n.reparse()
    assert [d['id'] for d in n.payload()['documents']] == [2] and n.payload()['current']['source'] == URL
    monkeypatch.setattr(n, 'PARSER', 'broken')
    monkeypatch.setattr(n, 'validate', lambda doc: ([dict(blocking=True, result='fail')], []))
    n.reparse()
    assert n.payload()['current']['id'] == 2 and counts()[0] == 3


def test_other_company_is_listed_but_not_the_default():
    n.store(filing(ISIN='INE591G01025', **{'Name of company': 'Peer Ltd'}))
    assert n.payload()['current'] is None and n.payload(1)['current']['company'] == 'Peer Ltd'
    n.store(filing())
    assert n.payload()['current']['id'] == 2 and [d['id'] for d in n.payload()['documents']] == [2, 1]
    assert n.payload(1)['reconcile'] == []


def test_wide_amount_cells():
    page = filing().replace(b'<th colspan="3">Net cash flows from (used in) investing activities</th><td>',
                            b'<th>Net cash flows from (used in) investing activities</th><td colspan="3">')
    assert page != filing()
    assert n.store(page)['status'] == 'validated'


@pytest.mark.parametrize('content, message', [
    (b'', 'Empty'), (b'<html><title>Captcha</title><body>Verify</body></html>', 'Not an NSE'),
    (filing(unit='Bushels'), 'unknown unit'), (filing(ISIN='XX'), 'ISIN'),
    (filing().replace(b'<h3>Amount in (Lakhs)</h3>', b'', 1), 'unit missing'),
    (filing().replace(b'Amount in (Lakhs)', b'Amount in (Crores)', 1), 'does not match'),
    (filing().replace(b'<td>31-03-2026</td></tr>', b'<td>31-12-2025</td></tr>', 1), 'mismatched period'),
    (filing().replace(b'1,400.00', b'14OO'), 'Unreadable amount'),
    (filing(**{'Description of presentation currency': 'USD'}), 'not INR'),
    (filing().replace(b'<td>Consolidated</td></tr>', b'<td>Standalone</td></tr>', 2), 'basis')])
def test_rejects_without_storing(content, message):
    with pytest.raises(n.FilingError, match=message): n.store(content)
    assert counts() == [0, 0, 0]


@pytest.mark.parametrize('url', ['http://nsearchives.nseindia.com/corporate/ixbrl/a.html', 'https://example.com/corporate/ixbrl/a.html',
    'https://nsearchives.nseindia.com@example.com/corporate/ixbrl/a.html', 'https://nsearchives.nseindia.com/corporate/ixbrl/../a.html',
    'file:///etc/passwd'])
def test_download_is_limited_to_nse(url):
    with pytest.raises(n.FilingError, match='Only nsearchives'): n.download(url)


def test_empty_store_and_no_network_on_view():
    assert n.payload() == dict(documents=[], current=None)
    n.store(filing())
    assert n.payload()['current']  # the offline fixture fails the test if this contacts NSE


def test_reconciles_with_transcribed_pdf_units():
    rows = [dict(concept='receivables_current', value=333438.70*1e5, period_end='2026-03-31', period_type='instant'),
            dict(concept='net_profit', value=1.0, period_end='2026-03-31', period_type='year')]
    out = {r['field']: r['result'] for r in n.reconcile(dict(isin=n.ISIN, basis='Consolidated', period_end='2026-03-31'), rows)}
    assert out['Current receivables'] == 'Match' and out['Net profit for the year'] == 'Review' and out['Capex outflow'] == 'Not mapped'
