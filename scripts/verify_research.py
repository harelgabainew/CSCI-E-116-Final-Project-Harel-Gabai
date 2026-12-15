"""Audit the frozen study independently. No imports of project estimators or evaluators."""
from pathlib import Path
from hashlib import sha256
from concurrent.futures import ThreadPoolExecutor
import argparse
import json
from itertools import product
import numpy as np
import pandas as pd
import yaml
from scipy.linalg import lstsq
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
RAW, PROCESSED = ROOT/'data/raw', ROOT/'data/processed'
DEV, TEST = ROOT/'artifacts/development-final', ROOT/'artifacts/macrosignal-202611-v1'
TABLES = ROOT/'analysis/phase2/tables'
WEB = ROOT/'frontend/dist/data'
if not WEB.is_dir():
    WEB = ROOT/'frontend/public/data'
CONFIG = yaml.safe_load((ROOT/'config/experiment.yaml').read_text())
TARGETS, H = ['INDPRO','CPIAUCSL','UNRATE'], [1,3,6,12]
DOMAINS = [f'domain_{i}' for i in range(1,9)]
MODELS = ['ar','global3',*DOMAINS,'zero','global1','joint8']
MONTHS = pd.period_range('1959-01','2026-10',freq='M')
D = MONTHS.astype(str).to_numpy()
START = MONTHS.get_loc('1980-01')
KEY = ['target','horizon','origin','model_id']
read = lambda path: json.loads(path.read_text(encoding='utf8'))
digest = lambda path: sha256(path.read_bytes()).hexdigest()
table = lambda name: pd.read_csv(TABLES/(name+'.csv'))
stats = {}

def same(x,y):
    np.testing.assert_allclose(x,y,atol=1e-10,rtol=1e-12,equal_nan=True)

def hashes():
    locked = read(ROOT/'analysis/phase2/input_hashes.json')
    frozen = read(ROOT/'artifacts/forecast_freeze.json')['code_hashes']
    assert (len(locked),len(frozen),len(locked|frozen)) == (71,20,83)
    for inventory in (locked,frozen):
        for name,value in inventory.items():
            assert digest(ROOT/name)==value, name
    print('Protected inputs 71/71 and code 20/20 matched.',flush=True)

def panel():
    manifest = read(RAW/'source_manifest.json')
    assert manifest['vintage']=='2026-11'
    for row in manifest['files']:
        assert digest(RAW/row['file'])==row['sha256']
    source = pd.read_csv(RAW/'fred_md_2026-11.csv',dtype=str)
    dates = pd.to_datetime(source.iloc[1:,0],format='%m/%d/%Y').dt.to_period('M')
    assert list(dates)==list(MONTHS) and len(dates)==814
    meta = pd.read_csv(RAW/'FRED-MD_updated_appendix.csv',encoding='cp1252')
    meta.index = meta.fred.str.upper()
    catalog = pd.read_csv(PROCESSED/'series_catalog.csv').set_index('series_id')
    assert len(catalog)==126 and list(catalog.index)==list(source.columns[1:])
    raw = source.iloc[1:,1:].apply(pd.to_numeric).astype(float)
    raw.index = D
    out = raw.copy()
    for name,x in raw.items():
        official = meta.loc[name.upper()]
        c = int(source.at[0,name])
        assert c==official.tcode==catalog.at[name,'tcode']
        assert official.group==catalog.at[name,'group'] and official.description==catalog.at[name,'description']
        if c in (4,5,6):
            x = np.log(x.where(x>0))
        if c==7:
            x = x.pct_change(fill_method=None).replace([np.inf,-np.inf],np.nan)
        for _ in range({1:0,2:1,3:2,4:0,5:1,6:2,7:1}[c]):
            x = x-x.shift()
        out[name] = x
    assert set(catalog.group)==set(range(1,9))
    for file,expected in [('target_levels',raw[TARGETS]),('transformed_panel',out.iloc[START:])]:
        recorded = pd.read_csv(PROCESSED/(file+'.csv'),index_col=0)
        assert expected.index.equals(recorded.index) and expected.columns.equals(recorded.columns)
        same(recorded,expected)
    screen = out.loc['1980-01':'1998-12']
    cov,sd = screen.notna().mean(), screen.std(ddof=0)
    same(cov,catalog.screen_coverage)
    same(sd,catalog.screen_std)
    keep = (cov>=.90)&(sd>0)
    assert keep.sum()==125 and keep.equals(catalog.eligible)
    assert CONFIG['targets']==TARGETS and CONFIG['horizons']==H and CONFIG['models']==MODELS
    elig = read(PROCESSED/'eligibility.json')
    valid = np.ones(len(raw),bool)
    known = valid.copy()
    design,labels,cols = {},{},{}
    for t in TARGETS:
        assert sorted(set(keep[keep].index)-{t})==elig['eligible'][t] and len(elig['eligible'][t])==124
        for g in ['global',*map(str,range(1,9))]:
            selected = [s for s in elig['eligible'][t] if g=='global' or catalog.at[s,'group']==int(g)]
            cols[t,g] = out.columns.get_indexer(selected)
            if g!='global':
                valid &= (out[selected].notna().mean(axis=1)>=.8).to_numpy()
        y = raw[t]
        delta = y.diff() if t=='UNRATE' else np.log(y).diff()*100
        design[t] = np.column_stack([delta.shift(j) for j in range(6)])
        present = np.isfinite(design[t]).all(axis=1)
        valid &= present
        for h in H:
            v = (y.shift(-h)-y if t=='UNRATE' else 100*np.log(y.shift(-h)/y)).to_numpy()
            labels[t,h] = v
            known &= np.isfinite(v)
            counts = np.cumsum(present & np.isfinite(v) & (np.arange(len(y))>=START))
            valid[h:] &= counts[:-h]>=180
    assert raw[TARGETS].dropna().index[-1]=='2026-10'
    audit = pd.read_csv(PROCESSED/'origin_eligibility.csv')
    dates = D>='2000-01'
    assert np.array_equal(audit.origin,D[dates]) and np.array_equal(audit.features_eligible,valid[dates])
    assert np.array_equal(audit.scoring_eligible,(valid&known)[dates])
    nominal = (D>='2007-01')&(D<='2025-10')
    excluded = D[nominal&~(valid&known)].tolist()
    assert elig['development']==D[dates&(D<='2005-12')&valid&known].tolist()
    assert elig['test']==D[nominal&valid&known].tolist()
    assert (len(elig['development']),len(elig['test']),len(excluded))==(72,221,5)
    assert D[valid][-1]==elig['latest']=='2026-09'
    stats.update(months=len(raw),domains=8,series=len(catalog),candidates=125,predictors=124,
                 excluded=excluded,development=72,test=221,latest=elig['latest'])
    print('Panel and origin checks passed.',stats,flush=True)
    return raw,out,design,labels,elig,cols

def audit_run(folder,raw,out,design,labels,elig,cols):
    split = 'test' if folder==TEST else 'development'
    origins = elig[split]+([elig['latest']] if folder==TEST else [])
    assert (folder/'experiment.yaml').read_bytes()==(ROOT/'config/experiment.yaml').read_bytes()
    for name in ['eligibility.json','source_manifest.json']:
        assert read(folder/name)==read((RAW if name.startswith('source') else PROCESSED)/name)
    pred,diag,scored,fits,weights = [pd.read_csv(folder/(s+'.csv'))
        for s in ('forecasts','fit_diagnostics','scored_forecasts','factor_fits','factor_weights')]
    assert len(pred)==len(origins)*156==len(scored)==len(diag)
    assert set(map(tuple,pred[KEY].values))==set(product(TARGETS,H,origins,MODELS))
    assert pred.status.eq('ok').all() and pred.run_id.eq(folder.name).all()
    pd.testing.assert_frame_equal(pred,scored[pred.columns],check_exact=False,atol=1e-10,rtol=1e-12)
    shared = list(set(pred)&set(diag))
    assert diag[shared].equals(pred[shared]) and diag.failure_reason.isna().all()
    assert diag.feature_max.equals(pred.cutoff) and diag.pca_fit_cutoff.equals(pred.cutoff)
    assert (diag.label_max<=diag.origin).all()
    fidx = fits.groupby('fit_id',sort=False).indices
    widx = weights.groupby('fit_id',sort=False).indices
    assert set(fidx)==set(widx)
    values = out.to_numpy()
    projected = {}
    if folder==TEST:
        # Parallelize many small local reads. No network requests or model fitting.
        with ThreadPoolExecutor(max_workers=10) as pool:
            payloads = dict(zip(fidx,pool.map(lambda f:(WEB/'factors'/(f+'.json')).read_bytes(), fidx)))
    for fid,indices in fidx.items():
        t,cut,g = fid.split('_')
        k = 3 if g=='global' else 1
        end = MONTHS.get_loc(cut)+1
        meta = fits.iloc[indices]
        w = weights.iloc[widx[fid]]
        columns = cols[t,g]
        assert list(meta.component)==list(range(1,k+1))
        assert meta.n_fit.eq(end-START).all() and meta.target.eq(t).all() and meta.cutoff.eq(cut).all()
        assert meta.group.astype(str).eq(g).all()
        assert w.series_id.tolist()==list(out.columns[columns])*k
        assert np.array_equal(w.component,np.repeat(np.arange(1,k+1),len(columns)))
        x = values[START:end+12,columns]
        train = x[:end-START]
        mu,scale = np.nanmean(train,axis=0),np.nanstd(train,axis=0)
        same(w['mean'],np.tile(mu,k))
        same(w['std'],np.tile(scale,k))
        same(w.imputation_count,np.tile(np.isnan(train).sum(axis=0),k))
        z = np.nan_to_num((x-mu)/scale)
        matrix = w.weight.to_numpy().reshape(k,-1)
        assert np.all(matrix[np.arange(k),np.abs(matrix).argmax(1)]>0)
        same(matrix@matrix.T,np.eye(k))
        scores = z@matrix.T
        # Verify eigenvectors and eigenvalues against the training covariance.
        scatter = z[:len(train)].T@z[:len(train)]/(len(train)-1)
        same(matrix@scatter,meta.variance.to_numpy()[:,None]*matrix)
        same(meta.variance_ratio,meta.variance/np.trace(scatter))
        same(meta.variance,np.linalg.eigvalsh(scatter)[-k:][::-1])
        projected[fid] = scores
        if folder==TEST:
            saved = json.loads(payloads.pop(fid))
            assert len(saved['components'])==k
            for j,c in enumerate(saved['components']):
                history = c['history']
                assert [v['month'] for v in history]==D[START:START+len(history)].tolist()
                assert len(history)>=end-START
                same([v['score'] for v in history],scores[:len(history),j])
                by_name = {v['series_id']:v for v in c['weights']}
                assert set(by_name)==set(out.columns[columns])
                same([by_name[n]['weight'] for n in out.columns[columns]],matrix[j])
    print(folder.name,'PCA and projections checked',len(projected),flush=True)
    referenced = set()
    reconstructed = np.empty(len(pred))
    expected_actual = np.full(len(pred),np.nan)
    for (t,h,o),idx in pred.groupby(KEY[:3],sort=False).indices.items():
        i = MONTHS.get_loc(o)
        c = i-h
        base = design[t][START:i+1]
        y = labels[t,h][START:c+1]
        mask = np.isfinite(y)&np.isfinite(base[:len(y)]).all(axis=1)
        dates = D[START:c+1][mask]
        train_hash = sha256('|'.join(dates).encode()).hexdigest()
        assert len(dates)>=180
        for ix in idx:
            model = pred.model_id.iat[ix]
            groups = (['global'] if model.startswith('global') else list(map(str,range(1,9))) if model=='joint8'
                      else [model[-1]] if model in DOMAINS else [])
            ids = [f'{t}_{D[c]}_{g}' for g in groups]
            referenced.update(ids)
            ref = pred.fit_ids.iat[ix]
            assert (';'.join(ids)==ref if ids else pd.isna(ref))
            assert pred.cutoff.iat[ix]==D[c] and pred.endpoint.iat[ix]==str(MONTHS[i]+h)
            assert pred.split.iat[ix]==('latest' if o==elig['latest'] else split)
            assert pred.endpoint_beyond_data.iat[ix]==(i+h>=len(D))
            assert pred.unit.iat[ix]==('percentage points' if t=='UNRATE' else '% log points')
            assert pred.n_train.iat[ix]==len(dates) and diag.train_hash.iat[ix]==train_hash
            assert diag.label_min.iat[ix]==str(pd.Period(dates[0])+h) and diag.label_max.iat[ix]==str(pd.Period(dates[-1])+h)
            if o!=elig['latest']:
                expected_actual[ix] = labels[t,h][i]
            if model=='zero':
                reconstructed[ix] = 0
                assert diag.n_parameters.iat[ix]==0
                continue
            parts = [projected[f][:len(base),:3 if model=='global3' else 1] for f in ids]
            a = np.column_stack([np.ones(len(base)),base,*parts])
            beta,_,rank,_ = lstsq(a[:len(y)][mask],y[mask],lapack_driver='gelsy')
            assert rank==a.shape[1]==diag.n_parameters.iat[ix]==diag['rank'].iat[ix]
            reconstructed[ix] = a[-1]@beta
    assert referenced==set(projected)
    same(pred.yhat,reconstructed)
    same(scored.actual,expected_actual)
    same(scored.error,expected_actual-pred.yhat)
    level = np.array([raw.at[o,t] for o,t in zip(pred.origin,pred.target)])
    same(pred.y_origin,level)
    implied = np.where(pred.target=='UNRATE',level+pred.yhat,level*np.exp(pred.yhat/100))
    same(scored.implied_endpoint,implied)
    assert np.array_equal(scored.impossible_endpoint,(implied<0)|((pred.target=='UNRATE')&(implied>100)))
    stats[split+'_fit_sets'] = len(projected)
    stats[split+'_forecasts_including_unscored'] = len(pred)
    stats[split+'_max_abs_prediction_gap'] = float(np.max(np.abs(reconstructed-pred.yhat)))
    print(split,'verified',len(pred),'forecasts. Maximum QR difference',stats[split+'_max_abs_prediction_gap'],flush=True)
    return scored


def losses(e):
    return {'rmse':np.sqrt(np.mean(e*e,axis=-1)),'mae':np.mean(abs(e),axis=-1)}

def evaluate(dev,test):
    joined = pd.concat([dev,test],ignore_index=True)
    assert joined.groupby('split').size().to_dict()=={'development':11232,'test':34476,'latest':156}
    assert joined[joined.split=='latest'][['actual','error']].isna().all().all()
    for _,task in joined.groupby(['target','horizon','model_id']):
        task = task.sort_values('origin')
        pool = task[task.split!='latest']
        n = np.searchsorted(pool.endpoint.to_numpy(),task.origin.to_numpy(),side='right')
        same(n,task.calibration_n)
        assert np.array_equal(task.interval_status,np.where(n>=60,'calibrated','insufficient matured errors'))
        # Linear order statistics from previously matured errors only.
        e = pool.error.to_numpy()
        intervals = np.full((len(n),2),np.nan)
        for j,count in enumerate(n):
            if count>=60:
                pos = (count-1)*np.array([.1,.9])
                intervals[j] = np.interp(pos,np.arange(count),np.sort(e[:count]))+task.yhat.iat[j]
        same(intervals,task[['interval_low','interval_high']])
    print('All empirical interval counts and endpoints verified.',flush=True)
    rates = {}
    periods = {'all':('1900-01','2100-01'),**CONFIG['periods']}
    for folder,f in [(DEV,dev),(TEST,test[test.split=='test'])]:
        metrics = pd.read_csv(folder/'metrics.csv')
        assert len(metrics)==(156 if folder==DEV else 780)
        for (t,h),task in f.groupby(['target','horizon']):
            for p,(start,end) in periods.items():
                part = task[task.origin.between(start,end)]
                if part.empty:
                    continue
                errors = part.pivot(index='origin',columns='model_id',values='error')
                assert errors.notna().all().all()
                score = pd.DataFrame(losses(errors.to_numpy().T),index=errors.columns)
                score['bias'] = errors.mean()
                score['baseline_rmse'] = score.at['ar','rmse']
                score['skill_pct'] = 100*(1-score.rmse/score.baseline_rmse)
                cal = part[part.interval_low.notna()]
                score['interval_n'] = cal.groupby('model_id').size()
                score['interval_coverage'] = cal.actual.between(cal.interval_low,cal.interval_high).groupby(cal.model_id).mean()
                score['interval_mean_width'] = (cal.interval_high-cal.interval_low).groupby(cal.model_id).mean()
                recorded = metrics[(metrics.target==t)&(metrics.horizon==h)&(metrics.period==p)].set_index('model_id').sort_index()
                same(recorded[score.columns],score)
                for k,v in dict(start=errors.index[0],end=errors.index[-1],n=len(errors),unit=part.unit.iloc[0],
                                endpoint_start=part.endpoint.min(),endpoint_end=part.endpoint.max()).items():
                    assert recorded[k].eq(v).all()
                if folder==TEST:
                    rates[t,h,p] = score,len(errors)
    def comparison(t,h,p,m,loss,b):
        score,n = rates[t,h,p]
        ref = score.loc[['ar','zero'],loss].idxmin() if b=='both' else b
        a,z = score.at[m,loss],score.at[ref,loss]
        return n,a,z,ref,100*(1-a/z)
    cmp = table('comparisons')
    assert len(cmp)==4680 and not cmp.duplicated(['target','horizon','model_id','metric','benchmark','period']).any()
    rec = [comparison(r.target,r.horizon,r.period,r.model_id,r.metric,r.benchmark) for r in cmp.itertuples()]
    for i,key in enumerate(['n','model_loss','benchmark_loss','benchmark_selected','skill_pct']):
        col = [row[i] for row in rec]
        if i==3:
            assert col==cmp[key].tolist()
        else:
            same(col,cmp[key])
    assert np.array_equal(cmp.improves,cmp.skill_pct>0)
    for r in table('metric_rankings').itertuples():
        ranks = rates[r.target,r.horizon,'all'][0][['rmse','mae']].rank(method='min').loc[r.model_id]
        assert (r.rank_rmse,r.rank_mae,r.rank_change_mae_minus_rmse)==(ranks.rmse,ranks.mae,ranks.mae-ranks.rmse)
    for r in table('domain_rankings').itertuples():
        assert rates[r.target,r.horizon,'all'][0].loc[DOMAINS,r.metric].rank(method='min')[r.model_id]==r.rank
    stability = table('period_stability')
    for r in stability.itertuples():
        skills = np.array([comparison(r.target,r.horizon,p,r.model_id,r.metric,r.benchmark)[-1] for p in CONFIG['periods']])
        assert r.positive_periods==(skills>0).sum() and r.negative_periods==(skills<0).sum()
        assert r.changes_sign==(skills.min()<0<skills.max())
        same([r.minimum_skill_pct,r.maximum_skill_pct],[skills.min(),skills.max()])
    print('Recomputed loss, signed bias, coverage, ranks, 4,680 comparisons and 576 stability rows.',flush=True)
    return comparison

def windows(f):
    rolling = table('rolling_verified')
    initial = pd.read_csv(TEST/'rolling_metrics.csv')
    assert len(rolling)==len(initial)==29016
    names = ['target','horizon','model_id']
    keys = names+['window_end']
    rolling = rolling.sort_values(keys).reset_index(drop=True)
    initial = initial.sort_values(keys).reset_index(drop=True)
    assert initial[keys+['n','window_start']].equals(rolling[keys+['n','window_start']])
    same(initial[['rmse','baseline_rmse','skill_pct']],rolling[['rmse','ar_rmse','ar_skill_rmse']])
    counts = table('error_concentration').set_index(names)
    omitted = table('influence_omitted_origins')
    influence = table('influence_sensitivity').set_index(['target','horizon','scenario','metric','model_id'])
    assert len(counts)==156 and len(omitted)==60 and len(influence)==1560
    for (t,h),task in f.groupby(['target','horizon']):
        errors = task.pivot(index='origin',columns='model_id',values='error')
        month = pd.PeriodIndex(errors.index,freq='M')
        sliding = np.lib.stride_tricks.sliding_window_view(errors.to_numpy().T,36,axis=1)
        measures = losses(sliding)
        for j,m in enumerate(errors.columns):
            q = rolling[(rolling.target==t)&(rolling.horizon==h)&(rolling.model_id==m)]
            assert list(q.window_start)==list(errors.index[:-35]) and list(q.window_end)==list(errors.index[35:])
            assert list(q.first_endpoint_mature_month)==list((month[35:]+h).astype(str)) and q.n.eq(36).all()
            same(q.calendar_months,month.asi8[35:]-month.asi8[:-35]+1)
            for k,loss in measures.items():
                a,z = loss[errors.columns.get_loc('ar')],loss[errors.columns.get_loc('zero')]
                same(q[k],loss[j])
                same(q['ar_'+k],a)
                same(q['zero_'+k],z)
                for b,ref in [('ar',a),('zero',z),('both',np.minimum(a,z))]:
                    same(q[b+'_skill_'+k],100*(1-loss[j]/ref))
            sse = errors[m].pow(2).sort_values(ascending=False)
            r = counts.loc[t,h,m]
            assert r.n==221 and r.top_origin==sse.index[0] and r.top_endpoint==str(pd.Period(r.top_origin)+h)
            same(r.top_error,errors.at[r.top_origin,m])
            assert r.top_5_origins==';'.join(sse.index[:5])
            for n in [1,3,5]:
                same(r[f'top_{n}_sse_pct'],100*sse.iloc[:n].sum()/sse.sum())
        for r in omitted[(omitted.target==t)&(omitted.horizon==h)].itertuples():
            remove = (errors.ar.abs().nlargest(int(r.scenario[-1])).index if r.scenario.startswith('omit_AR')
                      else ['2020-04'] if r.scenario=='omit_2020_04_origin' else errors.loc['2020-01':'2021-12'].index)
            assert ';'.join(sorted(remove))==r.omitted_origins
            remaining = errors.drop(remove)
            for k,v in losses(remaining.to_numpy().T).items():
                a,z = v[errors.columns.get_loc('ar')],v[errors.columns.get_loc('zero')]
                for m,x in zip(errors.columns,v):
                    row = influence.loc[t,h,r.scenario,k,m]
                    assert row.n==len(remaining)==r.n_remaining
                    same([row.loss,row.ar_skill_pct,row.zero_skill_pct,row.both_skill_pct],
                         [x,100*(1-x/a),100*(1-x/z),100*(1-x/min(a,z))])
    for r in table('metric_omission_sensitivity').itertuples():
        q = f[(f.target==r.target)&(f.horizon==r.horizon)].pivot(index='origin',columns='model_id',values='error')
        top = (q[r.model_id]**2-q.zero**2).nlargest(3).index
        assert ';'.join(top)==r.excluded_origins and len(q)-3==r.n_remaining
        same(losses(q.drop(top)[[r.model_id,'zero']].to_numpy().T)['rmse'],[r.model_rmse,r.zero_rmse])
    print('Verified 29,016 rolling records, 156 concentration rows and all 1,560 omission comparisons.',flush=True)



def verify_exports(test,raw):
    data = read(WEB/'research.json')
    def equivalent(a,b):
        assert len(a)==len(b) and set(a)==set(b)
        for col in a:
            if pd.api.types.is_numeric_dtype(b[col]) and not a[col].isna().all():
                same(a[col],b[col])
            else:
                assert a[col].astype(object).fillna('').tolist()==b[col].astype(object).fillna('').tolist(),col
    equivalent(pd.DataFrame(data['forecasts']),test)
    equivalent(pd.DataFrame(data['metrics']),pd.read_csv(TEST/'metrics.csv'))
    levels = pd.DataFrame(data['levels']).set_index('month')
    assert list(levels.index)==list(D[START:])
    same(levels[TARGETS],raw[TARGETS].iloc[START:])
    for key,bundle in read(WEB/'phase2.json')['tables'].items():
        equivalent(pd.DataFrame(bundle['rows'],columns=bundle['columns']),table(key))
    print('Recorded forecasts, levels, metrics and all four analytical web tables matched.',flush=True)

def registry(scored,compare):
    claims = []
    source = str((TEST/'scored_forecasts.csv').relative_to(ROOT).as_posix())
    def add(what,key,calculation,value,display,unit,location):
        places = len(display.partition('.')[2])
        formatted = format(value,('+' if display.startswith('+') else '')+'.'+str(places)+'f')
        assert formatted==display,(what,formatted,display)
        claims.append(dict(claim=what,source=source,records=key,calculation=calculation,expected_value=float(value),
                           display=display,unit=unit,location=location,result='verified'))
    tasks = list(product(TARGETS,H,DOMAINS))
    def skill(key,bench='ar',metric='rmse',p='all'):
        t,h,m = key
        return compare(t,h,p,m,metric,bench)[-1]
    def count(what,value,display):
        add(what,'3 targets x 4 horizons x domain_1..8, 221 test origins each',
            'RMSE by task and benchmark, then count qualifying tasks',value,display,'tasks','Research findings')
    count('Beat AR',sum(skill(k)>0 for k in tasks),'48')
    count('Beat zero',sum(skill(k,'zero')>0 for k in tasks),'32')
    winners = [k for k in tasks if skill(k,'both')>0]
    count('Beat both',len(winners),'8')
    count('CPI winners',sum(k[0]=='CPIAUCSL' for k in winners),'8')
    count('Winners below one percent',sum(skill(k,'both')<1 for k in winners),'7')
    periods = list(CONFIG['periods'])
    count('AR skill changes sign across four periods',sum(min(skill(k,p=p) for p in periods)<0<
          max(skill(k,p=p) for p in periods) for k in tasks),'89')
    count('Beat both in every period',sum(all(skill(k,'both',p=p)>0 for p in periods) for k in tasks),'0')
    for key,metric,b,p,display,place in [
        (('UNRATE',12,'domain_2'),'mae','zero','all','+2.86','Discovery and replay'),
        (('UNRATE',12,'domain_2'),'rmse','zero','all','-40.01','Discovery and replay'),
        (('UNRATE',12,'global3'),'rmse','ar','2020-2021','+15.59','Slide 8 demo and report Table 8'),
        (('UNRATE',12,'global3'),'rmse','both','2020-2021','-60.45','Slide 8 demo and report Table 8'),
        (('UNRATE',12,'domain_2'),'rmse','both','2020-2021','-106.40','Signal Network'),
        (('INDPRO',12,'domain_4'),'rmse','ar','2022-onward','+2.92','Recent atlas and network'),
        (('INDPRO',12,'domain_4'),'rmse','zero','2022-onward','-95.27','Recent network')]:
        t,h,m = key
        n,a,z,baseline,v = compare(t,h,p,m,metric,b)
        add(metric+' skill vs '+b,f'{t} h{h} {m}, {p}, n={n}, benchmark={baseline}',
            f'100 × (1 − {a:.12g} / {z:.12g})',v,display,'%',place)
    labor = scored.query("target=='UNRATE' and horizon==12 and model_id=='domain_2'")
    april = labor[labor.origin=='2020-04'].iloc[0]
    key = 'UNRATE h12 domain_2, 2020-04 to 2021-04'
    add('Signed error',key,'actual − prediction',april.actual-april.yhat,'-32.3355','pp','Report and registry')
    add('Squared error share',key,'100 × error² / sum over all 221 origins',100*april.error**2/(labor.error**2).sum(),
        '58.87','%','Slide 8 replay and slide 9 conclusion')
    recent = scored.query("target=='INDPRO' and horizon==12 and model_id=='domain_4' and origin>='2022-01'")
    assert (recent.origin.min(),recent.origin.max())==('2022-01','2025-08')
    add('Recent eligible origins','INDPRO h12, 2022-01 through 2025-08','distinct origin count',
        recent.origin.nunique(),'41','origins','Recent atlas')
    for m,forecast,endpoint,error in [('domain_4','+2.046','101.674','-2.524'),('ar','+1.872','101.497','-2.350'),
                                     ('zero','0.000','99.614','-0.478')]:
        q = scored.query("target=='INDPRO' and horizon==12 and model_id==@m and origin=='2023-01'").iloc[0]
        key = f'INDPRO h12 {m}, 2023-01 to 2024-01, fit through 2022-01'
        add('Production change',key,'direct prediction verified by QR or zero rule',q.yhat,forecast,
            'log points','Opening and replay')
        add('Implied production index',key,'origin × exp(yhat / 100)',q.y_origin*np.exp(q.yhat/100),endpoint,
            'index, 2022=100','Replay')
        add('Signed error',key,'actual − prediction',q.actual-q.yhat,error,'log points','Revealed replay')
    add('Production realization','INDPRO 2023-01 to 2024-01','100 × ln(endpoint / origin), verified from target levels',
        q.actual,'-0.478','log points','Revealed replay')
    return dict(verification='Passed',source_sha256=digest(ROOT/source),checks=stats,claims=claims)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Run Python without -O so all audit assertions are active')
    with threadpool_limits(limits=1):
        hashes()
        inputs = panel()
        dev,test = [audit_run(folder,*inputs) for folder in (DEV,TEST)]
        compare = evaluate(dev,test)
        scored = test[test.split=='test']
        windows(scored)
        verify_exports(test,inputs[0])
        receipt = registry(scored,compare)
        hashes()
        cli = argparse.ArgumentParser()
        cli.add_argument('--write-registry',action='store_true')
        if cli.parse_args().write_registry:
            (ROOT/'docs/claim_registry.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n',encoding='utf8',newline='\n')
        else:
            assert read(ROOT/'docs/claim_registry.json')['claims']==receipt['claims']
        print('Verified',len(receipt['claims']),'numerical claims.')
