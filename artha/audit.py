from pathlib import Path
from datetime import datetime
from io import StringIO
import json, os, re
import pandas as pd
import numpy as np
import requests

ROOT = Path(__file__).resolve().parent.parent
DATA, WEB, DOCS = ROOT/'data', ROOT/'web', ROOT/'docs'
ISIN = 'INE262H01021'
SYMBOL = 'PERSISTENT.NS'
PRESS = 'https://www.persistent.com/media/press-releases/q4-fy26-results/'
CACHE = Path(os.getenv('ARTHA_DATA') or ROOT/'.local')
CACHE.mkdir(parents=True, exist_ok=True)
TOKEN = 'UPSTOX_ANALYTICS_TOKEN'
FIELDS = ['provider','dataset','symbol','isin','period_type','period_start','period_end',
          'metric','original_label','raw_value','unit','value','currency','basis',
          'release_date','retrieved','source','method','notes','timestamp','timezone','vintage']
SCALES = {'INR million':1e6,'INR crore':1e7,'INR':1,'INR/share':1,
          'shares':1,'percent':1,'points':1,'ratio':1,'unmapped':None}
def now():
    return datetime.now().astimezone().isoformat(timespec='seconds')

def registry():
    rows = []
    for line in (DOCS/'01_DATA_SOURCES.md').read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('## '):
            section = line[3:]
        if line.startswith('| Issuer'):
            line = line.replace('Issuer investor relations pages','[Persistent IR]('+PRESS+')')
        for name,url in re.findall(r'\[([^]]+)\]\((https?://[^)]+)\)',line):
            kind = {'2':'Review','3':'Manual','4':'Review','5':'Deferred','6':'Policy'}[section[0]]
            if name in ['Yahoo Finance','yfinance','Upstox Fundamentals','Upstox historical candles','Persistent IR','World Bank Open Data']:
                kind='Adapter'
            elif name in ['Zerodha Kite','DhanHQ','support pricing']: kind='Paid'
            elif name in ['Screener.in','Moneycontrol','Tickertape','NSE all reports']: kind='Manual'
            elif name in ['Angel One SmartAPI','Upstox Analytics Token']: kind='Account'
            elif not line.startswith('|') and kind not in ['Policy','Paid']: kind='Reference'
            cells=[x.strip() for x in line.strip('|').split('|')]
            terms=next((u for host,u in [('upstox.com','https://upstox.com/developer/api-documentation/api-usage-policy/'),('yahoo.com','https://github.com/ranaroussi/yfinance/blob/main/README.md'),('nseindia.','https://www.nseindia.in/static/market-data/nse-data-policy')] if host in url),None)
            rows.append(dict(source_id=name,url=url,section=section,route=kind,
                 purpose=re.sub(r'\[([^]]+)\]\([^)]+\)',r'\1',cells[2 if len(cells)==4 else 1] if len(cells)>1 else line),
                 access=cells[1] if len(cells)==4 else 'Review',terms=terms,quota=None,
                 verified=None,attribution=None,storage='Review',public_display='Blocked',export='Blocked'))
    return pd.DataFrame(rows)

def obs(date,label,value,unit,source,metric=None,basis='Unknown',symbol=SYMBOL,notes='',**extra):
    return dict(symbol=symbol,isin=ISIN if symbol==SYMBOL else None,period_end=date,
                original_label=label,metric=metric or label,raw_value=value,unit=unit,
                source=source,basis=basis,notes=notes,**extra)

def normalize(rows,provider,dataset,freq,method='API'):
    if not rows: raise ValueError('Empty response')
    d=pd.DataFrame(rows).assign(provider=provider,dataset=dataset,period_type=freq,method=method)
    d['retrieved']='2026-12-22' if method in ('Manual','Snapshot') else now()
    d['period_end']=pd.to_datetime(d.period_end,errors='raise').dt.strftime('%Y-%m-%d')
    if d[['metric','period_end']].isna().any().any() or d.duplicated(['symbol','period_end','metric']).any():
        raise ValueError('Missing or duplicate key')
    if not d.unit.isin(SCALES).all(): raise ValueError('Unknown scale')
    d['raw_value']=pd.to_numeric(d.raw_value,errors='raise').astype('Float64')
    if not np.isfinite(d.raw_value.dropna()).all() or d.raw_value.isna().all():
        raise ValueError('Invalid numeric data')
    d['value']=(d.raw_value*d.unit.map(SCALES).astype('Float64')).round(8)
    d.loc[d.unit.str.startswith('INR'),'currency']='INR'
    return d.reindex(columns=FIELDS).astype({k:'Float64' if k in ('raw_value','value') else 'string' for k in FIELDS})

def filings():
    rows=[]
    for y,r in pd.read_csv(DATA/'filings.csv',index_col=0).iterrows():
        if not (np.isclose(r.iloc[0]+r.iloc[1],r.iloc[2],rtol=0,atol=.011)
                and np.isclose(r.iloc[5]-r.iloc[6],r.iloc[7],rtol=0,atol=.011)):
            raise ValueError('Filing identity mismatch')
        for k,v in r.iloc[:-1].items():
            original=k
            if y<=2022:
                original={'Revenue from operations':'Revenue from operations (net)','Net profit for the year':'Net profit for the period','Total tax expense':'Tax expense'}.get(k,k)
            elif y<=2024: original=k.replace('amortisation','amortization')
            rows.append(obs(f'{y}-03-31',original,v,'INR million','https://www.persistent.com/wp-content/uploads/'+r.source,
                            k,'Consolidated',period_start=f'{y-1}-04-01',notes='Audited • comparative columns retained'))
    return rows

def get(url,**kwargs):
    r=requests.get(url,timeout=(5,15),**kwargs)
    r.raise_for_status()
    return r

def highlights(html):
    labels={'Revenue':'Revenue from operations','PAT':'Net profit for the year','PBT':'Profit before tax','EBIT':'EBIT'}
    for t in pd.read_html(StringIO(html),header=0):
        if list(t.columns[1:3])!=['FY25','FY26']: continue
        t=t.set_index(t.columns[0])
        t.index=t.index.str.strip()
        return [obs('20'+fy[2:]+'-03-31',k+' (INR Million)',t.at[k+' (INR Million)',fy],
                    'INR million',PRESS,m,'Consolidated',notes='Rounded to 0.1 million')
                for k,m in labels.items() for fy in ['FY25','FY26']]
    raise ValueError('FY columns changed')

def bank(code,unit):
    url=f'https://api.worldbank.org/v2/country/IND/indicator/{code}?format=json&per_page=150'
    meta,items=get(url).json()
    return [obs(x['date']+'-12-31',x['indicator']['value'],x['value'],unit,url,symbol='IND',
                notes='Year label only',vintage=meta.get('lastupdated')) for x in items if x['countryiso3code']=='IND']

def market(t,symbol):
    d=t.history(period='5y',auto_adjust=False,actions=True,raise_errors=True,timeout=10)
    if not {'Open','High','Low','Close','Volume','Adj Close'}<=set(d): raise ValueError('Missing market fields')
    rows=[]
    for stamp,r in d.iterrows():
        local=stamp.tz_convert('Asia/Kolkata')
        for k in ['Open','High','Low','Close','Adj Close','Volume','Dividends','Stock Splits']:
            if k not in r or (k in ['Dividends','Stock Splits'] and r[k]==0): continue
            unit={'Volume':'shares','Stock Splits':'ratio'}.get(k,'points' if symbol=='^NSEI' else 'INR/share')
            rows.append(obs(local.date(),k,r[k],unit,'https://finance.yahoo.com/quote/'+symbol+'/history/',symbol=symbol,
                       timestamp=local.isoformat(),timezone='Asia/Kolkata',notes='auto_adjust=False • Adj Close separate • vendor split basis'))
    return rows

MAP={'Total Revenue':'Revenue from operations','Net Income':'Net profit for the year',
     'Pretax Income':'Profit before tax','Tax Provision':'Total tax expense',
     'Revenue':'Revenue from operations','Net Profit':'Net profit for the year'}
MONEY=set(MAP)|{'Total Assets','Operating Income','Operating Cash Flow','Capital Expenditure',
 'Total Debt','Free Cash Flow','Cash And Cash Equivalents','Interest Expense','Total Liabilities Net Minority Interest'}
def yahoo_statement(d):
    rows=[]
    for k,r in d.iterrows():
        unit='INR' if k in MONEY else 'shares' if k.endswith('Shares Number') else 'INR/share' if k in ('Basic EPS','Diluted EPS') else 'unmapped'
        for date,v in r.items():
            rows.append(obs(date,k,v,unit,'https://finance.yahoo.com/quote/PERSISTENT.NS/financials/',MAP.get(k),
                        notes='Provisional INR mapping • consolidation unconfirmed • check cash flow duration'))
    return rows

def up(url):
    return get(url,headers={'Authorization':'Bearer '+os.environ[TOKEN]},allow_redirects=False).json()['data']

def statement(d,freq,url):
    if (d['type'],d['time_period'],d['units_in'])!=('consolidated',freq,'crore'):
        raise ValueError('Unexpected basis, frequency or unit')
    rows=[]
    for line in d['full_statement']:
        k=line['particular']
        unit='unmapped' if re.search('eps|per share|%|ratio|number|margin',k,re.I) else 'INR crore'
        for item in line['history']:
            date=pd.to_datetime(item['period'],format='%b %Y')+pd.offsets.MonthEnd(0)
            rows.append(obs(date,k,item['value'],unit,url,MAP.get(k),'Consolidated',notes='Month end inferred • monetary scale provisional'))
    return rows

def candles(url):
    rows=[]
    for stamp,*values in up(url)['candles']:
        date=pd.Timestamp(stamp).tz_convert('Asia/Kolkata')
        if len(values)<5: raise ValueError('Short candle')
        for k,v in zip(['Open','High','Low','Close','Volume'],values):
            rows.append(obs(date.date(),k,v,'shares' if k=='Volume' else 'INR/share',url,
                        notes='Adjustment unknown',timestamp=date.isoformat(),timezone='Asia/Kolkata'))
    return rows

def reference(freq):
    labels={'Revenue':'Revenue from operations','PBT':'Profit before tax','PAT':'Net profit for the year'}
    d=pd.read_csv(DATA/'release_snapshot.csv')
    return [obs(r.period_end,r.metric+' (INR Million)',r.million,'INR million',r.source,
                labels.get(r.metric,r.metric),'Consolidated',notes='Web table snapshot, rounded to 0.1 million')
            for r in d.itertuples() if r.frequency==freq]

def run(live=True):
    frames=[]
    log=[]
    def attempt(provider,dataset,freq,fn,method='API',skip=None):
        row=dict(provider=provider,dataset=dataset,frequency=freq,status='Skipped',rows=0,fields=0,
                 periods=0,first=None,last=None,missing=None,unmapped=None,detail=skip or '')
        log.append(row)
        if skip: return
        try:
            d=normalize(fn(),provider,dataset,freq,method)
            row.update(status=method if method in ('Manual','Snapshot') else 'Loaded',rows=len(d),
                     fields=d.metric.nunique(),periods=d.period_end.nunique(),first=d.period_end.min(),
                     last=d.period_end.max(),missing=int(d.raw_value.isna().sum()),unmapped=int(d.unit.eq('unmapped').sum()),
                     detail='Local transcription' if method=='Manual' else 'Web table extract' if method=='Snapshot' else 'Schema passed')
            frames.append(d)
        except Exception as e:
            detail=type(e).__name__
            if isinstance(e,requests.HTTPError): detail='HTTP '+str(e.response.status_code)
            elif 'connect' in str(e).lower(): detail='Connection failed'
            elif type(e)==ValueError and str(e) in ['Empty response','Missing or duplicate key','Unknown scale','Invalid numeric data','Filing identity mismatch','FY columns changed','Missing market fields','Unexpected basis, frequency or unit']: detail=str(e)
            row.update(status='Failed',detail=detail)
    attempt('Persistent','Audited income','Annual',filings,'Manual')
    for period in ['Annual','Quarterly']:
        attempt('Persistent','Release '+period.lower(),period,lambda:reference(period),'Snapshot')
    if live:
        attempt('Persistent','Web highlights','Annual',lambda:highlights(get(PRESS).text),'HTML')
        try:
            import yfinance as yf
            yf.set_tz_cache_location(str(CACHE/'yf'))
            ticker=yf.Ticker(SYMBOL)
            err=None
        except Exception as e:
            err=type(e).__name__
        attempt('yfinance','PERSISTENT prices','Daily',lambda:market(ticker,SYMBOL),skip=err)
        attempt('yfinance','Nifty 50','Daily',lambda:market(yf.Ticker('^NSEI'),'^NSEI'),skip=err)
        for freq,prefix in [('Annual',''),('Quarterly','quarterly_')]:
            for name,prop in [('Income','income_stmt'),('Balance sheet','balance_sheet'),('Cash flow','cashflow')]:
                attempt('yfinance',name,freq,lambda:yahoo_statement(getattr(ticker,prefix+prop)),skip=err)
        skip=None if os.getenv(TOKEN) else 'Token required'
        end=pd.Timestamp.now(tz='Asia/Kolkata').date()
        start=end-pd.DateOffset(years=5)+pd.Timedelta(days=1)
        url=f'https://api.upstox.com/v3/historical-candle/NSE_EQ%7C{ISIN}/days/1/{end}/{start.date()}'
        attempt('Upstox','PERSISTENT prices','Daily',lambda:candles(url),skip=skip)
        for name,path in [('Income','income-statement'),('Balance sheet','balance-sheet'),('Cash flow','cash-flow')]:
            for freq in (['yearly','quarterly'] if name=='Income' else ['yearly']):
                url=f'https://api.upstox.com/v2/fundamentals/{ISIN}/{path}?type=consolidated&fs=true'
                if name=='Income': url+='&time_period='+freq
                attempt('Upstox',name,'Annual' if freq=='yearly' else 'Quarterly',lambda:statement(up(url),freq,url),skip=skip)
        attempt('World Bank','India GDP','Annual',lambda:bank('NY.GDP.MKTP.CN','INR'))
        attempt('World Bank','India inflation','Annual',lambda:bank('FP.CPI.TOTL.ZG','percent'))
    data=pd.concat(frames,ignore_index=True) if frames else pd.DataFrame(columns=FIELDS)
    return data,pd.DataFrame(log)

def reconcile(data):
    annual=data[data.period_type=='Annual']
    keys=['period_end','metric']
    ref=annual[annual.dataset=='Audited income'][keys+['value']]
    test=annual[annual.dataset!='Audited income'].merge(ref,on=keys,suffixes=('','_filing'))
    test['delta_INR']=test.value-test.value_filing
    test['result']=np.where(test.delta_INR.isna(),'Missing',
        np.where(test.delta_INR.abs().le(55000).fillna(False),'Within rounding','Review'))
    return test[['provider','dataset',*keys,'basis','value','value_filing','delta_INR','result']]

def records(d):
    return json.loads(d.to_json(orient='records',double_precision=12))

def snapshot():
    data,log=run()
    report=dict(asof=now(),data=records(data),log=records(log),checks=records(reconcile(data)))
    tmp=CACHE/'audit.tmp'
    tmp.write_text(json.dumps(report,allow_nan=False),encoding='utf8')
    tmp.replace(CACHE/'audit.json')
    return report

if __name__=='__main__':
    print(pd.DataFrame(snapshot()['log']).to_string(index=False))

