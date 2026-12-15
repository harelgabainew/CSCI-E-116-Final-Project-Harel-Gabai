import copy
import numpy as np
import pandas as pd
import pytest
from macrosignal.backtest import load_engine,Engine
from macrosignal.transforms import predictors

@pytest.fixture(scope='module')
def engine(): return load_engine()

def rebuilt(e,raw=None,X=None):
    raw=e.raw if raw is None else raw
    return Engine(raw,predictors(raw,e.catalog) if X is None else X,e.catalog,e.eligibility,e.cfg)

def test_future_mutation_and_maturity(engine):
    t=pd.Period('2005-12'); h=12
    a,d,_=engine.fold('INDPRO',h,t)
    raw=engine.raw.copy();raw.loc[raw.index>t]*=317
    b,_,_=rebuilt(engine,raw).fold('INDPRO',h,t)
    np.testing.assert_allclose([r['yhat'] for r in a],[r['yhat'] for r in b],rtol=0,atol=1e-12)
    assert len({r['train_hash'] for r in d})==1
    assert all(pd.Period(r['label_max'])<=t and pd.Period(r['feature_max'])<=t-h for r in d)

def test_preprocessing_cutoff_and_origin(engine):
    t=pd.Period('2005-12');h=12
    a,_,fits=engine.fold('INDPRO',h,t)
    X=engine.X.copy(); X.loc[(X.index>t-h)&(X.index<t)]*=991
    b,_,other=rebuilt(engine,X=X).fold('INDPRO',h,t)
    for g in fits:
        np.testing.assert_array_equal(fits[g].mean,other[g].mean)
        np.testing.assert_array_equal(fits[g].weights,other[g].weights)
    np.testing.assert_allclose([r['yhat'] for r in a],[r['yhat'] for r in b],atol=1e-12)
    X.loc[t,engine.eligibility['eligible']['INDPRO']]+=100
    c,_,_=rebuilt(engine,X=X).fold('INDPRO',h,t)
    assert abs(a[1]['yhat']-c[1]['yhat'])>1e-4

def test_exclusions_sign_and_projection(engine):
    for target in engine.cfg['targets']:
        _,_,fits=engine.fold(target,1,'2000-01')
        for f in fits.values():
            assert target not in f.columns
            assert all(row[np.argmax(abs(row))]>0 for row in f.weights)
            z=(engine.X.loc[['2000-01'],f.columns].to_numpy()-f.mean)/f.std
            np.testing.assert_allclose(np.nan_to_num(z)@f.weights.T,f.project(engine.X.loc[['2000-01']]))
