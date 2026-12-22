"""The site as a browser meets it: pages open, only this computer's own address is answered, and an Excel file downloads."""
import http.client, json, shutil, subprocess, threading
from http.server import ThreadingHTTPServer
from pathlib import Path
import pytest
from artha import capital, company, industry, serve
from demo import made_up

HERE = Path(__file__).parent


@pytest.fixture
def ask(monkeypatch):
    made = made_up.saved()
    monkeypatch.setattr(industry, 'load', lambda: made['industry'])
    monkeypatch.setattr(capital, 'load', lambda: made['capital'])
    monkeypatch.setattr(company, 'company', lambda s: dict(symbol=s, name='Made up', isin='X', industry='X'))
    monkeypatch.setattr(company, 'payload', lambda s: dict(symbol=s, data=made['companies'].get(s), job=dict(running=False, text='')))
    server = ThreadingHTTPServer(('127.0.0.1', 0), serve.Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    def send(path, method='GET', body=None, **head):
        c = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=20)
        c.request(method, path, body, {'Host': serve.HOST, **head}); r = c.getresponse(); out = r.read(); c.close()
        return r.status, dict(r.getheaders()), out
    yield send
    server.shutdown(); server.server_close()


def test_pages_open_and_other_addresses_are_refused(ask):
    for path in ('/', '/company', '/company.js', '/motion.css'): assert ask(path)[0] == 200, path
    assert ask('/company', Host='evil.example')[0] == 403
    assert ask('/company/collect', 'POST', '{"symbol":"EXAMPLE"}', Origin='http://evil.example', **{'X-Artha': '1'})[0] == 403


@pytest.mark.skipif(not shutil.which('node'), reason='Node is not installed')
def test_excel_file_downloads(ask):
    asked = json.dumps([dict(symbol='EXAMPLE', data=made_up.company('EXAMPLE'), picks={})])
    state = subprocess.run(['node', str(HERE/'test_state.js')], input=asked, capture_output=True, text=True, encoding='utf8', check=True).stdout
    status, head, body = ask('/company/workbook', 'POST', json.dumps(json.loads(state)[0]), Origin='http://'+serve.HOST, **{'X-Artha': '1'})
    assert status == 200 and body[:2] == b'PK' and '.xlsx' in head['Content-Disposition'], body[:200]
