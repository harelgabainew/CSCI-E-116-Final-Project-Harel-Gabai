"""Causal predictors and separately constructed future labels."""
import numpy as np
import pandas as pd

def calendar(s):
    if not isinstance(s.index,pd.PeriodIndex):
        raise TypeError('Monthly PeriodIndex required')
    if s.index.has_duplicates:
        raise ValueError('Duplicate calendar months')
    return s.reindex(pd.period_range(s.index.min(),s.index.max(),freq='M',name='month'))

def transform(s,code):
    s=calendar(s).astype(float)
    if code==1: out=s.copy()
    elif code==2: out=s.diff()
    elif code==3: out=s.diff().diff()
    elif code in (4,5,6):
        out=np.log(s.where(s>0))
        for _ in range(code-4): out=out.diff()
    elif code==7: out=(s/s.shift(1).replace(0,np.nan)-1).diff()
    else: raise ValueError(f'Unknown code {code}')
    return out.replace([np.inf,-np.inf],np.nan)

def predictors(raw,catalog):
    return pd.DataFrame({r.series_id:transform(raw[r.series_id],r.tcode) for r in catalog.itertuples()})

def history(level,target,lags=6):
    level=calendar(level)
    r=level.diff() if target=='UNRATE' else 100*np.log(level.where(level>0)).diff()
    return pd.DataFrame({f'r_lag_{j}':r.shift(j) for j in range(lags)})

def labels(level,target,h):
    level=calendar(level)
    future=level.reindex(level.index+h).to_numpy()
    with np.errstate(divide='ignore',invalid='ignore'):
        values=future-level.to_numpy() if target=='UNRATE' else 100*np.log(future/level.where(level>0).to_numpy())
    values=np.where(np.isfinite(values),values,np.nan)
    return pd.Series(values,index=level.index,name='actual')

def endpoint(level,change,target):
    return level+change if target=='UNRATE' else level*np.exp(change/100)
