"""The public demo: it must build, stand on its own under any address, say which company is real, and hold only what was chosen to be public."""
import json, re, shutil, subprocess
from pathlib import Path
import pytest
from artha import capital, industry, workbook
from demo import build, made_up, real


@pytest.mark.skipif(not shutil.which('node'), reason='Node is not installed')
def test_demo_stands_alone_and_says_what_is_real(tmp_path):
    out = build.build(tmp_path/'site'); page = (out/'index.html').read_text(encoding='utf8')
    assert not re.findall(r'(?:src|href)="/[^"]*"', page) and "'/company?" not in (out/'company.js').read_text(encoding='utf8')
    for name in re.findall(r'(?:src|href)="([\w.]+\.(?:js|css))"', page): assert (out/name).exists(), name
    listed = json.loads((out/'data'/'companies.json').read_text(encoding='utf8'))
    assert [c['symbol'] for c in listed] == [real.SYMBOL, *made_up.COMPANIES] and all(c['real'] == (not c['name'].startswith('Example ')) for c in listed)
    assert 'ITC is real, as it stood on 22 December 2026, and is not updated. The Example companies are invented.' in page
    assert all((out/'data'/f"{c['symbol']}{end}").exists() for c in listed for end in ('.json', '.industry.json'))
    assert all((out/'data'/f"Artha_{c['symbol']}.xlsx").read_bytes()[:2] == b'PK' for c in listed)


def test_real_company_holds_only_what_the_valuation_needs():
    held = real.saved(); d = held['data']
    assert not d['vendor'] and not d['news'] and not d['crosscheck'] and 'target' not in d['estimates'] and not [k for k in d['profile'] if k.startswith('target')]
    assert d['profile']['longBusinessSummary'] == real.ABOUT['ITC'] and all(r[3] is None for r in d['prices']['days']) and len(d['prices']['days']) < 1400
    assert not {a['kind'] for a in d['announcements']} & {'Routine', 'Board and management'}
    assert len(held['industry']['tables']) < 15 and not held['industry']['names'] and real.FILE.stat().st_size < 700_000
    assert [p.name for p in Path(real.HERE).glob('*.json')] == ['ITC.json']


@pytest.mark.skipif(not shutil.which('node'), reason='Node is not installed')
def test_real_company_page_and_excel_agree(monkeypatch):
    held = real.saved(); near = lambda x: pytest.approx(x, rel=1e-6)
    monkeypatch.setattr(industry, 'load', lambda: held['industry']); monkeypatch.setattr(capital, 'load', lambda: held['capital'])
    asked = json.dumps([dict(symbol='ITC', data=held['data'], picks={})])
    state = json.loads(subprocess.run(['node', str(Path(__file__).parent/'test_state.js')], input=asked, capture_output=True, text=True, encoding='utf8', check=True, timeout=60).stdout)[0]
    m = workbook.build(held['data'], state)
    assert not m.errors and len(state['methods']) == 4 and m.book.value('Summary', 6, 3) == near(state['headline'])
    for x in state['methods']: assert m.book.value('Summary', 11+['dcf', 'residual', 'comps', 'parts'].index(x['key']), 3) == near(x['value']), x['key']


@pytest.mark.parametrize('symbol', made_up.COMPANIES)
def test_made_up_accounts_balance(symbol):
    d = made_up.company(symbol)
    for view in ('annual', 'interim'):
        t = d['filed'][view].get('balance')
        if not t: continue
        row = lambda label: next(r['values'] for r in t['rows'] if r['label'] == label)
        for a, e, l, both, x, y in zip(*map(row, ('Total assets', 'Total equity', 'Total liabilities', 'Total equity and liabilites', 'Total non-current assets', 'Total current assets'))): assert a == pytest.approx(e+l) == pytest.approx(both) == pytest.approx(x+y)
