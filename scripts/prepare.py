import argparse,json
import numpy as np
import pandas as pd
import yaml
from macrosignal.common import ROOT,write_json,journal
from macrosignal.data import read_source
from macrosignal.transforms import predictors,history,labels

parser=argparse.ArgumentParser(); parser.add_argument('--config',default='config/experiment.yaml'); args=parser.parse_args()
cfg=yaml.safe_load((ROOT/args.config).read_text()); raw,cat,audit=read_source()
X=predictors(raw,cat); out=ROOT/'data/processed'; out.mkdir(parents=True,exist_ok=True)
screen=X.loc[cfg['panel_start']:cfg['screen_end']]
cat['screen_coverage']=cat.series_id.map(screen.notna().mean())
cat['screen_std']=cat.series_id.map(screen.std(ddof=0))
cat['eligible']=cat.inclusion & (cat.screen_coverage>=cfg['screen_coverage']) & (cat.screen_std>0)
cat['exclusion_reason']=np.where(cat.eligible,'',np.where(~cat.inclusion,cat.reason,'initial-screen coverage/variance'))
eligible={t:sorted(cat.loc[cat.eligible & ~cat.series_id.isin([t]+cfg['aliases'][t]),'series_id']) for t in cfg['targets']}
for t,cols in eligible.items():
    counts=cat.set_index('series_id').loc[cols].groupby('group').size()
    assert len(counts)==8 and counts.min()>=2,(t,counts)
R={t:history(raw[t],t,cfg['lags']) for t in cfg['targets']}
Y={(t,h):labels(raw[t],t,h) for t in cfg['targets'] for h in cfg['horizons']}
group_map=cat.set_index('series_id').group.to_dict()
group_columns={(t,g):[s for s in eligible[t] if group_map[s]==g] for t in cfg['targets'] for g in range(1,9)}
rows=[]; skip=[]
last_common=raw[cfg['targets']].dropna().index.max()
test_end=last_common-max(cfg['horizons'])
for origin in raw.loc[cfg['development_start']:].index:
    feature_reasons=[]; outcome_reasons=[]
    for t in cfg['targets']:
        if not np.isfinite(R[t].loc[origin]).all(): feature_reasons.append(f'{t}: missing history')
        for group in range(1,9):
            cols=group_columns[t,group]
            cov=X.loc[origin,cols].notna().mean()
            if cov<cfg['origin_group_coverage']: feature_reasons.append(f'{t}: group {group} coverage {cov:.3f}')
        for h in cfg['horizons']:
            train=(R[t].notna().all(axis=1)&Y[t,h].notna() & (raw.index>=pd.Period(cfg['panel_start'])) & (raw.index<=origin-h))
            if train.sum()<cfg['min_train']: feature_reasons.append(f'{t}/h{h}: insufficient matured training')
            if not np.isfinite(Y[t,h].loc[origin]): outcome_reasons.append(f'{t}/h{h}: missing outcome')
    split='development' if origin<=pd.Period(cfg['development_end']) else ('test' if pd.Period(cfg['test_start'])<=origin<=test_end else 'outside-scoring')
    rows.append(dict(origin=str(origin),split=split,features_eligible=not feature_reasons,scoring_eligible=not feature_reasons and not outcome_reasons))
    for reason in feature_reasons+outcome_reasons: skip.append(dict(origin=str(origin),stage='origin eligibility',reason=reason))
origins=pd.DataFrame(rows)
latest=origins.loc[origins.features_eligible,'origin'].iloc[-1]
freeze=dict(eligible=eligible,group_counts={t:cat.set_index('series_id').loc[cols].groupby('group').size().to_dict() for t,cols in eligible.items()},development=origins.query("split=='development' and scoring_eligible").origin.tolist(),test=origins.query("split=='test' and scoring_eligible").origin.tolist(),test_end=str(test_end),last_common_target_month=str(last_common),latest=latest)
assert pd.Period(max(freeze['development']))+12<pd.Period(cfg['test_start'])
X.loc[cfg['panel_start']:].to_csv(out/'transformed_panel.csv'); raw[cfg['targets']].to_csv(out/'target_levels.csv'); cat.to_csv(out/'series_catalog.csv',index=False)
origins.to_csv(out/'origin_eligibility.csv',index=False); pd.DataFrame(skip).to_csv(out/'exclusions.csv',index=False)
write_json(out/'eligibility.json',freeze)
invalid=[]
for c in cat.itertuples():
    s=raw[c.series_id]
    invalid.append(dict(series_id=c.series_id,tcode=c.tcode,nonpositive_log=int((s<=0).sum()) if c.tcode in (4,5,6) else 0,zero_denominator=int((s.shift(1)==0).sum()) if c.tcode==7 else 0,transformed_missing=int(X[c.series_id].isna().sum())))
pd.DataFrame(invalid).to_csv(out/'transformation_audit.csv',index=False)
X.loc[cfg['panel_start']:].describe(percentiles=[.01,.5,.99]).T.to_csv(out/'transformed_distributions.csv')
examples=[]
for t in cfg['targets']:
    for h in cfg['horizons']:
        for origin in ['2000-01','2005-12','2020-03']:
            o=pd.Period(origin); examples.append(dict(target=t,horizon=h,origin=origin,endpoint=str(o+h),y_origin=raw.loc[o,t],y_endpoint=raw.loc[o+h,t],actual=Y[t,h].loc[o]))
pd.DataFrame(examples).to_csv(out/'label_examples.csv',index=False)
print('Candidates:',int(cat.eligible.sum()),'Excluded:',cat.loc[~cat.eligible,['series_id','screen_coverage','exclusion_reason']].to_dict('records'))
print('Counts after target exclusion:',freeze['group_counts'])
print('Eligible development/test/latest:',len(freeze['development']),len(freeze['test']),latest,'test boundary',test_end)
print('Skipped scoring origins:',origins.query("split!='outside-scoring' and not scoring_eligible").to_dict('records'))
print('Transformation domain issues:',[r for r in invalid if r['nonpositive_log'] or r['zero_denominator']])
