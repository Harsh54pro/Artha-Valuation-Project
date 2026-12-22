"""Makes the public demo: the company page as a plain website, with a saved copy of one real company and four invented ones in place of the server.
    python -m demo.build            writes the site to the folder "site"
Open it through a local web server, for example: python -m http.server -d site 8000"""
from datetime import date
from pathlib import Path
from unittest.mock import patch
import json, shutil, subprocess
from artha import capital, industry, workbook
from artha.audit import ROOT, WEB
from demo import made_up, real

REPO = 'https://github.com/Harsh54pro/Artha-Valuation-Project'
SCRIPTS = ['capital.js', 'dcf.js', 'comparables.js', 'parts.js', 'residual.js', 'summary.js', 'company.js', 'motion.js']
BANNER = '<aside class="demo"><p><b>Demo.</b> {name} is real, as it stood on {day}, and is not updated. The Example companies are invented.</p><a href="'+REPO+'#run-it-with-real-companies">Run it for any NSE company ↗</a></aside>'
STYLE = '<style>.demo{background:#fff6dd;border-bottom:1px solid #ecd9a4;color:#5c4412;display:flex;flex-wrap:wrap;gap:4px 18px;justify-content:center;padding:9px 16px;font-size:13px;line-height:1.45}.demo p{margin:0;color:inherit}.demo a{color:#5c4412;font-weight:700;white-space:nowrap}.picks{display:flex;flex-wrap:wrap;gap:10px;margin:0 0 18px}.picks button{text-align:left;padding:11px 16px;height:auto}.picks small{display:block;font-weight:400;margin-top:2px}.picks .primary small{color:inherit}</style>'


def swap(text, *pairs):
    """Every replacement must be found, so a later change to the page cannot quietly break the demo."""
    for a, b in pairs:
        if a not in text: raise SystemExit(f'The page no longer contains: {a}')
        text = text.replace(a, b)
    return text


def build(out=ROOT/'site'):
    if out.exists(): shutil.rmtree(out)
    (out/'data').mkdir(parents=True)
    invented, one = made_up.saved(), real.saved()
    companies = {real.SYMBOL: (one['data'], one['industry'], one['capital']), **{s: (d, invented['industry'], invented['capital']) for s, d in invented['companies'].items()}}
    end = date.fromisoformat(one['data']['prices']['days'][-1][0]); banner = BANNER.format(name=real.SYMBOL, day=f'{end.day} {end:%B %Y}')
    write = lambda name, d: (out/'data'/name).write_text(json.dumps(d, allow_nan=False, separators=(',', ':')), encoding='utf8')
    asked = [dict(symbol=s, data=d, picks={}) for s, (d, _, _) in companies.items()]
    states = json.loads(subprocess.run(['node', str(ROOT/'tests'/'test_state.js')], input=json.dumps(asked), capture_output=True, text=True, encoding='utf8', check=True, timeout=60).stdout)
    for (symbol, (data, his, held)), state in zip(companies.items(), states):
        with patch.object(industry, 'load', lambda: his), patch.object(capital, 'load', lambda: held):
            write(symbol+'.json', data)
            peers = [p['symbol'] for p in data['peers']['rows']]
            write(symbol+'.industry.json', {c: industry.view(symbol, data['name'], peers, c or None) for c in ['', *his['tables']]})
            (out/'data'/f'Artha_{symbol}.xlsx').write_bytes(workbook.build(json.loads(json.dumps(data)), state).save())
    write('companies.json', [dict(symbol=s, name=d['name'], industry=d['profile']['industry'], real=s == real.SYMBOL) for s, (d, _, _) in companies.items()])

    for name in SCRIPTS: shutil.copy(WEB/name, out/name)
    (out/'company.js').write_text(swap((WEB/'company.js').read_text(encoding='utf8'), ('/company?symbol=', '?symbol='),
        ('No overlapping figures to compare', 'Yahoo’s statements are left out of this example'), ('The publisher feeds could not be read.', 'Headlines are left out of the demo. The full version collects them.')), encoding='utf8')
    for name in ('motion.css',): shutil.copy(WEB/name, out/name)
    shutil.copy(ROOT/'demo'/'demo.js', out/'demo.js')
    page = swap((WEB/'company.html').read_text(encoding='utf8'), ('<link rel="stylesheet"', STYLE+'\n<link rel="stylesheet"'),
        ('<title>Company search · Artha</title>', '<title>Artha · Value a company four ways</title><meta name="description" content="An interactive demo of Artha, which values companies by discounted cash flow, residual income, comparable companies and sum of the parts. It has one real company, ITC, and four invented ones.">'),
        ('href="/motion.css"', 'href="motion.css"'), ('class="brand" href="/company"', 'class="brand" href="./"'), ('<a class="nav" href="/">Persistent study</a>', f'<a class="nav" href="{REPO}">Code on GitHub ↗</a>'),
        ('aria-label="Search NSE companies" placeholder="Ticker or company name, e.g. ITC"', 'aria-label="Search the demo companies" placeholder="Try: ITC, software, cement, bank"'),
        ('</header>', '</header>'+banner), ('Personal research. Figures come from', 'A demo of a learning project, not investment advice. In the full version, figures come from'), ('are shown as those sources give them.', 'are shown as those sources give them.'),
        ('<script src="/capital.js">', '<script src="demo.js"></script><script src="/capital.js">'), ('src="/', 'src="'))
    (out/'index.html').write_text(page, encoding='utf8')
    (out/'.nojekyll').touch()
    return out


if __name__ == '__main__':
    made = build()
    print(made, f'{sum(f.stat().st_size for f in made.rglob("*") if f.is_file())/1e6:.1f} MB')
