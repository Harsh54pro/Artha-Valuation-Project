"""Makes the public demo: the company page as a plain website, with invented companies in place of the server.
    python -m demo.build            writes the site to the folder "site"
Open it through a local web server, for example: python -m http.server -d site 8000"""
from pathlib import Path
from unittest.mock import patch
import json, shutil, subprocess
from artha import capital, industry, workbook
from artha.audit import ROOT, WEB
from demo import made_up

REPO = 'https://github.com/Harsh54pro/Artha-Valuation-Project'
SCRIPTS = ['capital.js', 'dcf.js', 'comparables.js', 'parts.js', 'residual.js', 'summary.js', 'company.js', 'motion.js']
BANNER = f'<aside class="demo"><p><b>Demo with invented companies.</b> Every company and number here is made up. Source names such as NSE and Yahoo show where real figures would come from.</p><a href="{REPO}#run-it-with-real-companies">Use real companies ↗</a></aside>'
STYLE = '<style>.demo{background:#fff6dd;border-bottom:1px solid #ecd9a4;color:#5c4412;display:flex;flex-wrap:wrap;gap:4px 18px;justify-content:center;padding:9px 16px;font-size:13px;line-height:1.45}.demo p{margin:0;color:inherit}.demo a{color:#5c4412;font-weight:700;white-space:nowrap}.picks{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 18px}.picks button{text-align:left;padding:11px 16px;height:auto}.picks small{display:block;font-weight:400;margin-top:2px}</style>'


def swap(text, *pairs):
    """Every replacement must be found, so a later change to the page cannot quietly break the demo."""
    for a, b in pairs:
        if a not in text: raise SystemExit(f'The page no longer contains: {a}')
        text = text.replace(a, b)
    return text


def build(out=ROOT/'site'):
    if out.exists(): shutil.rmtree(out)
    (out/'data').mkdir(parents=True)
    saved = made_up.saved(); his = saved['industry']
    write = lambda name, d: (out/'data'/name).write_text(json.dumps(d, allow_nan=False, separators=(',', ':')), encoding='utf8')
    asked = [dict(symbol=s, data=d, picks={}) for s, d in saved['companies'].items()]
    states = json.loads(subprocess.run(['node', str(ROOT/'tests'/'test_state.js')], input=json.dumps(asked), capture_output=True, text=True, encoding='utf8', check=True, timeout=60).stdout)
    with patch.object(industry, 'load', lambda: his), patch.object(capital, 'load', lambda: saved['capital']):
        for (symbol, data), state in zip(saved['companies'].items(), states):
            write(symbol+'.json', data)
            peers = [p['symbol'] for p in data['peers']['rows']]
            write(symbol+'.industry.json', {c: industry.view(symbol, data['name'], peers, c or None) for c in ['', *his['tables']]})
            (out/'data'/f'Artha_{symbol}.xlsx').write_bytes(workbook.build(json.loads(json.dumps(data)), state).save())
    write('companies.json', [dict(symbol=s, name=d['name'], industry=d['profile']['industry']) for s, d in saved['companies'].items()])

    for name in SCRIPTS: shutil.copy(WEB/name, out/name)
    (out/'company.js').write_text(swap((WEB/'company.js').read_text(encoding='utf8'), ('/company?symbol=', '?symbol=')), encoding='utf8')
    for name in ('motion.css',): shutil.copy(WEB/name, out/name)
    shutil.copy(ROOT/'demo'/'demo.js', out/'demo.js')
    page = swap((WEB/'company.html').read_text(encoding='utf8'), ('<link rel="stylesheet"', STYLE+'\n<link rel="stylesheet"'),
        ('<title>Company search · Artha</title>', '<title>Artha · Value a company four ways</title><meta name="description" content="An interactive demo of Artha, which values companies by discounted cash flow, residual income, comparable companies and sum of the parts. The companies are invented.">'),
        ('href="/motion.css"', 'href="motion.css"'), ('class="brand" href="/company"', 'class="brand" href="./"'), ('<a class="nav" href="/">Persistent study</a>', f'<a class="nav" href="{REPO}">Code on GitHub ↗</a>'),
        ('aria-label="Search NSE companies" placeholder="Ticker or company name, e.g. ITC"', 'aria-label="Search the invented companies" placeholder="Try: electricals, software, cement, bank"'),
        ('</header>', '</header>'+BANNER), ('Personal research. Figures come from', 'A demo of a learning project, not investment advice. In the full version, figures come from'), ('are shown as those sources give them.', 'are shown as those sources give them. Here they are all invented.'),
        ('<script src="/capital.js">', '<script src="demo.js"></script><script src="/capital.js">'), ('src="/', 'src="'))
    (out/'index.html').write_text(page, encoding='utf8')
    (out/'.nojekyll').touch()
    return out


if __name__ == '__main__':
    made = build()
    print(made, f'{sum(f.stat().st_size for f in made.rglob("*") if f.is_file())/1e6:.1f} MB')
