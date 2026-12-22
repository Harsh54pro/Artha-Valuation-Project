from types import SimpleNamespace
import pandas as pd
import pytest
from artha import research as r

def test_corrected_filing():
    d,_=r.run(False)
    p=d[d.dataset=='Audited income'].pivot(index='period_end',columns='metric',values='raw_value')
    assert p.loc['2021-03-31','Profit before tax']==6094.43
    assert p.loc['2022-03-31','Net profit for the year']==6903.86
    assert p.loc['2021-03-31','Net profit for the year']==4506.77
    assert p.loc['2022-03-31','Finance costs']==118.35

def test_issuer():
    d=r.issuer()
    assert d.shape==(6,13)
    assert (d['Capex outflow']>0).all()
    assert d.at[2024,'Operations']==12213070000
    assert d.at[2026,'Assets']==113765440000

def test_live_errors():
    out=r.refresh(SimpleNamespace(info={'beta':0.5},growth_estimates=pd.DataFrame()))['requests']
    assert out['Company & quote']['status']=='Loaded'
    assert out['Growth forecasts']['status']=='No data'
    assert out['Shares']['status']=='AttributeError'
    assert len(out)==24

def test_rate_limit():
    def rate(): raise RuntimeError('HTTP 429')
    out=r.refresh(SimpleNamespace(get_shares_full=rate))['requests']
    assert out['Shares']['status']=='Rate limited'
    assert out['News']['status'].startswith('Skipped')

@pytest.mark.skipif(not (r.CACHE/'market.json').exists(),reason='Private local extracts absent')
def test_snapshot():
    f=r.web_frames()
    assert len(f)==19 and len(f['prices'])==17
    assert f['prices'].Session.is_monotonic_decreasing
    assert f['prices']['Adj. close'].isna().sum()==1
    assert f['cf'].at['FCF / operating cash flow','FY2026']==.91
    assert f['inc'].at['Revenue','FY2026']==147484490000
    assert f['votes'].iloc[:5,1:].astype(int).sum().tolist()==[34,34,34,36,36,36]
    assert len(r.compare())==32
    assert [x[1] for x in r.compare() if x[-1]]==['FY2024']*5



def test_receivables_detail():
    d=r.issuer()
    assert d.at[2026,'Current receivables']==333438.70*100000
    assert d.at[2025,'Current receivables']==26791690000
    assert pd.isna(d.at[2024,'Unbilled portion'])
    rows=dict((entry[0],entry[1:]) for entry in r.payload()['tables']['assets']['rows'])
    assert rows['Billed portion'][:3]==[2133.189,1847.795,None]
    assert rows['Unbilled portion'][:3]==[1201.198,831.374,None]
