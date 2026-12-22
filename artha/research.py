"""Separate dated web extracts, issuer statements and optional live yfinance responses."""
import json
import pandas as pd
import numpy as np
from .audit import CACHE,DATA,SYMBOL,now,records,run

GROUPS={
'Company & quote':'info','Earnings dates':'earnings_dates','Calendar':'calendar',
'Price targets':'analyst_price_targets','Recommendations':'recommendations',
'Rating actions':'upgrades_downgrades','EPS forecasts':'earnings_estimate',
'Sales forecasts':'revenue_estimate','EPS history':'earnings_history','EPS trend':'eps_trend',
'EPS revisions':'eps_revisions','Growth forecasts':'growth_estimates','Major owners':'major_holders',
'Institutions':'institutional_holders','Funds':'mutualfund_holders','Insider activity':'insider_transactions',
'Insider purchases':'insider_purchases','Insider roster':'insider_roster_holders',
'Distributions & splits':'actions','Shares':'get_shares_full','News':'news','ESG':'sustainability',
'TTM income':'ttm_income_stmt','TTM cash flow':'ttm_cash_flow'}

def issuer():
    d=pd.read_csv(DATA/'statement_detail.csv',index_col='year')
    portions=['Billed portion','Unbilled portion']
    if list(d.index)!=list(range(2026,2020,-1)) or not np.isfinite(d.drop(columns=portions).values).all():
        raise ValueError('Incomplete filing series')
    split=d.loc[[2026,2025],portions]
    if not np.allclose(split.sum(axis=1,min_count=2),d.loc[split.index,'Current receivables'],atol=.001,rtol=0):
        raise ValueError('Receivable components do not reconcile')
    if not np.allclose(d.Assets,d['Current liabilities']+d['Non-current liabilities']+d.Equity,atol=.011,rtol=0):
        raise ValueError('Unbalanced assets')
    d.columns.name='metric'
    return (d.astype('Float64')*1e6).round(2)

def tables():
    path=CACHE/'market.json'
    data=json.loads(path.read_text(encoding='utf-8-sig')) if path.exists() else {}
    for k,v in data.items():
        if not v['source'].startswith('https://') or any(len(r)!=len(v['cols']) for r in v['rows']):
            raise ValueError('Invalid snapshot '+k)
    return data

def web_frames():
    """Keep vendor tables independent. Only scale financial INR columns to rupees."""
    result={}
    for key,t in tables().items():
        d=pd.DataFrame(t['rows'],columns=t['cols']).convert_dtypes()
        if key in ['inc','bal','cf']:
            d=d.set_index('Item')
            for c in d:
                d[c]=pd.to_numeric(d[c].str.replace(',','',regex=False)).astype('Float64')
            d.loc[d.index!='FCF / operating cash flow']*=1000
        elif key=='prices':
            d['Session']=pd.to_datetime(d.Session,format='%d %b %Y')
            for c in d.columns[1:-1]:
                d[c]=pd.to_numeric(d[c].str.replace(',','',regex=False)).astype('Float64')
            if d.Session.duplicated().any() or not ((d.Low<=d[['Open','Close']].min(axis=1)) &
                 (d.High>=d[['Open','Close']].max(axis=1)) & (d.Volume>=0)).all():
                raise ValueError('Bad price bar')
        d.attrs.update(source=t['source'],as_of=t['date'],retrieved='2026-12-22')
        result[key]=d
    return result

def compare():
    f=web_frames()
    if not {'inc','bal','cf'}<=f.keys(): return []
    detail=issuer()
    income=pd.read_csv(DATA/'filings.csv',index_col='year')
    rows=[]
    for table,field,col,sign in [('inc','Revenue','Revenue from operations',1),
        ('inc','D&A incl. depletion','Depreciation and amortisation expense',-1),
        ('bal','Assets','Assets',1),('bal','Equity','Equity',1),
        ('cf','Operations','Operations',1),('cf','Investing','Investing',1),
        ('cf','Financing','Financing',1),('cf','Calculated capex','Capex outflow',1)]:
        for y in range(2026,2022,-1):
            a=income.at[y,col]*1e6 if table=='inc' else detail.at[y,col]
            b=f[table].at[field,'FY'+str(y)]*sign
            rows.append([field,'FY'+str(y),a/1e7,b/1e7,round((b-a)/1e7,4)])
    return rows

def convert_live(value):
    if isinstance(value,dict):
        value=pd.DataFrame([(k,str(v)) for k,v in value.items()
                  if v is not None and not isinstance(v,dict)],columns=['Field','Value'])
    elif isinstance(value,list):
        value=pd.json_normalize(value)
        value=value[[c for c in value if c.endswith(('title','pubDate','provider.displayName','canonicalUrl.url','link','publisher'))]]
    elif isinstance(value,pd.Series): value=value.to_frame('Value')
    if not isinstance(value,pd.DataFrame) or value.empty or value.isna().all().all():
        raise ValueError('Unavailable')
    value=value.reset_index()
    value.columns=value.columns.map(str)
    return dict(cols=list(value),rows=json.loads(value.to_json(orient='values',date_format='iso')))

def refresh(ticker=None):
    save=ticker is None
    if save:
        import yfinance as yf
        yf.set_tz_cache_location(str(CACHE/'yf'))
        ticker=yf.Ticker(SYMBOL)
    out={'time':now(),'requests':{}}
    limited=False
    for title,prop in GROUPS.items():
        if limited:
            out['requests'][title]={'status':'Skipped after rate limit'}
            continue
        try:
            v=getattr(ticker,prop)
            out['requests'][title]=dict(status='Loaded',**convert_live(v() if callable(v) else v))
        except Exception as exc:
            limited='RateLimit' in type(exc).__name__ or '429' in str(exc)
            out['requests'][title]={'status':'Rate limited' if limited else
                'No data' if isinstance(exc,ValueError) else type(exc).__name__}
    if save:
        tmp=CACHE/'yahoo.tmp'
        tmp.write_text(json.dumps(out,allow_nan=False),encoding='utf8')
        tmp.replace(CACHE/'yahoo.json')
    return out

def payload():
    d=issuer()
    obs,log=run(False)
    home=tables()
    for key,group,title in [('income','Audited income','Income statement'),('quarter','Release quarterly','Quarterly highlights')]:
        frame=obs[obs.dataset==group]
        pivot=frame.pivot(index='metric',columns='period_end',values='value').reindex(index=frame.metric.unique()).sort_index(axis=1,ascending=False)
        pivot=pivot.rename(index={'Net profit for the year':'Net profit','Depreciation and amortisation expense':'Depreciation & amortisation'})
        dates=list(pivot.columns)
        links=[frame[frame.period_end==dt].source.iloc[0] for dt in dates]
        home[key]=dict(title=title,date='Consolidated · INR crore',source=links[0],links=links,
            cols=['Metric']+(['FY'+dt[:4] for dt in dates] if key=='income' else dates),
            rows=json.loads((pivot/1e7).round(3).reset_index().to_json(orient='values')))
    for key,title,sub,pages in [('assets','Balance sheet',d.loc[:,:'Equity'],[12,12,14,14,9,9]),
                                ('cash','Cash flow',d.loc[:,'Operations':],[14,14,16,16,10,10])]:
        links=[u.split('#')[0]+'#page='+str(p) for u,p in zip(home['income']['links'],pages)]
        home[key]=dict(title=title,date='Consolidated · INR crore',source=links[0],links=links,
            cols=home['income']['cols'],rows=json.loads((sub.T/1e7).round(3).reset_index().to_json(orient='values')))
    path=CACHE/'yahoo.json'
    return dict(tables=home,compare=compare(),live=json.loads(path.read_text()) if path.exists() else {'requests':{}})

if __name__=='__main__':
    print({k:v['status'] for k,v in refresh()['requests'].items()})

