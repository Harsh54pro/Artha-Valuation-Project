"""Synthetic reports drawn here. No request leaves the machine and no real report is used."""
import json
import pymupdf
import pytest
from artha import company as c
from artha import notes

CR = 1e7
FILED = dict(balance=dict(cols=[dict(end='2026-03-31'), dict(end='2025-03-31')], rows=[dict(label=k, values=[a*CR, b*CR]) for k, a, b in (
    ('Property, plant and equipment', 310, 280), ('Inventories', 45.5, 41.25), ('Trade receivables, current', 1200, 1100), ('Total assets', 5000, 4600), ('Total equity', 3000, 2800))]),
    income=dict(rows=[dict(label='Finance costs', values=[12.5, None])]))


def page(doc, rows, size=(595, 842), offset=0, new=True):
    p = doc.new_page(width=size[0], height=size[1]) if new else doc[-1]
    for y, cells in rows:
        for x, text in cells:  # numbers are right-aligned at x, words start there
            right = notes.value(text) is not None or text in notes.DASH
            p.insert_text((offset+x-(pymupdf.get_text_length(text, fontsize=9) if right else 0), y), text, fontsize=9)
    return p


BALANCE = [(60, [(50, 'Consolidated Balance Sheet as at March 31, 2026')]), (90, [(50, 'Inventories'), (400, '45.50'), (500, '41.25')]), (105, [(50, 'Trade receivables'), (400, '1,200.00'), (500, '1,100.00')]),
           (120, [(50, 'Total assets'), (400, '5,000.00'), (500, '4,600.00')]), (135, [(50, 'Total equity'), (400, '3,000.00'), (500, '2,800.00')])]
HEAD = (40, [(50, 'Notes to the consolidated financial statements')])
STOCK = [HEAD, (80, [(50, '5. Inventories')]), (100, [(370, 'As at'), (470, 'As at')]), (112, [(340, 'March 31, 2026'), (440, 'March 31, 2025')]), (130, [(50, 'Raw materials and'), ]), (141, [(50, 'components'), (400, '20.50'), (500, '21.25')]),
         (160, [(50, 'Finished goods'), (400, '25.00'), (500, '20.00')]), (179, [(50, 'Goods in transit'), (400, '-'), (500, '-')]), (198, [(50, 'Total'), (400, '45.50'), (500, '41.25')]),
         (240, [(50, '6. Trade receivables')]), (260, [(370, 'As at'), (470, 'As at')]), (272, [(340, 'March 31, 2026'), (440, 'March 31, 2025')]), (290, [(50, 'Unsecured, considered good'), (400, '1,210.00'), (500, '1,105.00')]),
         (309, [(50, 'Less: Allowance'), (400, '(10.00)'), (500, '(5.00)')]), (328, [(50, 'Total'), (400, '1,200.00'), (500, '1,100.00')])]
OTHER = [(40, [(50, 'Notes to the standalone financial statements')]), (80, [(50, '5. Inventories')]), (100, [(50, 'Raw materials'), (400, '99.00'), (500, '98.00')]), (120, [(50, 'Total'), (400, '45.50'), (500, '41.25')])]


def report(tmp_path, *pages, name='r.pdf', **k):
    doc = pymupdf.open()
    for p in pages: page(doc, p, **k)
    doc.save(tmp_path/name)
    return tmp_path/name


def table(found, key): return next(n for n in found['notes'] if n['key'] == key)


@pytest.mark.parametrize('text, number', [('1,23,456.70', 123456.7), ('(12.5)', -12.5), ('45%', 45), ('46)', None), ('-', None), ('Note', None), ('–3', -3)])
def test_printed_numbers(text, number): assert notes.value(text) == number


def test_note_is_found_by_its_filed_total_and_copied_as_printed(tmp_path):
    found = notes.read(report(tmp_path, BALANCE, STOCK, *[OTHER]*5), FILED)
    note = table(found, 'stock')
    assert (found['end'], found['unit'], note['confirmed'], note['ties'][0]['both']) == ('2026-03-31', '₹ crore', True, True)
    assert note['tables'][0]['cols'] == ['As at March 31, 2026', 'As at March 31, 2025']
    assert [(r['label'], r['values']) for r in note['tables'][0]['rows']] == [('Raw materials and components', ['20.50', '21.25']), ('Finished goods', ['25.00', '20.00']), ('Goods in transit', ['-', '-']), ('Total', ['45.50', '41.25'])]
    assert table(found, 'receivables')['tables'][0]['rows'][1]['values'] == ['(10.00)', '(5.00)']


def test_ageing_headings_on_two_lines_stay_whole(tmp_path):
    aged = STOCK[1:-6]+[(240, [(50, '6. Trade receivables')]), (260, [(230, 'Not due'), (310, 'Less than'), (390, '6 months'), (470, 'Total')]), (271, [(310, '6 months'), (390, '- 1 year')]),
        (290, [(50, 'Undisputed, considered good'), (260, '900.00'), (345, '200.00'), (425, '100.00'), (500, '1,200.00')]), (309, [(50, 'Total'), (260, '900.00'), (345, '200.00'), (425, '100.00'), (500, '1,200.00')])]
    assert table(notes.read(report(tmp_path, BALANCE, aged), FILED), 'receivables')['tables'][-1]['cols'] == ['Not due', 'Less than 6 months', '6 months - 1 year', 'Total']


@pytest.mark.parametrize('text, number', [('6 months - 1 year', None), ('6 Months months Years', None), ('3B. Capital work-in-progress', (3, 2)), ('5.7.Depreciation', (5, 7)), ('Note 02 Property', (2,)), ('43 OTHER EXPENSES', (43,)), ('31st March, 2026', None)])
def test_note_numbers(text, number): assert notes.number_of(text) == number


def test_standalone_pages_are_never_mixed_in(tmp_path):
    found = notes.read(report(tmp_path, BALANCE, STOCK, *[OTHER]*5), FILED)
    assert found['pages'][1] == 2 and '99.00' not in json.dumps(found)


def test_total_that_differs_from_the_filing_is_not_confirmed(tmp_path):
    changed = [(y, [(x, t.replace('45.50', '46.10')) for x, t in cells]) for y, cells in STOCK]
    note = table(notes.read(report(tmp_path, BALANCE, HEAD and changed), FILED), 'stock')
    assert not note['confirmed'] and note['ties'] == [] and note['filed'][0]['value'] == 45.5


def test_report_for_another_company_is_refused(tmp_path):
    wrong = [(y, [(x, t.replace('5,000.00', '7,000.00').replace('4,600.00', '7,100.00')) for x, t in cells]) for y, cells in BALANCE]
    with pytest.raises(ValueError): notes.read(report(tmp_path, wrong, STOCK), FILED)


def test_prior_year_column_does_not_pass_for_the_report_year(tmp_path):
    later = [(y, [(x, t.replace('2026', '2027').replace('5,000.00', '5,500.00').replace('4,600.00', '5,000.00').replace('2,800.00', '3,000.00')) for x, t in cells]) for y, cells in BALANCE]
    with pytest.raises(ValueError): notes.read(report(tmp_path, later, STOCK), FILED)


def test_two_printed_pages_on_one_sheet_are_read_separately(tmp_path):
    doc = pymupdf.open()
    for left, right in ((BALANCE, STOCK), (STOCK, STOCK)):
        page(doc, left, size=(1190, 842)); page(doc, right, offset=595, new=False)
    doc.save(tmp_path/'s.pdf')
    assert table(notes.read(tmp_path/'s.pdf', FILED), 'stock')['tables'][0]['rows'][-1]['values'] == ['45.50', '41.25']


def test_sideways_page_is_turned(tmp_path):
    doc = pymupdf.open()
    page(doc, BALANCE)
    p = doc.new_page(width=595, height=842)
    for y, cells in STOCK:  # the same note, printed bottom to top on an upright page
        for x, text in cells:
            right = notes.value(text) is not None or text in notes.DASH
            p.insert_text((y, 842-(x-(pymupdf.get_text_length(text, fontsize=9) if right else 0))), text, fontsize=9, rotate=90)
    doc.save(tmp_path/'t.pdf')
    assert [r['values'] for r in table(notes.read(tmp_path/'t.pdf', FILED), 'stock')['tables'][0]['rows']] == [['20.50', '21.25'], ['25.00', '20.00'], ['-', '-'], ['45.50', '41.25']]


class Reply:
    def __init__(self, body, size=None): self.body, self.headers = body, {'Content-Length': str(size or len(body))}
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def raise_for_status(self): pass
    def iter_content(self, n): yield self.body


def test_a_download_that_ends_early_is_refused(tmp_path, monkeypatch):
    whole = report(tmp_path, BALANCE).read_bytes()
    sent = [Reply(whole[:-60], len(whole)), Reply(whole)]
    monkeypatch.setattr(c.requests, 'get', lambda *a, **k: sent.pop(0))
    c.download_report('https://x', tmp_path/'d.pdf')
    assert (tmp_path/'d.pdf').read_bytes() == whole and not sent
    monkeypatch.setattr(c.requests, 'get', lambda *a, **k: Reply(whole[:-60], len(whole)))
    with pytest.raises(c.CompanyError): c.download_report('https://x', tmp_path/'d.pdf')
    monkeypatch.setattr(c.requests, 'get', lambda *a, **k: Reply(b'%PDF-', c.LARGEST+1))
    with pytest.raises(c.CompanyError): c.download_report('https://x', tmp_path/'d.pdf')


def test_same_report_is_read_once_and_the_pdf_is_not_kept(tmp_path, monkeypatch):
    source, asked = report(tmp_path, BALANCE, STOCK), []
    monkeypatch.setattr(c, 'FOLDER', tmp_path/'companies')
    monkeypatch.setattr(c.nse, 'detailed', lambda s: dict(basis='Consolidated', annual=FILED, interim={}))
    monkeypatch.setattr(c, 'download_report', lambda url, path: asked.append((url, path)) or path.write_bytes(source.read_bytes()))
    listed = [dict(year='2025–26', url='https://a')]
    first = c.read_notes('TESTCO', listed)
    assert c.read_notes('TESTCO', listed) == first and len(asked) == 1 and not asked[0][1].exists()
    c.read_notes('TESTCO', [dict(year='2026–27', url='https://b')])
    assert len(asked) == 2
    monkeypatch.setattr(c.nse, 'detailed', lambda s: dict(basis=None, annual={}, interim={}))
    for reports in ([], [dict(year='2025–26', url='https://c')]):
        with pytest.raises(c.CompanyError): c.read_notes('BANK', reports)
