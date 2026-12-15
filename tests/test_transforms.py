import numpy as np
import pandas as pd
import pytest
from macrosignal.transforms import transform,history,labels,endpoint

@pytest.mark.parametrize('code,expected',[(1,[1,2,4,8]),(2,[np.nan,1,2,4]),(3,[np.nan,np.nan,1,2]),(4,np.log([1,2,4,8])),(5,[np.nan,np.log(2),np.log(2),np.log(2)]),(6,[np.nan,np.nan,0,0]),(7,[np.nan,np.nan,0,0])])
def test_codes(code,expected):
    s=pd.Series([1,2,4,8],index=pd.period_range('2000-01',periods=4,freq='M'))
    np.testing.assert_allclose(transform(s,code),expected,atol=1e-14,equal_nan=True)

def test_gaps_domains_and_append():
    s=pd.Series([1,4],index=pd.PeriodIndex(['2000-01','2000-03'],freq='M'))
    assert transform(s,2).isna().all()
    assert labels(s,'UNRATE',1).isna().all()
    s=pd.Series([1,0,-1,4],index=pd.period_range('2000-01',periods=4,freq='M'))
    assert transform(s,4).iloc[1:3].isna().all()
    assert transform(s,7).iloc[2:].isna().all()
    long=pd.Series(np.exp(np.arange(30)/100),index=pd.period_range('2000-01',periods=30,freq='M'))
    for c in range(1,8): np.testing.assert_allclose(transform(long[:20],c),transform(long,c)[:20],equal_nan=True)
    pd.testing.assert_frame_equal(history(long[:20],'INDPRO'),history(long,'INDPRO')[:20])

@pytest.mark.parametrize('h',[1,12])
def test_labels_and_inverse(h):
    s=pd.Series(100*np.exp(np.arange(30)/100),index=pd.period_range('2000-01',periods=30,freq='M'))
    assert labels(s,'INDPRO',h).iloc[0]==pytest.approx(h)
    assert endpoint(s.iloc[0],h,'INDPRO')==pytest.approx(s.loc[s.index[0]+h])
    u=pd.Series(np.arange(30)/10+4,index=s.index)
    assert labels(u,'UNRATE',h).iloc[0]==pytest.approx(h/10)
    assert endpoint(4,h/10,'UNRATE')==pytest.approx(u.iloc[h])
