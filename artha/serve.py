from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock
import json, re
from urllib.parse import parse_qs, urlsplit
from . import company
from . import industry
from . import nse
from . import research
from .audit import WEB, CACHE, snapshot, records, registry

HOST='127.0.0.1:8741'
lock=Lock()

class Handler(BaseHTTPRequestHandler):
    def send(self,body,mime='application/json',status=200):
        self.send_response(status)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get('Host')!=HOST: return self.send_error(403)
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
        if url.path=='/company': return self.send((WEB/'company.html').read_bytes(),'text/html')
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
            if self.path=='/company/collect': company.start(symbol)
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
        if self.path not in ('/refresh','/yahoo','/nse/import','/nse/fetch','/company/collect','/company/peers','/company/workbook') or self.headers.get('Origin')!='http://'+HOST or self.headers.get('X-Artha')!='1':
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
    if not (CACHE/'audit.json').exists(): snapshot()
    industry.start()  # shared by every company, so it can be ready before the first search
    print('http://'+HOST,flush=True)
    ThreadingHTTPServer(('127.0.0.1',8741),Handler).serve_forever()

