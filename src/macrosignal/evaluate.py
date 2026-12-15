"""Outcome attachment and retrospective scoring of saved forecasts only."""
import json
import numpy as np
import pandas as pd
import yaml
from .common import ROOT,sha,write_json
from .data import read_source
from .transforms import labels,endpoint

KEY=['split','target','horizon','origin','model_id']

def attach(frame,raw):
    f=frame.copy()
    values={(t,h):labels(raw[t],t,h) for t in f.target.unique() for h in f.horizon.unique()}
    f['actual']=[np.nan if r.split=='latest' else values[r.target,r.horizon].loc[r.origin] for r in f.itertuples()]
    f['error']=f.actual-f.yhat
    return f

def intervals(frame,pool,min_n=60,quantiles=(.1,.9)):
    f=frame.copy(); f['interval_low']=np.nan;f['interval_high']=np.nan;f['calibration_n']=0;f['interval_status']='insufficient matured errors'
    for (target,h,model),group in f.groupby(['target','horizon','model_id']):
        past=pool[(pool.target==target)&(pool.horizon==h)&(pool.model_id==model)&pool.error.notna()&(pool.status=='ok')]
        po=past.origin.to_numpy(); pe=past.endpoint.to_numpy(); errors=past.error.to_numpy()
        for row in group.itertuples():
            matured=errors[(po<row.origin)&(pe<=row.origin)]
            f.loc[row.Index,'calibration_n']=len(matured)
            if len(matured)>=min_n and row.status=='ok':
                low,high=np.quantile(matured,quantiles,method='linear')+row.yhat
                f.loc[row.Index,['interval_low','interval_high','interval_status']]=[low,high,'calibrated']
    return f

def metrics(frame,periods):
    f=frame[frame.split!='latest'].copy(); rows=[]
    core=['ar','global3']+[f'domain_{g}' for g in range(1,9)]
    bad=f.loc[f.model_id.isin(core)&((f.status!='ok')|f.actual.isna()),['split','origin']].drop_duplicates()
    for b in bad.itertuples(): f=f[~((f.split==b.split)&(f.origin==b.origin))]
    for split,part in f.groupby('split'):
        for period,(lo,hi) in {'all':('0000-00','9999-12'),**periods}.items():
            p=part[(part.origin>=lo)&(part.origin<=hi)]
            for (t,h),task in p.groupby(['target','horizon']):
                ar=task[task.model_id=='ar'].set_index('origin').error
                for model,m in task.groupby('model_id'):
                    m=m[m.status=='ok'].sort_values('origin')
                    if not len(m): continue
                    e=m.error.to_numpy(); ae=ar.reindex(m.origin).to_numpy()
                    assert np.isfinite(e).all() and np.isfinite(ae).all()
                    rmse=float(np.sqrt(np.mean(e**2))); baseline=float(np.sqrt(np.mean(ae**2)))
                    cal=m[m.interval_status=='calibrated'] if 'interval_status' in m else m.iloc[:0]
                    rows.append(dict(target=t,horizon=int(h),model_id=model,split=split,period=period,n=len(m),start=m.origin.min(),end=m.origin.max(),endpoint_start=m.endpoint.min(),endpoint_end=m.endpoint.max(),unit=m.unit.iloc[0],rmse=rmse,mae=float(np.mean(abs(e))),bias=float(np.mean(e)),baseline_rmse=baseline,skill_pct=100*(1-rmse/baseline) if baseline>0 else np.nan,interval_n=len(cal),interval_coverage=float(((cal.actual>=cal.interval_low)&(cal.actual<=cal.interval_high)).mean()) if len(cal) else np.nan,interval_mean_width=float((cal.interval_high-cal.interval_low).mean()) if len(cal) else np.nan))
    return pd.DataFrame(rows),bad

def evaluate(run_id,development=None):
    out=ROOT/'artifacts'/run_id
    manifest=json.loads((out/'run_manifest.json').read_text());cfg=yaml.safe_load((out/'experiment.yaml').read_text())
    assert sha(out/'forecasts.csv')==manifest['forecasts_sha256']
    raw,_,_=read_source();f=pd.read_csv(out/'forecasts.csv')
    assert not f.duplicated(KEY).any()
    assert all(pd.Period(r.origin)+r.horizon==pd.Period(r.endpoint) for r in f.itertuples())
    np.testing.assert_allclose(f.y_origin,[raw.loc[r.origin,r.target] for r in f.itertuples()])
    scored=attach(f,raw)
    pool=scored[scored.split!='latest']
    if development:
        dev=pd.read_csv(ROOT/'artifacts'/development/'scored_forecasts.csv')
        assert dev.endpoint.max()<cfg['test_start']
        pool=pd.concat([dev,pool],ignore_index=True)
    scored=intervals(scored,pool,cfg.get('interval_min_calibration',60),cfg.get('interval_quantiles',[.1,.9]))
    scored['implied_endpoint']=[endpoint(r.y_origin,r.yhat,r.target) for r in scored.itertuples()]
    scored['impossible_endpoint']=(scored.implied_endpoint<0)|((scored.target=='UNRATE')&(scored.implied_endpoint>100))
    scored.to_csv(out/'scored_forecasts.csv',index=False)
    m,bad=metrics(scored,cfg['periods']);m.to_csv(out/'metrics.csv',index=False)
    bad.to_csv(out/'invalid_origin_exclusions.csv',index=False)
    rolling=[]
    for (t,h,model),group in scored.query("split=='test'").groupby(['target','horizon','model_id']):
        group=group.sort_values('origin'); ar=scored.query("split=='test' and model_id=='ar' and target==@t and horizon==@h").set_index('origin').error.reindex(group.origin).to_numpy()
        rmse=group.error.pow(2).rolling(36).mean().pow(.5).to_numpy(); baseline=pd.Series(ar**2).rolling(36).mean().pow(.5).to_numpy()
        for i in range(35,len(group)):
            rolling.append(dict(target=t,horizon=int(h),model_id=model,window_start=group.origin.iloc[i-35],window_end=group.origin.iloc[i],n=36,rmse=rmse[i],baseline_rmse=baseline[i],skill_pct=100*(1-rmse[i]/baseline[i]) if baseline[i]>0 else np.nan))
    pd.DataFrame(rolling).to_csv(out/'rolling_metrics.csv',index=False)
    receipt=dict(run_id=run_id,forecast_hash_before_and_after=sha(out/'forecasts.csv'),n_scored=int(scored.actual.notna().sum()),n_latest=int((scored.split=='latest').sum()),invalid_origins=len(bad),impossible_endpoints=int(scored.impossible_endpoint.sum()),interval_calibration_source=development,quantile_method='linear',metrics_sha256=sha(out/'metrics.csv'))
    write_json(out/'evaluation_manifest.json',receipt)
    print(receipt)
    print(m.query("period=='all' and model_id in ['ar','global3','global1','joint8','zero']")[['target','horizon','model_id','n','rmse','skill_pct']].to_string(index=False))
