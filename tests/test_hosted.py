"""The hosted site from outside: what a stranger, a wrong password, a forged login and a logged-in reader can and cannot do.
Also the Excel route on your own computer, which needs the real server to be tested."""
import http.client, json, os, re, socket, subprocess, sys, time
from pathlib import Path
import pytest
from artha import hosted

ROOT, SITE, WORD = Path(__file__).parent.parent, 'artha.example.com', 'a long enough password'
RUN = """
import json
from artha import serve, industry, company, capital
from demo import made_up
made = made_up.saved(); calls = []
industry.start = lambda: None
industry.load = lambda: made['industry']
capital.load = lambda: made['capital']
company.company = lambda s: dict(symbol=s, name='Made up', isin='X', industry='X') if s in ('EXAMPLE', 'EXSOFT') else (_ for _ in ()).throw(company.CompanyError('No such company'))
company.start = lambda s: (calls.append(s), company.write(company.FOLDER/f'{s}.json', dict(symbol=s, parts={}, collected=company.now())))
company.payload = lambda s: dict(symbol=s, data=made['companies'].get(s), job=dict(running=False, text=''), calls=len(calls))
serve.snapshot = lambda: None
serve.main()
"""


def port():
    with socket.socket() as s: s.bind(('127.0.0.1', 0)); return s.getsockname()[1]


def begin(folder, **env):
    at, log = port(), folder/'server.log'  # a file, because a pipe nobody reads fills up and stops the server
    p = subprocess.Popen([sys.executable, '-c', RUN], cwd=ROOT, env={**{k: v for k, v in os.environ.items() if not k.startswith('ARTHA')}, 'ARTHA_DATA': str(folder), 'PORT': str(at), **env}, stdout=log.open('w'), stderr=subprocess.STDOUT)
    for _ in range(150):
        if p.poll() is not None: return p, at
        try: socket.create_connection(('127.0.0.1', at), .2).close(); return p, at
        except OSError: time.sleep(.1)
    p.kill(); raise AssertionError('The site did not start: '+log.read_text()[-500:])


def ask(at, path, method='GET', body=None, cookie=None, host=SITE, origin='https://'+SITE, **more):
    c = http.client.HTTPConnection('127.0.0.1', at, timeout=8)
    head = {'Host': host, **({'Cookie': cookie} if cookie else {}), **({'Origin': origin} if origin and method == 'POST' else {}), **more}
    c.request(method, path, body, head); r = c.getresponse(); out = r.read(); c.close()
    return r.status, dict(r.getheaders()), out


def enter(at, word=WORD): return ask(at, '/login', 'POST', 'password='+word.replace(' ', '+'))
def post(at, path, cookie, body, **k): return ask(at, path, 'POST', json.dumps(body), cookie, **{'X-Artha': '1', **k})


@pytest.fixture(scope='module')
def site(tmp_path_factory):
    folder = tmp_path_factory.mktemp('site')
    p, at = begin(folder, ARTHA_SITE=SITE, ARTHA_PASSWORD=WORD)
    status, head, _ = enter(at)
    assert status == 303 and head['Location'] == '/company'
    yield at, head['Set-Cookie'].split(';')[0], head['Set-Cookie'], folder
    p.kill(); p.wait()


def test_a_stranger_sees_only_the_login_page(site):
    at, _, _, _ = site
    for path in ('/', '/company', '//company'): s, h, _ = ask(at, path); assert (s, h['Location']) == (303, '/login')
    for path in ('/company/data?symbol=EXAMPLE', '/company/search?q=a', '/company.js', '/research', '/audit', '/nse', '/.local/login.key', '/../artha/hosted.py', '/login/../company', '/LOGIN', '/company%2Fdata'): assert ask(at, path)[0] in (401, 403, 404), path
    for path in ('/company/collect', '/company/workbook', '/refresh', '/yahoo', '/nse/fetch', '/logout'): assert post(at, path, None, dict(symbol='EXAMPLE'))[0] == 401, path
    s, h, page = ask(at, '/login'); assert s == 200 and b'type="password"' in page and WORD.encode() not in page
    assert "default-src 'self'" in h['Content-Security-Policy'] and h['X-Robots-Tag'] == 'noindex' and 'Python' not in h['Server']


def test_the_address_and_the_sender_are_checked(site):
    at, cookie, _, _ = site
    assert ask(at, '/company', cookie=cookie, host='evil.example')[0] == 403 and ask(at, '/health', host='10.0.0.1')[2] == b'ok'
    assert post(at, '/company/collect', cookie, dict(symbol='EXAMPLE'), origin='https://evil.example')[0] == 403
    assert ask(at, '/company/collect', 'POST', '{"symbol":"EXAMPLE"}', cookie)[0] == 403  # without the page's own header
    assert ask(at, '/login', 'POST', 'password='+WORD.replace(' ', '+'), origin='https://evil.example')[0] == 403


def test_forged_and_old_logins_are_refused(site):
    at, cookie, full, _ = site
    assert all(x in full for x in ('HttpOnly', 'Secure', 'SameSite=Strict', 'Path=/')) and full.startswith('__Host-')
    name, value = cookie.split('=', 1); until, mark = value.split('.')
    later = str(int(until)+999)
    for bad in (f'{later}.{mark}', f'{until}.{"0"*64}', f'{until}.', until, '.', f'1000000000.{mark}', f'{until}.{mark}x', 'é.é', '"', f'{until}.é'):
        assert ask(at, '/company/data?symbol=EXAMPLE', cookie=(name+'='+bad).encode('utf8'))[0] == 401, bad


def test_a_reader_can_use_the_company_page_and_nothing_else(site):
    at, cookie, _, _ = site
    s, _, page = ask(at, '/company', cookie=cookie); assert s == 200 and b'Log out' in page and b'Persistent study' not in page
    for name in re.findall(r'(?:src|href)="(/[\w.]+\.(?:js|css))"', page.decode('utf8')): assert ask(at, name, cookie=cookie)[0] == 200, name
    for path in ('/research', '/audit', '/audit-view', '/nse', '/valuation.js', '/login.html', '/.local/login.key'): assert ask(at, path, cookie=cookie)[0] == 404, path
    for path in ('/refresh', '/yahoo', '/nse/import', '/nse/fetch'): assert post(at, path, cookie, {})[0] == 404, path
    s, h, _ = ask(at, '/logout', 'POST', '', cookie); assert s == 303 and 'Max-Age=0' in h['Set-Cookie']


def test_a_recent_collection_is_used_again(site):
    at, cookie, _, _ = site
    count = lambda: json.loads(ask(at, '/company/data?symbol=EXSOFT', cookie=cookie)[2])['calls']
    was = count()
    for again in (False, False, True): assert post(at, '/company/collect', cookie, dict(symbol='EXSOFT', again=again))[0] == 200
    assert count() == was+1
    s, _, body = post(at, '/company/collect', cookie, dict(symbol='NOTREAL')); assert s == 400 and b'No such company' in body and count() == was+1


def test_daily_limit_and_waiting(monkeypatch):
    monkeypatch.setattr(hosted, 'started', hosted.deque()); monkeypatch.setattr(hosted, 'DAILY', 2)
    assert [hosted.allowed(None, False), hosted.allowed(99999, False), hosted.allowed(None, False), hosted.allowed(60, False)] == [None, None, 'full', 'saved']
    assert hosted.allowed(2*3600, False) == 'saved' and hosted.allowed(2*3600, True) == 'full'
    hosted.started[0] -= 90000; assert hosted.allowed(2*3600, True) is None


def test_guessing_is_stopped_and_logins_survive_a_restart(tmp_path):
    p, at = begin(tmp_path, ARTHA_SITE=SITE, ARTHA_PASSWORD=WORD)
    try:
        cookie = enter(at)[1]['Set-Cookie'].split(';')[0]
        assert [enter(at, f'wrong {i}')[0] for i in range(hosted.WRONG)] == [401]*hosted.WRONG
        assert enter(at)[0] == 429 and ask(at, '/company', cookie=cookie)[0] == 200  # those already in are not shut out
    finally: p.kill(); p.wait()
    for word, want in ((WORD, 200), ('another long password', 303)):
        p, at = begin(tmp_path, ARTHA_SITE=SITE, ARTHA_PASSWORD=word)
        try: assert ask(at, '/company', cookie=cookie)[0] == want
        finally: p.kill(); p.wait()


@pytest.mark.parametrize('env, says', [(dict(ARTHA_SITE=SITE), 'at least 14'), (dict(ARTHA_SITE=SITE, ARTHA_PASSWORD='short'), 'at least 14'), (dict(ARTHA_SITE='https://x.com/', ARTHA_PASSWORD=WORD), 'address alone'), (dict(ARTHA_PASSWORD=WORD), 'ARTHA_SITE is not')])
def test_it_will_not_start_unprotected(tmp_path, env, says):
    p, _ = begin(tmp_path, **env)
    assert p.wait(20) != 0 and says in (tmp_path/'server.log').read_text()


def test_excel_file_through_the_server(site):
    import shutil
    from demo import made_up
    if not shutil.which('node'): pytest.skip('Node is not installed')
    at, cookie, _, _ = site
    asked = json.dumps([dict(symbol='EXAMPLE', data=made_up.company('EXAMPLE'), picks={})])
    state = json.loads(subprocess.run(['node', str(ROOT/'tests'/'test_state.js')], input=asked, capture_output=True, text=True, encoding='utf8', check=True).stdout)[0]
    s, h, body = post(at, '/company/workbook', cookie, state)
    assert s == 200 and body[:2] == b'PK' and '.xlsx' in h['Content-Disposition'], body[:200]
