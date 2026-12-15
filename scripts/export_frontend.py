"""Static presentation data. Research is never refit by the web application."""
import json,shutil
import pandas as pd
import numpy as np
from macrosignal.common import ROOT,GROUPS,sha,write_json
run=ROOT/'artifacts/macrosignal-202611-v1';out=ROOT/'frontend/public/data';out.mkdir(parents=True,exist_ok=True)
def records(df): return json.loads(df.to_json(orient='records',double_precision=12))
manifest=json.loads((run/'run_manifest.json').read_text());f=pd.read_csv(run/'scored_forecasts.csv');metrics=pd.read_csv(run/'metrics.csv')
levels=pd.read_csv(ROOT/'data/processed/target_levels.csv');catalog=pd.read_csv(ROOT/'data/processed/series_catalog.csv')
main=dict(manifest=manifest,manifest_hash=sha(run/'run_manifest.json'),groups=GROUPS,metrics=records(metrics),forecasts=records(f),levels=records(levels[levels.month>='1980-01']),catalog=records(catalog),eligibility=json.loads((run/'eligibility.json').read_text()),summary=json.loads((run/'results_summary.json').read_text()))
write_json(out/'research.json',main)
# Lazy-load one immutable factor fit at a time; no giant browser-wide weight table.
weights=pd.read_csv(run/'factor_weights.csv');fits=pd.read_csv(run/'factor_fits.csv');X=pd.read_csv(ROOT/'data/processed/transformed_panel.csv',index_col=0)
factor_dir=out/'factors';factor_dir.mkdir(exist_ok=True)
for fid,table in weights.groupby('fit_id',sort=False):
    components=[];metadata=fits[fits.fit_id==fid]
    cutoff=metadata.cutoff.iloc[0]
    # Every trajectory belongs to one fit; include through the maximum selected origin
    # at most cutoff+12, and the UI truncates at its selected origin.
    end=str(pd.Period(cutoff)+12)
    history=X.loc[:end]
    for k,w in table.groupby('component'):
        z=(history[w.series_id].to_numpy()-w['mean'].to_numpy())/w['std'].to_numpy()
        scores=np.nan_to_num(z,nan=0)@w.weight.to_numpy()
        meta=metadata[metadata.component==k].iloc[0].to_dict()
        components.append(dict(metadata=meta,weights=records(w),history=[dict(month=mo,score=float(v)) for mo,v in zip(history.index,scores)]))
    write_json(factor_dir/(fid+'.json'),dict(fit_id=fid,components=components))
for filename in ['metrics.csv','scored_forecasts.csv','run_manifest.json','experiment.yaml','evaluation_manifest.json']:
    shutil.copyfile(run/filename,out/filename)
for filename in ['series_catalog.csv','origin_eligibility.csv','transformation_audit.csv','exclusions.csv']:
    shutil.copyfile(ROOT/'data/processed'/filename,out/filename)
shutil.copyfile(ROOT/'artifacts/forecast_freeze.json',out/'forecast_freeze.json')
print('Static export:',len(f),'forecasts;',len(fits.fit_id.unique()),'lazy-loaded fits;',round((out/'research.json').stat().st_size/1e6,2),'MB main JSON')
