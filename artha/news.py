"""Recent news for one company: its own announcements to NSE, and headlines from publishers' RSS feeds.

    python -m artha.news ITC

Only a headline, its link, publisher and time are kept. The article stays on the publisher's site.
The tone label comes from word rules on the headline alone. It is a sorting aid, not a reading of the article or a forecast."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from threading import Lock
import re, sys, time
import requests
from lxml import etree

AGENT = {'User-Agent': 'Artha-local-research/0.1'}
INDIA = timezone(timedelta(hours=5, minutes=30))
ET, BS, MINT, BL = 'https://economictimes.indiatimes.com/', 'https://www.business-standard.com/rss/', 'https://www.livemint.com/rss/', 'https://www.thehindubusinessline.com/'
FEEDS = [('Economic Times', ET+'news/company/rssfeeds/2143429.cms'), ('Economic Times', ET+'markets/stocks/news/rssfeeds/2146843.cms'), ('Economic Times', ET+'industry/rssfeeds/13352306.cms'),
    ('Business Standard', BS+'companies-101.rss'), ('Business Standard', BS+'companies/news-10101.rss'), ('Business Standard', BS+'companies/quarterly-results-10103.rss'), ('Business Standard', BS+'markets-106.rss'), ('Business Standard', BS+'industry-217.rss'),
    ('Mint', MINT+'companies'), ('Mint', MINT+'markets'), ('Mint', MINT+'industry'), ('BusinessLine', BL+'companies/feeder/default.rss'), ('BusinessLine', BL+'markets/stock-markets/feeder/default.rss'),
    ('CNBC TV18', 'https://www.cnbctv18.com/commonfeeds/v1/cne/rss/market.xml')]
SECTORS = {'Technology': ('Technology', 'tech/information-tech/rssfeeds/78570530.cms'), 'Healthcare': ('Healthcare', 'industry/healthcare/biotech/rssfeeds/13358050.cms'), 'Consumer Defensive': ('Consumer products', 'industry/cons-products/rssfeeds/13358759.cms'),
    'Consumer Cyclical': ('Consumer products', 'industry/cons-products/rssfeeds/13358759.cms'), 'Financial Services': ('Banking and finance', 'industry/banking/finance/rssfeeds/13358259.cms'), 'Energy': ('Energy', 'industry/energy/rssfeeds/13358350.cms'),
    'Utilities': ('Energy', 'industry/energy/rssfeeds/13358350.cms'), 'Industrials': ('Industrial goods', 'industry/indl-goods/svs/rssfeeds/13357688.cms'), 'Basic Materials': ('Industrial goods', 'industry/indl-goods/svs/rssfeeds/13357688.cms'),
    'Real Estate': ('Real estate', 'wealth/real-estate/rssfeeds/48997582.cms'), 'Communication Services': ('Telecom', 'industry/telecom/rssfeeds/13354103.cms')}
INDUSTRIES = [(r'^Auto', ('Automobiles', 'industry/auto/rssfeeds/13359412.cms')), (r'Airlines|Airport|Railroad|Trucking|Freight|Shipping', ('Transport', 'industry/transportation/rssfeeds/13353990.cms')),
    (r'Entertainment|Broadcasting|Publishing', ('Media', 'industry/media/entertainment/rssfeeds/13357212.cms')), (r'Solar|Renewable', ('Renewable energy', 'industry/renewables/rssfeeds/81585238.cms'))]
KEEP = 900  # seconds. Two searches in a row do not ask the publishers twice.
held, guard = {}, Lock()

# ---- Tone ----
GOOD = r"""(?:profits?|pat|net|revenues?|sales|earnings|ebitda|margins?|income|volumes?|bookings)\b[^,;:|]{0,30}\b(?:rises?|rose|jumps?|jumped|surges?|surged|grows?|grew|climbs?|climbed|soars?|soared|doubles?|doubled|triples?|expands?|expanded|improves?|improved|up(?! to))
(?:wins?|won|bags?|bagged|secures?|secured|lands?|landed|receives?|received|clinch(?:es|ed)?)\b[^;:|]{0,45}\b(?:orders?|contracts?|deals?|projects?|approvals?|nod|mandates?)
(?:shares?|stocks?|scrip)\b[^,;:|]{0,40}\b(?:rises?|rose|jumps?|jumped|surges?|surged|gains?|gained|rally|rallies|rallied|soars?|soared|climbs?|climbed|zooms?|zoomed|up(?! to)|rockets?|upper circuit|record high|all-time high|52-week high)
(?:hits?|scales?|touch(?:es)?|at)\b[^,;:|]{0,20}\b(?:record|all-time|52-week|lifetime|fresh)\b[^,;:|]{0,8}\bhighs?
upgrad(?:e|es|ed)|(?:raises?|raised|hikes?|hiked|lifts?|lifted)\b[^,;:|]{0,30}\b(?:guidance|targets?|target price|forecast|outlook|dividend)|beats?\b[^,;:|]{0,20}\b(?:estimates?|expectations?|street)|returns? to profit|swings? to profit|turns? profitable|debt[- ]free|(?:usfda|dcgi|cci|sebi|rbi)\b[^,;:|]{0,20}\b(?:approves?|approval|nod|clears?|clearance)|top gainers?(?! and losers)|upbeat|outperform(?:s|ed)?|strong (?:q[1-4]|results|growth|demand|earnings)|(?:initiates?|maintains?|retains?)\b[^;:|]{0,25}\bbuy\b|broker[’']s call:[^|]*\(buy\)"""
BAD = r"""(?:profits?|pat|net|revenues?|sales|earnings|ebitda|margins?|income|volumes?|bookings)\b[^,;:|]{0,30}\b(?:falls?|fell|drops?|dropped|declines?|declined|slips?|slipped|slumps?|slumped|plunges?|plunged|shrinks?|shrank|tumbles?|tumbled|contracts?|contracted|slides?|slid|down|dips?|dipped|halves|halved)
(?:shares?|stocks?|scrip)\b[^,;:|]{0,40}\b(?:falls?|fell|drops?|dropped|declines?|declined|slips?|slipped|slumps?|slumped|plunges?|plunged|tumbles?|tumbled|cracks?|cracked|crash(?:es|ed)?|tanks?|tanked|sinks?|sank|slides?|slid|down|lower circuit|record low|52-week low|mayhem)
(?:tanks?|tanked|crash(?:es|ed)?|plunges?|plunged|tumbles?|tumbled|nosedives?)\b[^,;:|]{0,25}(?:%|per cent|percent)
downgrad(?:e|es|ed)|(?:cuts?|slash(?:es|ed)?|lowers?|lowered|trims?|trimmed)\b[^,;:|]{0,30}\b(?:guidance|targets?|target price|forecast|outlook|jobs|workforce|stake|dividend)|miss(?:es|ed)?\b[^,;:|]{0,20}\b(?:estimates?|expectations?|street)|net loss|loss(?:es)? (?:widens?|widened)|posts? (?:a )?loss|swings? to loss|layoffs?|lay(?:s|ing) off|fraud|scam|probe[sd]?|raids?|raided|penalt(?:y|ies)|fined|show[- ]cause|tax demand|gst demand|insolvency|bankruptcy|defaults?|defaulted|recalls?|recalled|strikes? at|lawsuit|sued|sues|irregularities|resigns?|quits|headwinds?|(?<!and )losers? today|import alert|warning letter|ban(?:s|ned)?\b|margin pressure|weak (?:q[1-4]|results|demand|earnings)|broker[’']s call:[^|]*\(sell\)"""
GOOD, BAD = (re.compile(r'\b(?:'+'|'.join(t.splitlines())+r')(?!\w)', re.I) for t in (GOOD, BAD))
DOUBT = re.compile(r"\b(?:may|might|could|would|if|whether|not|no|denies|denied|rules out|should you|can|fails?|failed|relief|to contest|despite)\b|n[’']t\b|\?", re.I)


def tone(title):
    """(label, the words that decided it). A question, a denial or a maybe is left unclear, as is a headline that points both ways."""
    good, bad = ([m.group(0).strip() for m in rule.finditer(title)] for rule in (GOOD, BAD))
    if DOUBT.search(title) or not (good or bad): return 'Unclear', []
    return ('Mixed' if good and bad else 'Positive' if good else 'Negative'), good+bad


# ---- Names in headlines ----
# What the press calls a few large companies whose listed name it rarely uses.
PRESS = dict(RELIANCE=['RIL'], HINDUNILVR=['HUL'], LT=['L&T'], SBIN=['SBI'], BHARTIARTL=['Airtel'], KOTAKBANK=['Kotak Bank'])
LEGAL = re.compile(r'[\s,]*\b(?:Limited|Ltd|LIMITED|LTD)\b\.?\s*$')


def called(name, symbol, everyone, common):
    """A pattern for what headlines call a company. A shorter form is used only while no other listed company starts the same way,
    and one word only when it is not an ordinary word in the headlines themselves."""
    full = ' '.join(re.sub(r'\([^)]*\)', ' ', LEGAL.sub('', name)).split())
    forms, words = [full], full.split()
    lower = [n.lower()+' ' for n in everyone]
    for size in range(len(words)-1, 0, -1):
        short = ' '.join(words[:size])
        if re.search(r'(?:&|\band|\bof|\bthe)$', short, re.I): continue
        if sum(n.startswith(short.lower()+' ') for n in lower) > 1 or len(short) < 4 or size == 1 and (short.lower() in common or not short[0].isalpha()): break
        forms.append(short)
    if ' ' not in full and full.lower() in common: forms = [full+t for t in (' Ltd', ' Limited', ' shares', ' share price', ' stock', ' Q1', ' Q2', ' Q3', ' Q4')]
    forms += PRESS.get(symbol, [])
    if re.fullmatch(r'[A-Z&]{3,}', symbol) and symbol not in ('BSE', 'MCX') and symbol.lower() not in common: forms.append(symbol)
    if symbol in ('BSE', 'MCX'): forms = [symbol+t for t in (' Ltd', ' Limited', ' shares', ' share price', ' stock', ' Q1', ' Q2', ' Q3', ' Q4')]  # the exchanges' own names are in half of all market headlines
    return re.compile(r'(?<![\w&])(?:'+'|'.join(sorted({re.escape(f).replace(r'\ ', r'\s+') for f in forms}, key=len, reverse=True))+r')(?![\w&])')


# ---- Feeds ----
def read_feed(publisher, url):
    r = requests.get(url, headers=AGENT, timeout=(5, 15))
    r.raise_for_status()
    root = etree.fromstring(r.content, etree.XMLParser(recover=True, resolve_entities=False, no_network=True))
    if root is None: raise ValueError('not a feed')
    out = []
    for item in root.iter('item'):
        text = lambda tag: ' '.join(re.sub(r'<[^>]+>', ' ', item.findtext(tag) or '').split())
        title, link = text('title'), (item.findtext('link') or '').strip()
        try: when = parsedate_to_datetime(text('pubDate'))
        except (TypeError, ValueError): continue
        if not when.tzinfo: when = when.replace(tzinfo=INDIA)
        if title and link.startswith('https://'): out.append(dict(title=title[:300], url=link, source=publisher, time=when.astimezone(INDIA).isoformat(timespec='minutes'), blurb=text('description')[:600]))
    if not out: raise ValueError('empty feed')
    return out


def feeds(wanted):
    """Items from each feed, and the feeds that failed."""
    def one(feed):
        with guard: kept = held.get(feed[1])
        if kept and time.time()-kept[0] < KEEP: return kept[1]
        try: got = read_feed(*feed)
        except (requests.RequestException, ValueError, etree.XMLSyntaxError): return None
        with guard: held[feed[1]] = (time.time(), got)
        return got
    with ThreadPoolExecutor(6) as pool: found = list(pool.map(one, wanted))
    return found, [f[0]+' · '+f[1].split('/', 3)[3].split('/rssfeeds')[0].removeprefix('rss/')[:40] for f, x in zip(wanted, found) if x is None]


def unique(items):
    seen, out = set(), []
    for i in sorted(items, key=lambda i: i['time'], reverse=True):
        key = re.sub(r'\W', '', i['title'].lower())[:90]
        if key not in seen: seen.add(key), out.append(i)
    return out


def headlines(who, everyone, peers, sector, industry):
    """Headlines on the company, on its peers, and from the feed for its sector."""
    area = next((f for rule, f in INDUSTRIES if re.search(rule, industry or '')), SECTORS.get(sector))
    wanted = FEEDS+([('Economic Times', ET+area[1])] if area else [])
    found, failed = feeds(wanted)
    if len(failed) == len(wanted): raise ValueError('no feed')
    every = unique(i for f in found for i in f or [])
    common = set(re.findall(r'(?<![\w.])[a-z]{3,}\b', ' '.join(i['title']+' '+i['blurb'] for i in every)))
    names = [c['name'] for c in everyone]
    def show(i, **more):
        label, words = tone(i['title'])
        return dict({k: i[k] for k in ('title', 'url', 'source', 'time')}, tone=label, words=words, **more)
    mine, used, own, others = called(who['name'], who['symbol'], names, common), set(), [], []
    for i in every:
        if mine.search(i['title']) or mine.search(i['blurb']): own.append(show(i, title_names=bool(mine.search(i['title'])))), used.add(i['url'])
    rivals = [(p['symbol'], called(p['name'], p['symbol'], names, common)) for p in peers]
    for i in every:
        hit = [s for s, rule in rivals if rule.search(i['title'])] if i['url'] not in used else []
        if hit: others.append(show(i, names=hit)), used.add(i['url'])
    about = [show(i) for i in unique(found[-1] or []) if i['url'] not in used] if area else []
    return dict(company=own[:40], peers=others[:30], sector=about[:25], area=area and area[0], read=len(every), oldest=min((i['time'] for i in every), default=None), feeds=len(wanted), failed=failed)


# ---- Announcements ----
KINDS = [('Routine', r'newspaper|trading window|depositories and participants|\besop\b|esos|esps|stock option|options to purchase|allotment of (?:securities|\d)|loss of (?:share )?certificate|duplicate|book closure|shareholders? meeting|postal ballot|voting results|takeover regulations|committee meeting|investor complaints|registrar|corporate office'),
    ('Credit ratings', r'credit rating'),
    ('Results and calls', r'financial results?|investor presentation|earnings? (?:presentation|call)|transcript|con\.? call|conference call|analysts?/|recording|press release|media (?:statement|release)|outcome of board'),
    ('Deals and expansion', r'acqui|amalgamation|merger|demerger|scheme of arrangement|joint venture|agreements?\b|memorandum|sale or disposal|disposal|divest|capacity|commencement|commercial production|bagging|orders?/contracts?|receiving of orders|new (?:plant|project)|incorporation|strategic|partnership|product launch|expansion'),
    ('Capital and dividends', r'dividend|record date|buy-?back|bonus|rights issue|split|preferential|qualified institution|\bqip\b|raising of funds|fund raising|debentures?|commercial paper|guarantee|redemption|interest payment|loan'),
    ('Board and management', r'director|appointment|resignation|cessation|retirement|superannuation|change in management|auditors?|key managerial|\bkmp\b|\bsmp\b|\bceo\b|\bcfo\b'),
    ('Legal and regulatory', r'orders? (?:passed|received)|action\(s\)|litigation|dispute|penalt|rumour|clarification|news verification|suspension|show cause|tax demand|inspection|fraud|default|regulatory')]
KINDS = [(k, re.compile(r, re.I)) for k, r in KINDS]
OPENING = re.compile(r'^.{0,120}?(?:has|have) (?:informed|submitted to|intimated)(?: to)? the exchange[s,]*(?:\s*(?:about|regarding|that|,)\s*)*', re.I)


def kind(subject, text):
    """The exchange's own subject decides. Its text decides only when the subject is a catch-all."""
    if re.search(r'analysts?/|investor meet', subject, re.I) and not re.search(r'transcript|presentation|recording', text, re.I): return 'Routine'  # notice of a meeting to come
    vague = re.fullmatch(r'(?:general )?updates?|others?|', subject.strip(), re.I)
    return next((k for k, rule in KINDS if rule.search(text if vague else subject)), 'Other updates')


def announcements(rows):
    out = []
    for r in rows:
        try: when = datetime.strptime(r['an_dt'].title(), '%d-%b-%Y %H:%M:%S').isoformat(timespec='minutes')
        except (KeyError, ValueError, AttributeError): continue
        subject, text = ' '.join(str(r.get('desc') or '').split()), ' '.join(str(r.get('attchmntText') or '').split())
        short = OPENING.sub('', text).strip(' .')
        url = str(r.get('attchmntFile') or '')
        # A call transcript or presentation is worth finding, and NSE files many under a general subject.
        paper = next((n for n, rule in (('Transcript', r'transcript'), ('Presentation', r'presentation'), ('Recording', r'recording')) if re.search(rule, subject+' '+short, re.I)), None)
        out.append(dict(time=when, subject=subject, text=(short[:1].upper()+short[1:])[:400] if short.lower() != subject.lower() else '', kind=kind(subject, text), paper=paper, url=url if url.startswith('https://nsearchives.nseindia.') else None))
    out.sort(key=lambda r: r['time'], reverse=True)
    return out


if __name__ == '__main__':
    from . import company as c
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    who = c.company(sys.argv[1].upper())
    got = headlines(who, c.universe(), [], None, None)
    print(got['read'], 'headlines since', got['oldest'], 'failed', got['failed'])
    for h in got['company']: print(h['time'][:10], h['source'], h['tone'], h['words'], h['title'], sep=' | ')
