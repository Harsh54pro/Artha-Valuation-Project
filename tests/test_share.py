"""Sharing from this computer. A small script stands in for Tailscale, so nothing is really shared."""
import http.client, json, os, socket, subprocess, sys, time
from pathlib import Path
import pytest
from artha import hosted, share

ROOT, NAME, WORD = Path(__file__).parent.parent, 'my-pc.tail1234.ts.net', 'a long enough password'
FAKE = """
import json, sys, time, pathlib
if sys.argv[1] == 'status': print(json.dumps(dict(BackendState='Running', Self=dict(DNSName='My-PC.tail1234.ts.net.'))))
else: pathlib.Path(sys.argv[0]).with_name('asked.txt').write_text(' '.join(sys.argv[1:])); time.sleep(float(pathlib.Path(sys.argv[0]).with_name('life.txt').read_text()))
"""


def stand_in(folder, life='60'):
    (folder/'fake.py').write_text(FAKE); (folder/'life.txt').write_text(life)
    return [sys.executable, str(folder/'fake.py')]


def test_address_is_read_and_problems_are_explained(tmp_path, monkeypatch):
    assert share.address(stand_in(tmp_path)) == NAME
    for bad in ("print('{\"BackendState\":\"NeedsLogin\",\"Self\":{\"DNSName\":\"\"}}')", "print('oops')"):
        (tmp_path/'bad.py').write_text(bad)
        with pytest.raises(SystemExit, match='Open the Tailscale app'): share.address([sys.executable, str(tmp_path/'bad.py')])
    monkeypatch.setattr(share.shutil, 'which', lambda n: None); monkeypatch.setattr(share, 'PLACES', [])
    with pytest.raises(SystemExit, match='not installed'): share.tool()


def test_password_is_confirmed_checked_and_never_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(hosted, 'SITE', NAME); monkeypatch.setattr(hosted, 'key', b''); monkeypatch.setenv('ARTHA_PASSWORD', '')
    said = []
    def typed(*words):
        left = list(words); share.password(hosted, tmp_path, lambda _: left.pop(0), said.append); assert not left
        return hosted.key
    first = typed('short', WORD, 'a slip of the finger', WORD, WORD)
    assert typed(WORD) == first
    assert typed('a mistyped password', '', WORD) == first  # Enter goes back, and the old one still counts
    changed = typed('a brand new password', 'a brand new password'); assert changed != first and typed('a brand new password') == changed
    kept = b''.join(f.read_bytes() for f in tmp_path.iterdir()); assert WORD.encode() not in kept and b'brand new' not in kept and first not in kept and changed not in kept


def running(folder, life):
    with socket.socket() as s: s.bind(('127.0.0.1', 0)); at = s.getsockname()[1]
    code = f"from artha import share, industry\nindustry.start = lambda: None\nshare.PORT = {str(at)!r}\nshare.tool = lambda: {stand_in(folder, life)!r}\nshare.awake = lambda on: print('awake', on, flush=True)\nshare.main()"
    env = {k: v for k, v in os.environ.items() if not k.startswith('ARTHA')}
    return subprocess.Popen([sys.executable, '-c', code], cwd=ROOT, env={**env, 'ARTHA_DATA': str(folder/'data'), 'ARTHA_PASSWORD': WORD, 'PYTHONUTF8': '1'}, stdout=(folder/'log.txt').open('w'), stderr=subprocess.STDOUT), at


def test_one_command_shares_and_stops_with_the_tunnel(tmp_path):
    p, at = running(tmp_path, '6')
    try:
        for _ in range(100):
            if (tmp_path/'asked.txt').exists(): break
            time.sleep(.1)
        def get(host, path='/company'):
            c = http.client.HTTPConnection('127.0.0.1', at, timeout=5); c.request('GET', path, headers={'Host': host}); r = c.getresponse(); r.read(); return r.status
        assert get(NAME) == 303 and get(NAME, '/login') == 200 and get('127.0.0.1') == 403
        assert (tmp_path/'asked.txt').read_text() == f'funnel {at}'
        # Only this computer can reach the site directly. Everyone else has to use the https address.
        own = socket.gethostbyname(socket.gethostname())
        if not own.startswith('127.'):
            with pytest.raises(OSError): socket.create_connection((own, at), 2)
        assert p.wait(20) != 0
        log = (tmp_path/'log.txt').read_text(encoding='utf8')
        assert f'https://{NAME}' in log and 'Tailscale stopped sharing' in log and 'awake True' in log and log.rindex('awake False') > log.rindex('awake True') and WORD not in log
    finally:
        if p.poll() is None: p.kill()


def test_the_ordinary_site_starts_without_a_password():
    code = "import http.server, sys\nfrom artha import serve, industry\nindustry.start = lambda: None\nserve.snapshot = lambda: None\nseen = []\nserve.ThreadingHTTPServer = lambda at, h: seen.append(at) or type('S', (), dict(serve_forever=lambda s: None))()\nserve.main(); print(seen)"
    env = {k: v for k, v in os.environ.items() if not k.startswith('ARTHA')}
    assert "[('127.0.0.1', 8741)]" in subprocess.run([sys.executable, '-c', code], cwd=ROOT, env=env, capture_output=True, text=True, timeout=60).stdout
