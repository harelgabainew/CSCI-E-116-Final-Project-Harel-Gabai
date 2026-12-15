"""Independent checks of saved Phase II tables against the original evidence."""
from pathlib import Path
import hashlib,json,math
import numpy as np
import pandas as pd
import yaml

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];RUN=ROOT/'artifacts/macrosignal-202611-v1'
F=pd.read_csv(RUN/'scored_forecasts.csv').query("split=='test'")
CONFIG=yaml.safe_load((RUN/'experiment.yaml').read_text())
def table(name):return pd.read_csv(HERE/'tables'/f'{name}.csv')
def score(e,metric):return float(np.sqrt(np.mean(np.square(e)))) if metric=='rmse' else float(np.mean(np.abs(e)))

def test_all_protected_inputs_unchanged():
    for path,digest in json.loads((HERE/'input_hashes.json').read_text()).items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==digest,path

def test_input_guard_contains_only_portable_project_files():
    import subprocess
    inputs=json.loads((HERE/'input_hashes.json').read_text())
    assert not any(part.endswith('.egg-info') or part=='__pycache__' for path in inputs for part in Path(path).parts)
    if (ROOT/'.git').exists():
        tracked=set(subprocess.check_output(['git','-C',str(ROOT),'ls-files'],text=True).splitlines())
        assert set(inputs)<=tracked

def test_outcomes_independently_from_target_levels():
    levels=pd.read_csv(ROOT/'data/processed/target_levels.csv',index_col='month')
    unique=F.drop_duplicates(['target','horizon','origin'])
    for r in unique.itertuples():
        start=float(levels.loc[r.origin,r.target]);end=float(levels.loc[r.endpoint,r.target])
        expected=end-start if r.target=='UNRATE' else 100*math.log(end/start)
        assert str(pd.Period(r.origin,'M')+r.horizon)==r.endpoint
        np.testing.assert_allclose([r.actual,r.y_origin],[expected,start],atol=1e-11)
    np.testing.assert_allclose(F.error,F.actual-F.yhat,atol=1e-11)

def test_all_benchmark_comparisons_use_matched_aggregate_losses():
    c=table('comparisons');assert len(c)==4680
    for (t,h,period),g in c.groupby(['target','horizon','period']):
        task=F[(F.target==t)&(F.horizon==h)]
        if period!='all':
            lo,hi=CONFIG['periods'][period];task=task[task.origin.between(lo,hi)]
        pivot=task.pivot(index='origin',columns='model_id',values='error');assert pivot.notna().all().all()
        for metric in ['rmse','mae']:
            errors={m:score(pivot[m].to_numpy(),metric) for m in pivot}
            for r in g[g.metric==metric].itertuples():
                baseline=min(errors['ar'],errors['zero']) if r.benchmark=='both' else errors[r.benchmark]
                np.testing.assert_allclose([r.model_loss,r.benchmark_loss,r.skill_pct],[errors[r.model_id],baseline,100*(1-errors[r.model_id]/baseline)],atol=1e-10)
                assert r.n==len(pivot)
    domains=c[c.model_id.str.startswith('domain_')&c.period.eq('all')]
    assert domains.query("metric=='rmse' and benchmark=='ar'").improves.sum()==48
    b=domains.query("metric=='rmse' and benchmark=='both' and improves");assert len(b)==8 and b.target.eq('CPIAUCSL').all()
    assert domains.query("metric=='mae' and benchmark=='both'").improves.sum()==15

def test_rank_reversals_and_contribution_accounting():
    w=table('metric_winners');assert (~w.same_winner).sum()==5
    r=table('metric_reversals');assert set(zip(r.target,r.horizon))=={('INDPRO',3),('INDPRO',6),('UNRATE',6),('UNRATE',12)}
    details=table('metric_error_contributions')
    for case in r.itertuples():
        p=details[(details.target==case.target)&(details.horizon==case.horizon)]
        assert len(p)==221 and p.origin.nunique()==221
        np.testing.assert_allclose(p.squared_error_gap,p.error**2-p.zero_error**2,atol=1e-10)
        np.testing.assert_allclose(p.squared_error_gap.sum(),221*(case.model_rmse**2-case.zero_rmse**2),atol=1e-9)
        np.testing.assert_allclose([p.share_model_sse_pct.sum(),p.share_net_sse_gap_pct.sum()],[100,100],atol=1e-10)
        task=F[(F.target==case.target)&(F.horizon==case.horizon)]
        losses=task.groupby('model_id').error.agg(rmse=lambda e:score(e,'rmse'),mae=lambda e:score(e,'mae'))
        assert losses.rmse.idxmin()=='zero' and losses.mae.idxmin()==case.mae_winner
    case=details.query("target=='UNRATE' and horizon==12 and origin=='2020-04'").iloc[0]
    np.testing.assert_allclose([case.share_model_sse_pct,case.share_net_sse_gap_pct],[58.8691884254144,111.468496],atol=1e-5)

def test_horizon_and_period_summaries():
    c=table('comparisons');h=table('horizon_patterns');s=table('period_stability')
    for r in h.itertuples():
        g=c[(c.target==r.target)&(c.model_id==r.model_id)&(c.metric==r.metric)&(c.benchmark==r.benchmark)&c.period.eq('all')]
        assert r.positive_horizons==(g.skill_pct>1e-10).sum()
        for horizon in [1,3,6,12]:np.testing.assert_allclose(getattr(r,f'skill_h{horizon}'),g[g.horizon==horizon].skill_pct.iloc[0],atol=1e-10)
    for r in s.itertuples():
        g=c[(c.target==r.target)&(c.horizon==r.horizon)&(c.model_id==r.model_id)&(c.metric==r.metric)&(c.benchmark==r.benchmark)&c.period.ne('all')]
        assert r.positive_periods==(g.skill_pct>1e-10).sum()
        assert r.changes_sign==bool((g.skill_pct>1e-10).any() and (g.skill_pct<-1e-10).any())
    assert s.query("metric=='rmse' and benchmark=='ar'").changes_sign.sum()==89
    assert not s.query("metric=='rmse' and benchmark=='both'").positive_periods.eq(4).any()

def test_rolling_maturity_does_not_use_unmatured_outcomes():
    rolling=table('rolling_verified');saved=pd.read_csv(RUN/'rolling_metrics.csv')
    keys=['target','horizon','model_id','window_start','window_end'];merged=saved.merge(rolling,on=keys,validate='one_to_one',suffixes=('_old','_new'))
    assert len(merged)==29016
    np.testing.assert_allclose(merged.rmse_old,merged.rmse_new,atol=1e-10)
    np.testing.assert_allclose(merged.skill_pct,merged.ar_skill_rmse,atol=1e-10)
    for r in rolling[['window_end','horizon','first_endpoint_mature_month']].drop_duplicates().itertuples():assert str(pd.Period(r.window_end,'M')+r.horizon)==r.first_endpoint_mature_month
    for r in table('rolling_maturity_examples').itertuples():
        eligible=F[(F.target==r.target)&(F.horizon==r.horizon)&(F.model_id==r.model_id)&F.endpoint.le(r.asof)].sort_values('origin').tail(36)
        if len(eligible)<36:assert r.status=='insufficient matured test windows';continue
        assert r.latest_endpoint<=r.asof and r.window_end==eligible.origin.iloc[-1]
        ar=F[(F.target==r.target)&(F.horizon==r.horizon)&F.model_id.eq('ar')&F.origin.isin(eligible.origin)]
        np.testing.assert_allclose(r.available_skill_pct,100*(1-score(eligible.error,'rmse')/score(ar.error,'rmse')),atol=1e-10)

def test_extreme_error_shares_and_matched_sensitivity():
    shares=table('error_period_shares')
    np.testing.assert_allclose(shares.groupby(['target','horizon','model_id']).squared_error_share_pct.sum(),100,atol=1e-10)
    sensitivities=table('influence_sensitivity')
    for r in table('influence_omitted_origins').itertuples():
        dates=r.omitted_origins.split(';');task=F[(F.target==r.target)&(F.horizon==r.horizon)&~F.origin.isin(dates)]
        assert task.groupby('model_id').size().eq(r.n_remaining).all()
        values={metric:{m:score(g.error,metric) for m,g in task.groupby('model_id')} for metric in ['rmse','mae']}
        for row in sensitivities[(sensitivities.target==r.target)&(sensitivities.horizon==r.horizon)&(sensitivities.scenario==r.scenario)].itertuples():
            v=values[row.metric];np.testing.assert_allclose([row.loss,row.both_skill_pct],[v[row.model_id],100*(1-v[row.model_id]/min(v['ar'],v['zero']))],atol=1e-10)
    assert len(F)==34476 and F.origin.nunique()==221

def test_episode_records_match_the_frozen_ledger():
    for r in table('historical_episodes').itertuples():
        source=F[(F.target==r.target)&(F.horizon==r.horizon)&(F.origin==r.origin)&(F.model_id==r.model_id)].iloc[0]
        np.testing.assert_allclose([r.predicted_change,r.realized_change,r.error,r.interval_low,r.interval_high],[source.yhat,source.actual,source.error,source.interval_low,source.interval_high],atol=1e-10)
        assert r.cutoff==source.cutoff and r.calibration_n==source.calibration_n
