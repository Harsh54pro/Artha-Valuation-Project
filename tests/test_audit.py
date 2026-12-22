import pytest
import pandas as pd
from artha import audit as a

def test_source_coverage():
    links=a.re.findall(r'\]\((https?://[^)]+)\)',(a.DOCS/'01_DATA_SOURCES.md').read_text(encoding='utf8'))
    assert sorted(links+[a.PRESS])==sorted(a.registry().url)

def test_filing_checks():
    d,log=a.run(False)
    assert list(log.rows)==[48,8,12]
    assert d.value.dtype=='Float64'
    assert d.value.iloc[0]==147484490000
    c=a.reconcile(d)
    assert len(c)==6 and c.result.eq('Within rounding').all()
    d.loc[d.dataset=='Release annual','value']+=1000000
    assert a.reconcile(d).result.eq('Review').all()

@pytest.mark.parametrize('value',[float('inf'),'bad',None])
def test_invalid(value):
    with pytest.raises(ValueError):
        a.normalize([a.obs('2020-01-01','v',value,'INR','fixture')],'test','data','Annual')

def test_duplicate():
    with pytest.raises(ValueError):
        a.normalize(a.reference('Annual')*2,'test','data','Annual')

def test_nullable():
    rows=[a.obs('2020-01-01',str(i),x,'INR','fixture') for i,x in enumerate([None,0,1])]
    d=a.normalize(rows,'test','data','Annual')
    assert pd.isna(d.value[0]) and d.value[1]==0

def test_upstox_fixture():
    d=dict(type='consolidated',time_period='yearly',units_in='crore',
           full_statement=[dict(particular='Revenue',history=[dict(period='Mar 2025',value=2)])])
    r=a.normalize(a.statement(d,'yearly','fixture'),'test','income','Annual')
    assert r.value[0]==20000000 and r.period_end[0]=='2025-03-31'
    with pytest.raises(ValueError): a.statement(d,'quarterly','fixture')

def test_html_fixture():
    t=pd.DataFrame([[x+' (INR Million)',1,2] for x in ('Revenue','PBT','PAT','EBIT')],columns=['Item','FY25','FY26'])
    assert len(a.highlights(t.to_html(index=False)))==8
    with pytest.raises(ValueError): a.highlights(t.rename(columns={'FY26':'FY27'}).to_html(index=False))

def test_yahoo_fixture():
    t=pd.DataFrame({'2025-03-31':[2,3]},index=['Total Revenue','Unrecognized'])
    d=a.normalize(a.yahoo_statement(t),'test','income','Annual')
    assert d.value[0]==2 and pd.isna(d.value[1]) and d.raw_value[1]==3

def test_failure_isolation(monkeypatch):
    def fail(): raise TimeoutError()
    monkeypatch.setattr(a,'filings',fail)
    d,l=a.run(False)
    assert len(d)==20 and l.status.iloc[0]=='Failed'

