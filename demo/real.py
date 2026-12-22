"""Saves the one real company in the public demo, from what this computer has collected:
    python -m demo.real ITC         writes demo/ITC.json
The copy is dated and small. It keeps the company's filings and the figures the valuation needs. It leaves out news, Yahoo's statements,
price targets, trading volumes, prices older than the index history, and announcements about people. None of those change the valuation."""
from pathlib import Path
import json, sys
from artha import capital, company, industry

SYMBOL, HERE = 'ITC', Path(__file__).parent
FILE = HERE/f'{SYMBOL}.json'
LEFT = dict(status='Left out of the demo', time='')
ABOUT = dict(ITC='ITC sells cigarettes, packaged food and personal care goods. It also has farm produce, paperboard and packaging businesses. Its hotels became a separate listed company in 2025.')


def trim(symbol):
    d = company.payload(symbol)['data']; his, held = industry.load(), capital.load()
    if not d or not his: raise SystemExit(f'Open {symbol} on this computer first, and wait until everything is collected.')
    index = held['index'][capital.MAIN]; since = min(index)
    d['profile'] = {k: v for k, v in d['profile'].items() if not k.startswith('target')} | dict(longBusinessSummary=ABOUT[symbol])
    d['prices'] = dict(days=[[*r[:3], None] for r in d['prices']['days'] if r[0] >= since], events=[e for e in d['prices']['events'] if e[0] >= since])
    d['estimates'] = {k: v for k, v in d['estimates'].items() if k != 'target'}
    d['announcements'] = [a for a in d['announcements'] if a['kind'] not in ('Routine', 'Board and management')]
    d['vendor'], d['crosscheck'], d['news'] = {}, [], None
    d['parts'] = d['parts'] | dict(vendor=LEFT, news=LEFT)
    peers = [p['symbol'] for p in d['peers']['rows']]
    tickers = {s: his['tickers'][s] for s in [symbol, *peers] if s in his['tickers']}
    uses = json.dumps([d['sum']['rows'], d['residual'], d['dcf'], d['capital']])
    tables = {k: v for k, v in his['tables'].items() if k in tickers.values() or k.startswith('Total Market') or json.dumps(k) in uses}
    return dict(data=d, industry=his | dict(tickers=tickers, names={}, tables=tables), capital=held | dict(index={capital.MAIN: index}))


def saved(): return json.loads(FILE.read_text(encoding='utf8'))


if __name__ == '__main__':
    if sys.argv[1:] != [SYMBOL]: raise SystemExit(__doc__)
    FILE.write_text(json.dumps(trim(SYMBOL), ensure_ascii=False, allow_nan=False, separators=(',', ':')), encoding='utf8')
    print(FILE, f'{FILE.stat().st_size/1e3:.0f} KB')
