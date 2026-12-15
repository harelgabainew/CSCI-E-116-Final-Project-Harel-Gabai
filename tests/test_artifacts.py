import json
import numpy as np
import pandas as pd
from macrosignal.common import ROOT,sha

RUN=ROOT/'artifacts/macrosignal-202611-v1'

def test_frozen_research_and_bundle():
    freeze=json.loads((ROOT/'artifacts/forecast_freeze.json').read_text())
    for path,digest in freeze['code_hashes'].items(): assert sha(ROOT/path)==digest,path
    manifest=json.loads((RUN/'run_manifest.json').read_text())
    assert manifest['git_commit']==freeze['git_commit']
    assert sha(RUN/'forecasts.csv')==manifest['forecasts_sha256']
    assert sha(RUN/'experiment.yaml')==freeze['config_sha256']

def test_matrix_maturity_and_references():
    f=pd.read_csv(RUN/'forecasts.csv');d=pd.read_csv(RUN/'fit_diagnostics.csv')
    assert len(f)==34632 and not f.duplicated(['split','target','horizon','origin','model_id']).any()
    assert f.query("split=='test'").groupby(['target','horizon','model_id']).size().eq(221).all()
    assert f.status.eq('ok').all()
    assert 'actual' not in f and 'error' not in f
    assert d.label_max.le(d.origin).all() and d.feature_max.eq(d.cutoff).all()
    assert d.groupby(['target','horizon','origin']).train_hash.nunique().eq(1).all()
    assert (d['rank']==d.n_parameters).all()
    fits=pd.read_csv(RUN/'factor_fits.csv');w=pd.read_csv(RUN/'factor_weights.csv')
    ids=set(fits.fit_id)
    for refs in f.fit_ids.dropna(): assert set(refs.split(';'))<=ids
    assert not w.duplicated(['fit_id','component','series_id']).any()
    assert set(w.fit_id)==ids
    for target in ['INDPRO','CPIAUCSL','UNRATE']:
        assert not w.loc[w.fit_id.str.startswith(target+'_'),'series_id'].eq(target).any()

def test_independent_metric_parity_and_latest():
    f=pd.read_csv(RUN/'scored_forecasts.csv');m=pd.read_csv(RUN/'metrics.csv')
    assert f.query("split=='latest'").actual.isna().all()
    assert f.query("split=='latest'").error.isna().all()
    assert not m.split.eq('latest').any()
    for r in m.query("period=='all'").itertuples():
        s=f[(f.target==r.target)&(f.horizon==r.horizon)&(f.model_id==r.model_id)&(f.split=='test')]
        ar=f[(f.target==r.target)&(f.horizon==r.horizon)&(f.model_id=='ar')&(f.split=='test')]
        errors=s.actual.to_numpy()-s.yhat.to_numpy()
        rmse=(sum(float(v)**2 for v in errors)/len(errors))**.5
        baseline=(sum(float(v)**2 for v in ar.error)/len(ar))**.5
        np.testing.assert_allclose([r.rmse,r.mae,r.bias,r.skill_pct],[rmse,sum(abs(errors))/len(errors),sum(errors)/len(errors),100*(1-rmse/baseline)],atol=1e-10)
        assert r.n==len(s)==221

def test_real_interval_maturity():
    f=pd.read_csv(RUN/'scored_forecasts.csv');dev=pd.read_csv(ROOT/'artifacts/development-final/scored_forecasts.csv')
    pool=pd.concat([dev,f.query("split=='test'")])
    for date in ['2007-01','2020-03','2026-09']:
        for row in f[(f.origin==date)&(f.model_id=='domain_2')].itertuples():
            p=pool[(pool.target==row.target)&(pool.horizon==row.horizon)&(pool.model_id==row.model_id)&(pool.origin<date)&(pool.endpoint<=date)]
            assert row.calibration_n==len(p)
            lo,hi=np.quantile(p.error,[.1,.9],method='linear')+row.yhat
            np.testing.assert_allclose([row.interval_low,row.interval_high],[lo,hi],atol=1e-10)
