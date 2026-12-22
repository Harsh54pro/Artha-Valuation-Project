"""Synthetic data only. No request leaves the machine."""
import pytest
from artha import news as n

EVERYONE = [dict(symbol=s, name=x) for s, x in (('ZENPAINT', 'Zen Paints Limited'), ('ZENPOWER', 'Zen Power Limited'), ('QUILLTEC', 'Quilltech Systems (India) Limited'), ('PAGEX', 'Page Mills Limited'), ('BSE', 'BSE Limited'), ('ABCD', 'Alpha Bravo Limited'), ('GLOW', 'Glow Limited'))]
NAMES = [e['name'] for e in EVERYONE]


@pytest.fixture(autouse=True)
def sandbox(monkeypatch):
    def offline(*a, **k): raise AssertionError('network used')
    monkeypatch.setattr(n.requests, 'get', offline), n.held.clear()


@pytest.mark.parametrize('title,label', [
    ('Zen Paints Q2 net profit rises 53% to ₹2,521 crore', 'Positive'), ('Zen Power bags ₹440-crore Navy order', 'Positive'), ('Brokerage upgrades Zen Paints to buy', 'Positive'), ('Zen Paints shares hit 52-week high', 'Positive'),
    ('Zen Power shares plunge 20% to lower circuit', 'Negative'), ('Zen Paints Q2 net profit falls 19%', 'Negative'), ('Regulator orders forensic probe into Zen Power', 'Negative'), ('Zen Paints Q2 profit falls 14%; revenue rises', 'Mixed'),
    ('Zen Paints opens a new office', 'Unclear'), ('5 stocks with upside of up to 33%', 'Unclear'), ('Zen Power fails to secure approval', 'Unclear'), ('Will Zen Paints shares rise?', 'Unclear'), ('Zen Power denies fraud claims', 'Unclear'),
    ('Zen Paints profit may rise next year', 'Unclear'), ('Zen Paints among top gainers and losers', 'Unclear')])
def test_tone_follows_the_headline_and_stays_unclear_when_it_should(title, label):
    got, words = n.tone(title)
    assert got == label and bool(words) == (label != 'Unclear') and all(w in title for w in words)


def test_a_company_is_recognised_without_taking_its_neighbours():
    def hit(symbol, text, common=()):
        return bool(n.called(next(e['name'] for e in EVERYONE if e['symbol'] == symbol), symbol, NAMES, set(common)).search(text))
    assert hit('ZENPAINT', 'Zen Paints rises') and not hit('ZENPAINT', 'Zen Power rises') and not hit('ZENPAINT', 'Zen opens a school')
    assert hit('QUILLTEC', 'Quilltech Systems wins') and hit('QUILLTEC', 'Why Quilltech fell') and hit('QUILLTEC', 'QUILLTEC in focus')
    assert hit('PAGEX', 'Page Mills falls') and not hit('PAGEX', 'Page one of the report', ['page'])
    assert not hit('BSE', 'Sensex up on BSE today') and hit('BSE', 'BSE shares jump 9%')
    assert hit('ABCD', 'ABCD: what to watch') and not hit('ABCD', 'ABCDE wins')
    assert not hit('GLOW', 'Glow returns to the market', ['glow']) and hit('GLOW', 'Glow shares rise', ['glow'])


def feed(*items):
    return ('<?xml version="1.0"?><rss><channel>'+''.join(f'<item><title><![CDATA[{t}]]></title><link>{u}</link><pubDate>{d}</pubDate><description><![CDATA[<b>{b}</b>]]></description></item>' for t, u, d, b in items)+'</channel></rss>').encode()


class Reply:
    def __init__(self, content): self.content = content
    def raise_for_status(self): pass


DAY = 'Tue, 22 Dec 2026 10:00:00 +0530'


def test_headlines_are_sorted_into_company_peers_and_sector(monkeypatch):
    asked = []
    body = feed(('Zen Paints Q2 profit rises', 'https://x.test/1', DAY, 'a'), ('Zen Paints Q2 profit rises', 'https://x.test/copy', DAY, 'same story'), ('Market wrap', 'https://x.test/2', DAY, 'Gains led by Zen Paints'),
                ('Zen Power shares fall', 'https://x.test/3', DAY, ''), ('Unsafe link for Zen Paints', 'javascript:alert(1)', DAY, ''), ('No date for Zen Paints', 'https://x.test/4', 'never', ''))
    sector = feed(('Paint makers raise prices', 'https://x.test/5', DAY, ''), ('Zen Power shares fall', 'https://x.test/3', DAY, ''))
    def get(url, **k):
        asked.append(url)
        if 'livemint' in url: raise n.requests.ConnectionError('down')
        return Reply(sector if 'indl-goods' in url else body)
    monkeypatch.setattr(n.requests, 'get', get)
    r = n.headlines(EVERYONE[0], EVERYONE, [EVERYONE[1]], 'Basic Materials', 'Specialty Chemicals')
    assert [(x['title'], x['title_names'], x['tone']) for x in r['company']] == [('Zen Paints Q2 profit rises', True, 'Positive'), ('Market wrap', False, 'Unclear')]
    assert [(x['names'], x['tone']) for x in r['peers']] == [(['ZENPOWER'], 'Negative')] and [x['title'] for x in r['sector']] == ['Paint makers raise prices']
    assert len(r['failed']) == 3 and r['area'] == 'Industrial goods' and 'blurb' not in r['company'][0] and r['company'][0]['time'].startswith('2026-12-22T10:00')
    before = len(asked); n.headlines(EVERYONE[1], EVERYONE, [], 'Basic Materials', ''); assert len(asked) == before+3  # only the failed feeds are asked again


def test_no_feed_at_all_is_a_failure_not_an_empty_result(monkeypatch):
    monkeypatch.setattr(n.requests, 'get', lambda *a, **k: Reply(b'<html>blocked</html>'))
    with pytest.raises(ValueError): n.headlines(EVERYONE[0], EVERYONE, [], None, None)


def test_announcements_are_typed_and_papers_are_found():
    row = lambda subject, text, day='17-Dec-2026 11:55:16', url='https://nsearchives.nseindia.in/corporate/x.pdf': dict(desc=subject, attchmntText=text, an_dt=day, attchmntFile=url)
    a = n.announcements([row('Credit Rating', 'Zen Paints Limited has informed the Exchange about Credit Rating'), row('General Updates', 'Zen Paints Limited has informed the Exchange about strategic combination with Rope Limited', '18-Dec-2026 09:00:00', 'https://evil.test/x.pdf'),
        row('Analysts/Institutional Investor Meet/Con. Call Updates', 'Zen Paints Limited has informed the Exchange about Transcript'), row('Analysts/Institutional Investor Meet/Con. Call Updates', 'Zen Paints Limited has informed the Exchange about Schedule of meet'),
        row('Copy of Newspaper Publication', 'x'), row('Outcome of Board Meeting', 'Zen Paints Limited has submitted to the Exchange, the financial results for the period ended September 30, 2026.'), row('Action(s) taken or orders passed', 'x'), row('Updates', ''), row('Dividend', 'x', 'bad date')])
    assert a[0]['kind'] == 'Deals and expansion' and a[0]['text'] == 'Strategic combination with Rope Limited' and a[0]['url'] is None
    assert [x['kind'] for x in a[1:]] == ['Credit ratings', 'Results and calls', 'Routine', 'Routine', 'Results and calls', 'Legal and regulatory', 'Other updates']
    assert [x['paper'] for x in a].count('Transcript') == 1 and a[1]['text'] == '' and len(a) == 8
