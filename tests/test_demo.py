"""The public demo: it must build, stand on its own under any address, and hold only invented companies."""
import json, re, shutil
import pytest
from demo import build, made_up


@pytest.mark.skipif(not shutil.which('node'), reason='Node is not installed')
def test_demo_stands_alone_and_is_all_invented(tmp_path):
    out = build.build(tmp_path/'site'); page = (out/'index.html').read_text(encoding='utf8')
    assert not re.findall(r'(?:src|href)="/[^"]*"', page) and "'/company?" not in (out/'company.js').read_text(encoding='utf8')
    for name in re.findall(r'(?:src|href)="([\w.]+\.(?:js|css))"', page): assert (out/name).exists(), name
    listed = json.loads((out/'data'/'companies.json').read_text(encoding='utf8'))
    assert [c['symbol'] for c in listed] == list(made_up.COMPANIES) and all(c['name'].startswith('Example ') for c in listed)
    assert 'invented companies' in page and all((out/'data'/f"{c['symbol']}{end}").exists() for c in listed for end in ('.json', '.industry.json'))
    assert all((out/'data'/f"Artha_{c['symbol']}.xlsx").read_bytes()[:2] == b'PK' for c in listed)


@pytest.mark.parametrize('symbol', made_up.COMPANIES)
def test_made_up_accounts_balance(symbol):
    d = made_up.company(symbol)
    for view in ('annual', 'interim'):
        t = d['filed'][view].get('balance')
        if not t: continue
        row = lambda label: next(r['values'] for r in t['rows'] if r['label'] == label)
        for a, e, l, both, x, y in zip(*map(row, ('Total assets', 'Total equity', 'Total liabilities', 'Total equity and liabilites', 'Total non-current assets', 'Total current assets'))): assert a == pytest.approx(e+l) == pytest.approx(both) == pytest.approx(x+y)
