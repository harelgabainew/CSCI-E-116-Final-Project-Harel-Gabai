"""Forecast generation; this module never attaches the forecast outcome."""
import hashlib,json,time,platform,subprocess,importlib.metadata
from datetime import datetime,timezone
import numpy as np
import pandas as pd
import yaml
from .common import ROOT,TARGETS,sha,write_json
from .data import read_source
from .transforms import predictors,history,labels
from .factors import fit_factors
from .models import ols

class Engine:
    def __init__(self,raw,X,catalog,eligibility,cfg):
        self.raw,self.X,self.catalog,self.eligibility,self.cfg=raw,X,catalog,eligibility,cfg
        self.groups=catalog.set_index('series_id').group.to_dict()
        self.cache={}

    def fold(self,target,h,origin,models=None):
        origin=pd.Period(origin,freq='M'); cutoff=origin-h
        models=models or self.cfg['models']
        level=self.raw.loc[:origin,target]
        R=history(level,target,self.cfg['lags'])
        y=labels(level,target,h)
        mask=(R.notna().all(axis=1)&y.notna()&(R.index>=pd.Period(self.cfg['panel_start']))&(R.index<=cutoff))
        idx=R.index[mask]
        assert len(idx)>=self.cfg['min_train']
        assert idx.max()+h<=origin
        assert np.isfinite(R.loc[origin]).all()
        key=(target,str(cutoff))
        if key not in self.cache:
            self.cache[key]=fit_factors(self.X,self.eligibility['eligible'][target],self.groups,target,cutoff,self.cfg['panel_start'])
        fits=self.cache[key]
        base=R.loc[idx].to_numpy(float); now=R.loc[origin].to_numpy(float)
        scores={g:f.project(self.X.reindex(idx)) for g,f in fits.items()}
        current={g:f.project(self.X.loc[[origin]])[0] for g,f in fits.items()}
        rows=[]; diagnostics=[]
        train_hash=hashlib.sha256('|'.join(idx.astype(str)).encode()).hexdigest()
        for model in models:
            fit_ids=[]
            if model in ('ar','zero'): x,n=base,now
            elif model in ('global3','global1'):
                k=3 if model=='global3' else 1
                x=np.column_stack([base,scores['global'][:,:k]]); n=np.r_[now,current['global'][:k]]; fit_ids=[fits['global'].fit_id]
            elif model=='joint8':
                x=np.column_stack([base]+[scores[str(g)] for g in range(1,9)]); n=np.concatenate([now]+[current[str(g)] for g in range(1,9)]); fit_ids=[fits[str(g)].fit_id for g in range(1,9)]
            else:
                g=model.split('_')[1]; x=np.column_stack([base,scores[g]]); n=np.r_[now,current[g]]; fit_ids=[fits[g].fit_id]
            status,reason='ok',''
            try:
                pred,diag=(0.,dict(rank=0,n_parameters=0,condition_number=1.)) if model=='zero' else ols(x,y.loc[idx].to_numpy(float),n)
            except ValueError as e:
                pred=float('nan');diag=dict(rank=None,n_parameters=x.shape[1]+1,condition_number=None);status,reason='invalid',str(e)
            common=dict(target=target,horizon=h,origin=str(origin),endpoint=str(origin+h),model_id=model,cutoff=str(cutoff))
            rows.append(dict(common,n_train=len(idx),y_origin=float(level.loc[origin]),yhat=pred,status=status,reason=reason,fit_ids=';'.join(fit_ids),unit=TARGETS[target]['unit']))
            diagnostics.append(dict(common,**diag,train_hash=train_hash,label_min=str(idx.min()+h),label_max=str(idx.max()+h),feature_max=str(cutoff),pca_fit_cutoff=str(cutoff),failure_reason=reason))
        return rows,diagnostics,fits

def load_engine(config='config/experiment.yaml'):
    cfg=yaml.safe_load((ROOT/config).read_text())
    raw,cat,_=read_source()
    eligibility=json.loads((ROOT/'data/processed/eligibility.json').read_text())
    return Engine(raw,predictors(raw,cat),cat,eligibility,cfg)

def save_fits(engine,out):
    fits=[];weights=[]
    for fitset in engine.cache.values():
        for f in fitset.values():
            for k in range(len(f.weights)):
                fits.append(dict(fit_id=f.fit_id,target=f.target,cutoff=f.cutoff,group=f.group,component=k+1,variance=f.variance[k],variance_ratio=f.ratio[k],n_fit=f.n_fit))
                for j,sid in enumerate(f.columns):
                    weights.append(dict(fit_id=f.fit_id,component=k+1,series_id=sid,weight=f.weights[k,j],mean=f.mean[j],std=f.std[j],group=engine.groups[sid],imputation_count=int(f.missing[j])))
    pd.DataFrame(fits).to_csv(out/'factor_fits.csv',index=False)
    pd.DataFrame(weights).to_csv(out/'factor_weights.csv',index=False)

def run(config,run_id,split):
    engine=load_engine(config); out=ROOT/'artifacts'/run_id
    out.mkdir(parents=True,exist_ok=False)
    (out/'experiment.yaml').write_bytes((ROOT/config).read_bytes())
    for name in ['source_manifest.json']:
        (out/name).write_bytes((ROOT/'data/raw'/name).read_bytes())
    (out/'eligibility.json').write_bytes((ROOT/'data/processed/eligibility.json').read_bytes())
    origins=[(split,t) for t in engine.eligibility[split]]
    if split=='test': origins += [('latest',engine.eligibility['latest'])]
    rows=[];diags=[];start=time.perf_counter()
    for i,(part,origin) in enumerate(origins):
        for target in engine.cfg['targets']:
            for h in engine.cfg['horizons']:
                forecasts,diagnostics,_=engine.fold(target,h,origin)
                for row in forecasts:
                    row.update(run_id=run_id,split=part,endpoint_beyond_data=pd.Period(row['endpoint'])>engine.raw[target].last_valid_index())
                for row in diagnostics: row.update(run_id=run_id,split=part)
                rows.extend(forecasts); diags.extend(diagnostics)
        if i%24==0: print(f'{part} {origin}: {len(rows)} predictions, {time.perf_counter()-start:.1f}s',flush=True)
    frame=pd.DataFrame(rows)
    assert not frame.duplicated(['split','target','horizon','origin','model_id']).any()
    assert len(frame)==len(origins)*3*4*len(engine.cfg['models'])
    frame.to_csv(out/'forecasts.csv',index=False) # Saved BEFORE any outcome join.
    pd.DataFrame(diags).to_csv(out/'fit_diagnostics.csv',index=False)
    save_fits(engine,out)
    pd.read_csv(ROOT/'data/processed/exclusions.csv').to_csv(out/'exclusions.csv',index=False)
    try: commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    except subprocess.CalledProcessError: commit='uncommitted'
    manifest=dict(run_id=run_id,timestamp=datetime.now(timezone.utc).isoformat(),git_commit=commit,python=platform.python_version(),packages={p:importlib.metadata.version(p) for p in ['numpy','pandas','scipy','scikit-learn']},source_manifest_sha256=sha(out/'source_manifest.json'),config_sha256=sha(out/'experiment.yaml'),eligibility_sha256=sha(out/'eligibility.json'),forecasts_sha256=sha(out/'forecasts.csv'),split=split,scope='3 targets x 4 horizons; 10 core models plus recorded context models',counts=frame.groupby('split').size().to_dict(),invalid=int((frame.status!='ok').sum()),elapsed_seconds=time.perf_counter()-start,targets=TARGETS,vintage=json.loads((out/'source_manifest.json').read_text())['vintage'],factor_fit_note='Parameters keyed by target/cutoff/group. Forecast rows reference exact fit_ids; reused across horizons only at identical cutoff.',sign_rule='Largest absolute eigenvector weight positive; lexicographic series-ID tie break.',data_policy=engine.cfg['data_policy'])
    write_json(out/'run_manifest.json',manifest)
    print(json.dumps(manifest,indent=2))
    return frame
