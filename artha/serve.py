from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
import json, os, re
from urllib.parse import parse_qs, urlsplit
from . import company
from . import hosted
from . import industry
from . import nse
from . import research
from .audit import WEB, CACHE, snapshot, records, registry

HOST=hosted.SITE or '127.0.0.1:8741'
ORIGIN=('https://' if hosted.ON else 'http://')+HOST
# The hosted site is the company page and what it needs. The older study and its import tools stay on your own computer.
PUBLIC=re.compile(r'/company(/(data|search|industry|collect|peers|workbook))?|/(capital|dcf|comparables|parts|residual|summary|company|motion)\.js|/motion\.css')
lock=Lock()

class Handler(BaseHTTPRequestHandler):
    server_version,sys_version='Artha',''
    timeout=60 if hosted.ON else None  # a visitor who never finishes a request does not hold a place

    def end_headers(self):
        if hosted.ON:
            for k,v in {'X-Content-Type-Options':'nosniff','Referrer-Policy':'same-origin','X-Robots-Tag':'noindex','Strict-Transport-Security':'max-age=31536000',
                'Content-Security-Policy':"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"}.items(): self.send_header(k,v)
        super().end_headers()

    def go(self,to,cookie=None):
        self.send_response(303)
        self.send_header('Location',to)
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length','0')
        if cookie: self.send_header('Set-Cookie',cookie)
        self.end_headers()

    def door(self):
        """On the hosted site: True when this request was answered here, because it is not logged in or asks for something kept off the web."""
        path=urlsplit(self.path).path
        if path=='/health' and self.command=='GET': self.send(b'ok','text/plain'); return True
        if self.headers.get('Host','').lower()!=HOST: self.send_error(403); return True
        if path=='/login': self.login(); return True
        if not hosted.known(self.headers.get('Cookie')):
            if self.command=='GET' and path in ('/','/company'): self.go('/login')
            else: self.send_error(401)
            return True
        if path=='/logout' and self.command=='POST' and self.headers.get('Origin')==ORIGIN: self.go('/login',hosted.logout()); return True
        if path=='/': self.go('/company'); return True
        if not PUBLIC.fullmatch(path): self.send_error(404); return True
        return False

    def login(self):
        page=lambda text='',status=200: self.send((WEB/'login.html').read_bytes().replace(b'<!--message-->',f'<p class="bad" role="alert">{text}</p>'.encode() if text else b''),'text/html',status)
        if self.command=='GET': return self.go('/company') if hosted.known(self.headers.get('Cookie')) else page()
        size=self.headers.get('Content-Length','')
        if not size.isdigit() or int(size)>2000: return self.send_error(413)
        body=self.rfile.read(int(size))
        if self.headers.get('Origin') not in (ORIGIN,None): return self.send_error(403)
        if hosted.blocked(): return page('Too many wrong passwords. Try again in 15 minutes.',429)
        cookie=hosted.login(parse_qs(body.decode('utf8','replace')).get('password',[''])[0])
        return self.go('/company',cookie) if cookie else page('That password is not right.',401)
    def send(self,body,mime='application/json',status=200):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if hosted.ON:
            if self.door(): return
        elif self.headers.get('Host')!=HOST: return self.send_error(403)
        if self.path=='/valuation.js': return self.send((WEB/'valuation.js').read_bytes(),'application/javascript')
        if self.path=='/nse.js': return self.send((WEB/'nse.js').read_bytes(),'application/javascript')
        if match:=re.fullmatch(r'/nse(?:\?doc=(\d{1,9}))?',self.path):
            return self.send(json.dumps(nse.payload(int(match[1] or 0)),allow_nan=False).encode())
        if self.path=='/research': return self.send(json.dumps(research.payload(),allow_nan=False).encode())
        url=urlsplit(self.path)
        if url.path in ('/company','/company/data','/company/search','/company/industry'): return self.company_get(url)
        if self.path=='/comparables.js': return self.send((WEB/'comparables.js').read_bytes(),'application/javascript')
        if self.path=='/summary.js': return self.send((WEB/'summary.js').read_bytes(),'application/javascript')
        if self.path=='/residual.js': return self.send((WEB/'residual.js').read_bytes(),'application/javascript')
        if self.path=='/parts.js': return self.send((WEB/'parts.js').read_bytes(),'application/javascript')
        if self.path=='/dcf.js': return self.send((WEB/'dcf.js').read_bytes(),'application/javascript')
        if self.path=='/capital.js': return self.send((WEB/'capital.js').read_bytes(),'application/javascript')
        if self.path=='/company.js': return self.send((WEB/'company.js').read_bytes(),'application/javascript')
        if self.path=='/motion.js': return self.send((WEB/'motion.js').read_bytes(),'application/javascript')
        if self.path=='/motion.css': return self.send((WEB/'motion.css').read_bytes(),'text/css')
        if self.path=='/': return self.send((WEB/'market.html').read_bytes(),'text/html')
        if self.path=='/audit-view': return self.send((WEB/'index.html').read_bytes(),'text/html')
        if self.path=='/audit':
            report=json.loads((CACHE/'audit.json').read_text(encoding='utf8'))
            report['sources']=records(registry())
            return self.send(json.dumps(report).encode())
        self.send_error(404)

    def company_get(self,url):
        query={k:v[0] for k,v in parse_qs(url.query).items()}
        if url.path=='/company':
            page=(WEB/'company.html').read_bytes()
            if hosted.ON: page=page.replace(b'<a class="nav" href="/">Persistent study</a>',b'<form class="nav" method="post" action="/logout"><button>Log out</button></form>')
            return self.send(page,'text/html')
        try:
            if url.path=='/company/search': return self.send(json.dumps(company.search(query.get('q','')[:60])).encode())
            symbol=query.get('symbol','').upper()
            if not company.SYMBOL.fullmatch(symbol): return self.send_error(400)
            if url.path=='/company/industry': return self.send(json.dumps(company.averages(symbol,query.get('choice','')[:60]),allow_nan=False).encode())
            if query.get('status'): return self.send(json.dumps(company.status(symbol)).encode())
            self.send(json.dumps(company.payload(symbol),allow_nan=False).encode())
        except company.CompanyError as exc: self.send(json.dumps({'error':str(exc)}).encode(),status=400)

    def company_post(self):
        size=self.headers.get('Content-Length','')
        if not size.isdigit() or int(size)>(100000 if self.path=='/company/workbook' else 2000): return self.send_error(413)
        try:
            body=json.loads(self.rfile.read(int(size)))
            symbol=str(body.get('symbol','')).upper()
            if self.path=='/company/workbook': return self.workbook(symbol,body)
            if self.path=='/company/collect':
                company.company(symbol)  # an unknown ticker is refused before it counts towards the day's limit
                if hosted.ON and (why:=hosted.allowed(company.age(symbol),body.get('again') is True)):
                    if why=='full' and company.age(symbol) is None: raise company.CompanyError('The site has reached its limit of new collections for today. Companies already collected still open.')
                else: company.start(symbol)
            else: company.change_peers(symbol,str(body.get('peer','')).upper(),body.get('add') is True)
            self.send(b'{}')
        except company.CompanyError as exc: self.send(json.dumps({'error':str(exc)}).encode(),status=400)
        except (ValueError,AttributeError): self.send_error(400)

    def workbook(self,symbol,state):
        if not company.SYMBOL.fullmatch(symbol): return self.send_error(400)
        try: from . import workbook  # only this needs xlsxwriter, so the rest of the site runs without it
        except ImportError: raise company.CompanyError('Excel files need one more package. Run "pip install -r requirements.txt" in the project folder, then start the site again.') from None
        try: name,body=workbook.export(symbol,state)
        except company.CompanyError: raise
        except Exception as exc:
            print('Workbook for',symbol,'failed:',repr(exc),flush=True)
            raise company.CompanyError('The Excel file could not be made for this company.') from None
        self.send_response(200)
        self.send_header('Content-Type','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        self.send_header('Content-Disposition',f'attachment; filename="{name}"')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if hosted.ON and self.door(): return
        if self.path not in ('/refresh','/yahoo','/nse/import','/nse/fetch','/company/collect','/company/peers','/company/workbook') or self.headers.get('Origin')!=ORIGIN or self.headers.get('X-Artha')!='1':
            return self.send_error(403)
        if self.path.startswith('/company/'): return self.company_post()
        if not lock.acquire(False): return self.send_error(409)
        try:
            if self.path.startswith('/nse/'): return self.nse_import()
            if self.path=='/yahoo': return self.send(json.dumps(research.refresh()).encode())
            snapshot()
            self.send(b'{}')
        except Exception:
            self.send_error(500)
        finally:
            lock.release()

    def nse_import(self):
        size=self.headers.get('Content-Length','')
        if not size.isdigit() or int(size)>nse.MAX_BYTES: return self.send_error(413)
        body=self.rfile.read(int(size))
        try:
            if self.path=='/nse/fetch':
                url=body.decode('utf8','replace')
                result=nse.store(nse.download(url),url,'download')
            else: result=nse.store(body)
            self.send(json.dumps(result).encode())
        except nse.FilingError as exc:
            self.send(json.dumps({'error':str(exc)}).encode(),status=400)

def main():
    if hosted.ON:
        try: hosted.prepare(CACHE)
        except hosted.SettingsError as exc: raise SystemExit(f'The site did not start. {exc}')
    elif os.getenv('ARTHA_PASSWORD'): raise SystemExit('The site did not start. ARTHA_PASSWORD is set but ARTHA_SITE is not, so nobody would be asked for it.')
    elif not (CACHE/'audit.json').exists(): snapshot()
    industry.start()  # shared by every company, so it can be ready before the first search
    print(ORIGIN,flush=True)
    ThreadingHTTPServer(('0.0.0.0',int(os.getenv('PORT','8080'))) if hosted.ON else ('127.0.0.1',8741),Handler).serve_forever()

