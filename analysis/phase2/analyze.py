"""Sequential, descriptive extensions using frozen forecasts only. No model fitting."""
from pathlib import Path
import argparse,hashlib,json,math,sys
import numpy as np
import pandas as pd
import yaml
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
RUN=ROOT/'artifacts/macrosignal-202611-v1'
TABLES=HERE/'tables';FIGURES=HERE/'figures';LOGS=HERE/'logs'
for p in [TABLES,FIGURES,LOGS]:p.mkdir(exist_ok=True)
TARGETS={'INDPRO':'Industrial production','CPIAUCSL':'Consumer prices','UNRATE':'Unemployment'}
GROUPS={1:'Output and income',2:'Labor market',3:'Housing',4:'Consumption / orders / inventories',5:'Money and credit',6:'Interest and exchange rates',7:'Prices',8:'Stock market'}
HORIZONS=[1,3,6,12]
DOMAINS=[f'domain_{i}' for i in range(1,9)]
BENCHMARKS=['ar','zero','both']
KEY=['target','horizon','origin','model_id']
EPS=1e-10
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'axes.titleweight':'bold','figure.facecolor':'white','axes.labelcolor':'#263e4c','text.color':'#153443','savefig.dpi':160})

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write_json(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False),encoding='utf-8')
def save_table(name,frame):frame.to_csv(TABLES/(name+'.csv'),index=False,float_format='%.15g')
def save_plot(name,fig):
    fig.savefig(FIGURES/(name+'.png'),bbox_inches='tight');fig.savefig(FIGURES/(name+'.svg'),bbox_inches='tight');plt.close(fig)
def emit(stage,value):
    write_json(LOGS/(stage+'.json'),value);print(json.dumps(value,indent=2,allow_nan=False))
def verify_inputs():
    freeze=json.loads((ROOT/'artifacts/forecast_freeze.json').read_text())
    for p,h in freeze['code_hashes'].items():assert digest(ROOT/p)==h,p
    manifest=json.loads((RUN/'run_manifest.json').read_text())
    assert digest(RUN/'forecasts.csv')==manifest['forecasts_sha256']
    assert digest(RUN/'experiment.yaml')==freeze['config_sha256']
    snapshot=HERE/'input_hashes.json'
    paths=sorted(p for d in ['artifacts','data','src','config'] for p in (ROOT/d).rglob('*') if p.is_file() and '__pycache__' not in p.parts and not any(part.endswith('.egg-info') for part in p.parts) and p.suffix!='.pyc' and not p.name.startswith(('candidate_','retry.')) and p.name!='index.html')
    hashes={p.relative_to(ROOT).as_posix():digest(p) for p in paths}
    if snapshot.exists():assert hashes==json.loads(snapshot.read_text()),'Protected input changed'
    else:write_json(snapshot,hashes)
    return manifest
def load_data():
    verify_inputs()
    allrows=pd.read_csv(RUN/'scored_forecasts.csv')
    latest=allrows[allrows.split=='latest'];assert len(latest)==156 and latest.actual.isna().all() and latest.error.isna().all()
    f=allrows[allrows.split=='test'].copy()
    assert len(f)==34476 and not f.duplicated(KEY).any() and f.status.eq('ok').all()
    assert np.isfinite(f[['actual','yhat','error']].to_numpy()).all()
    np.testing.assert_allclose(f.error,f.actual-f.yhat,atol=1e-12,rtol=1e-12)
    f['error']=f.actual-f.yhat
    origin_sets=f.groupby(['target','horizon','model_id']).origin.apply(lambda s:tuple(sorted(s)))
    assert origin_sets.map(len).eq(221).all() and len(set(origin_sets))==1
    assert f.groupby(['target','horizon','origin']).actual.nunique().eq(1).all()
    assert f[f.model_id=='zero'].yhat.eq(0).all()
    cfg=yaml.safe_load((RUN/'experiment.yaml').read_text())
    return f,cfg
def loss(values,metric):
    values=[float(x) for x in values]
    return math.sqrt(math.fsum(x*x for x in values)/len(values)) if metric=='rmse' else math.fsum(abs(x) for x in values)/len(values)

def benchmark():
    f,cfg=load_data();rows=[]
    for period,(lo,hi) in {'all':['0000-00','9999-12'],**cfg['periods']}.items():
        for (t,h,model),g in f[f.origin.between(lo,hi)].groupby(['target','horizon','model_id']):
            rows.append(dict(target=t,horizon=int(h),model_id=model,period=period,n=len(g),start=g.origin.min(),end=g.origin.max(),endpoint_start=g.endpoint.min(),endpoint_end=g.endpoint.max(),unit=g.unit.iloc[0],rmse=loss(g.error,'rmse'),mae=loss(g.error,'mae')))
    metrics=pd.DataFrame(rows);saved=pd.read_csv(RUN/'metrics.csv')
    keys=['target','horizon','model_id','period'];paired=metrics.merge(saved,on=keys,suffixes=('_new','_saved'),validate='one_to_one')
    assert len(paired)==len(metrics)==len(saved)==780
    for col in ['n','rmse','mae']:np.testing.assert_allclose(paired[col+'_new'],paired[col+'_saved'],atol=1e-10,rtol=1e-12)
    comparisons=[]
    for (t,h,period),g in metrics.groupby(['target','horizon','period']):
        indexed=g.set_index('model_id');assert g.n.nunique()==1
        for metric in ['rmse','mae']:
            ar=float(indexed.loc['ar',metric]);zero=float(indexed.loc['zero',metric])
            for benchmark_id,denominator in [('ar',ar),('zero',zero),('both',min(ar,zero))]:
                for r in g.itertuples():
                    value=float(getattr(r,metric))
                    comparisons.append(dict(target=t,horizon=int(h),period=period,metric=metric,benchmark=benchmark_id,model_id=r.model_id,n=r.n,model_loss=value,benchmark_loss=denominator,benchmark_selected=('ar' if ar<=zero else 'zero') if benchmark_id=='both' else benchmark_id,skill_pct=100*(1-value/denominator),improves=value<denominator-EPS))
    c=pd.DataFrame(comparisons);save_table('losses',metrics);save_table('comparisons',c)
    domains=c[c.model_id.isin(DOMAINS)]
    counts=domains.groupby(['period','metric','benchmark'],as_index=False).agg(positive=('improves','sum'),comparisons=('improves','size'));save_table('benchmark_counts',counts)
    target_counts=domains.groupby(['period','metric','benchmark','target'],as_index=False).agg(positive=('improves','sum'),comparisons=('improves','size'));save_table('benchmark_counts_by_target',target_counts)
    full=domains.query("period=='all' and metric=='rmse'")
    assert full.query("benchmark=='ar'").improves.sum()==48
    both=full.query("benchmark=='both' and improves")
    assert len(both)==8 and both.target.eq('CPIAUCSL').all()
    save_table('rmse_both_winners',both)
    fig,axes=plt.subplots(1,2,figsize=(10,4.1),sharey=True)
    for ax,metric in zip(axes,['rmse','mae']):
        q=counts[(counts.period=='all')&(counts.metric==metric)].set_index('benchmark').reindex(BENCHMARKS)
        bars=ax.bar(['AR','Zero change','Both baselines'],q.positive,color=['#698a95','#9b7a55','#126b87'],width=.6)
        ax.bar_label(bars,labels=[f'{int(v)}/96' for v in q.positive],padding=5,fontweight='bold');ax.set_ylim(0,100);ax.set_title(metric.upper());ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
    axes[0].set_ylabel('Domain comparisons with smaller error')
    fig.suptitle('The benchmark changes how often domain information helps',fontsize=14,y=1.04)
    fig.text(.5,-.04,'221 matched origins per comparison. Both = lower aggregate error of AR and zero, chosen retrospectively.',ha='center',fontsize=9)
    fig.tight_layout();save_plot('benchmark_sensitivity',fig)
    emit('01_benchmark',dict(verified_saved_metric_rows=len(paired),max_absolute_metric_difference=float(max((paired.rmse_new-paired.rmse_saved).abs().max(),(paired.mae_new-paired.mae_saved).abs().max())),test_forecasts=len(f),matched_origins=221,latest_excluded=156,full_test_counts=counts[counts.period=='all'].to_dict('records'),both_rmse_winners=both[['target','horizon','model_id','skill_pct']].to_dict('records'),note='Both is a retrospective lower aggregate benchmark loss, separately within target, horizon, period and metric; never a prospective selection rule.'))

def metric_sensitivity():
    f,cfg=load_data();m=pd.read_csv(TABLES/'losses.csv').query("period=='all'").copy()
    m['rank_rmse']=m.groupby(['target','horizon']).rmse.rank(method='min')
    m['rank_mae']=m.groupby(['target','horizon']).mae.rank(method='min')
    m['rank_change_mae_minus_rmse']=m.rank_mae-m.rank_rmse
    save_table('metric_rankings',m)
    winners=[];reversals=[];contributions=[];sensitivities=[];tops=[];period_diffs=[]
    for (t,h),g in m.groupby(['target','horizon']):
        rm=g.sort_values(['rmse','model_id']).iloc[0];ma=g.sort_values(['mae','model_id']).iloc[0]
        winners.append(dict(target=t,horizon=int(h),rmse_winner=rm.model_id,lowest_rmse=rm.rmse,mae_winner=ma.model_id,lowest_mae=ma.mae,same_winner=rm.model_id==ma.model_id,rank_correlation=float(g.rank_rmse.corr(g.rank_mae))))
        if rm.model_id!='zero' or ma.model_id in ['ar','zero']:continue
        z=g[g.model_id=='zero'].iloc[0]
        a=f[(f.target==t)&(f.horizon==h)&(f.model_id==ma.model_id)].copy()
        b=f[(f.target==t)&(f.horizon==h)&(f.model_id=='zero')][['origin','error']].rename(columns={'error':'zero_error'})
        pair=a.merge(b,on='origin',validate='one_to_one').sort_values('origin');assert len(pair)==221
        pair['squared_error']=pair.error**2;pair['zero_squared_error']=pair.zero_error**2
        pair['squared_error_gap']=pair.squared_error-pair.zero_squared_error
        pair['absolute_error_gap']=pair.error.abs()-pair.zero_error.abs()
        gap=float(pair.squared_error_gap.sum());assert gap>0 and pair.absolute_error_gap.mean()<0
        pair['origin_period']=''
        for period,(lo,hi) in cfg['periods'].items():pair.loc[pair.origin.between(lo,hi),'origin_period']=period
        assert pair.origin_period.ne('').all()
        pair['share_model_sse_pct']=100*pair.squared_error/pair.squared_error.sum()
        pair['share_net_sse_gap_pct']=100*pair.squared_error_gap/gap
        contributions.append(pair)
        top=pair.sort_values('squared_error_gap',ascending=False).head(3)
        tops.append(top)
        remaining=pair[~pair.origin.isin(top.origin)]
        sensitivities.append(dict(target=t,horizon=int(h),model_id=ma.model_id,excluded_origins=';'.join(top.origin),n_remaining=len(remaining),model_rmse=loss(remaining.error,'rmse'),zero_rmse=loss(remaining.zero_error,'rmse'),selection='three largest positive model-minus-zero squared-error contributions, post-hoc'))
        for period,gp in pair.groupby('origin_period'):
            period_diffs.append(dict(target=t,horizon=int(h),model_id=ma.model_id,origin_period=period,n=len(gp),model_sse=float(gp.squared_error.sum()),zero_sse=float(gp.zero_squared_error.sum()),net_sse_gap=float(gp.squared_error_gap.sum()),share_net_sse_gap_pct=float(100*gp.squared_error_gap.sum()/gap)))
        reversals.append(dict(target=t,horizon=int(h),mae_winner=ma.model_id,model_rmse=ma.rmse,zero_rmse=z.rmse,model_mae=ma.mae,zero_mae=z.mae,mae_skill_vs_zero_pct=100*(1-ma.mae/z.mae),rmse_skill_vs_zero_pct=100*(1-ma.rmse/z.rmse),top3_gap_share_pct=float(100*top.squared_error_gap.sum()/gap),top3_origins=';'.join(top.origin),top1_model_sse_share_pct=float(top.share_model_sse_pct.iloc[0]),top1_origin=top.origin.iloc[0]))
    w=pd.DataFrame(winners);r=pd.DataFrame(reversals)
    save_table('metric_winners',w);save_table('metric_reversals',r)
    for name,parts in [('metric_error_contributions',contributions),('metric_top_contributions',tops)]:save_table(name,pd.concat(parts,ignore_index=True) if parts else pd.DataFrame())
    save_table('metric_gap_by_period',pd.DataFrame(period_diffs));save_table('metric_omission_sensitivity',pd.DataFrame(sensitivities))
    if len(r):
        # Prefer the short unemployment horizon if it is a verified reversal; otherwise use the largest RMSE penalty.
        pick=r[(r.target=='UNRATE')&(r.horizon==1)]
        selected=pick.iloc[0] if len(pick) else r.sort_values('rmse_skill_vs_zero_pct').iloc[0]
        paired=pd.concat(contributions);p=paired[(paired.target==selected.target)&(paired.horizon==selected.horizon)]
        fig,axes=plt.subplots(1,2,figsize=(10.8,4.3))
        labels=['Zero change',GROUPS[int(selected.mae_winner.split('_')[1])] if selected.mae_winner.startswith('domain_') else selected.mae_winner]
        for ax,metric in zip(axes,['mae','rmse']):
            vals=[float(selected['zero_'+metric]),float(selected['model_'+metric])]
            bars=ax.bar(labels,vals,color=['#9b7a55','#126b87'],width=.55);ax.bar_label(bars,fmt='%.3f',padding=5)
            ax.set_ylim(0,max(vals)*1.23);ax.set_title(metric.upper()+' (smaller is better)');ax.set_ylabel(p.unit.iloc[0]);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
        fig.suptitle(f"{TARGETS[selected.target]}, h={selected.horizon}: the preferred model depends on the loss",fontsize=13,y=1.04)
        fig.text(.5,-.03,'Same 221 origins in both panels. Squaring errors increases the influence of large misses.',ha='center',fontsize=9)
        fig.tight_layout();save_plot('metric_reversal',fig)
        top=p.sort_values('squared_error_gap',ascending=False).head(5).copy()
        vals=list(top.squared_error_gap)+[float(p.loc[~p.origin.isin(top.origin),'squared_error_gap'].sum())]
        labels=list(top.origin)+['Other 216 origins']
        fig,ax=plt.subplots(figsize=(10,4.5));bars=ax.barh(labels,vals,color=['#ad4b22' if v>0 else '#126b87' for v in vals]);ax.invert_yaxis();ax.axvline(0,color='#647781',lw=.8)
        ax.bar_label(bars,fmt='%.1f',padding=5);ax.margins(x=.15);ax.set_xlabel('Sum of squared error: factor model minus zero change (squared target units)')
        ax.set_title(f"{TARGETS[selected.target]}, h={selected.horizon}: which origins explain the RMSE penalty?",fontsize=13)
        fig.text(.5,-.02,'Positive values hurt the factor comparison. Origins selected retrospectively; all remain in the primary evaluation.',ha='center',fontsize=9)
        fig.tight_layout();save_plot('error_gap_origins',fig)
    emit('02_metric',dict(tasks=len(w),different_winners=int((~w.same_winner).sum()),zero_rmse_factor_mae_tasks=len(r),winners=w.to_dict('records'),reversals=r.to_dict('records'),omission_diagnostics=sensitivities,note='Ranking and influential-origin selections are retrospective; no rows removed from the original evaluation.'))

def horizon_patterns():
    f,cfg=load_data();c=pd.read_csv(TABLES/'comparisons.csv').query("period=='all'")
    domain=c[c.model_id.isin(DOMAINS)];rows=[]
    for (t,model,metric,bm),g in domain.groupby(['target','model_id','metric','benchmark']):
        g=g.set_index('horizon').reindex(HORIZONS)
        skills=g.skill_pct.to_numpy()
        rows.append(dict(target=t,model_id=model,domain=GROUPS[int(model.split('_')[1])],metric=metric,benchmark=bm,positive_horizons=int((skills>EPS).sum()),negative_horizons=int((skills<-EPS).sum()),changes_sign=bool((skills>EPS).any() and (skills<-EPS).any()),min_skill_pct=float(skills.min()),max_skill_pct=float(skills.max()),**{f'skill_h{h}':float(g.loc[h,'skill_pct']) for h in HORIZONS}))
    signs=pd.DataFrame(rows);save_table('horizon_patterns',signs)
    counts=domain.groupby(['target','metric','benchmark','horizon'],as_index=False).agg(positive=('improves','sum'),comparisons=('improves','size'));save_table('horizon_counts',counts)
    m=pd.read_csv(TABLES/'losses.csv').query("period=='all'");global_rows=[];ranks=[]
    for (t,h),g in m.groupby(['target','horizon']):
        ix=g.set_index('model_id');dm=g[g.model_id.isin(DOMAINS)]
        for metric in ['rmse','mae']:
            for row in dm.itertuples():ranks.append(dict(target=t,horizon=int(h),model_id=row.model_id,metric=metric,rank=float(dm[metric].rank(method='min').loc[row.Index])))
            winner=dm.sort_values([metric,'model_id']).iloc[0]
            for model in ['global1','global3','joint8']:
                value=float(ix.loc[model,metric]);ar=float(ix.loc['ar',metric]);zero=float(ix.loc['zero',metric])
                global_rows.append(dict(target=t,horizon=int(h),model_id=model,metric=metric,loss=value,ar_skill_pct=100*(1-value/ar),zero_skill_pct=100*(1-value/zero),both_skill_pct=100*(1-value/min(ar,zero)),domains_outperformed=int((dm[metric]>value+EPS).sum()),best_domain=winner.model_id,best_domain_loss=float(winner[metric]),beats_best_domain=value<float(winner[metric])-EPS))
    global_table=pd.DataFrame(global_rows);rank_table=pd.DataFrame(ranks);save_table('global_domain_comparison',global_table);save_table('domain_rankings',rank_table)
    rank_corr=[]
    for (t,metric),g in rank_table.groupby(['target','metric']):
        p=g.pivot(index='model_id',columns='horizon',values='rank');rank_corr.append(dict(target=t,metric=metric,h1_h12_rank_correlation=float(p[1].corr(p[12]))))
    save_table('horizon_rank_correlations',pd.DataFrame(rank_corr))
    assoc=[]
    for (t,h),g in f.groupby(['target','horizon']):
        ar=g[g.model_id=='ar'].set_index('origin').sort_index()
        for model in DOMAINS+['global3']:
            d=g[g.model_id==model].set_index('origin').reindex(ar.index)
            assoc.append(dict(target=t,horizon=int(h),model_id=model,error_correlation=float(d.error.corr(ar.error)),rms_prediction_difference_over_ar_rmse=loss(d.yhat-ar.yhat,'rmse')/loss(ar.error,'rmse')))
    associations=pd.DataFrame(assoc);save_table('forecast_error_associations',associations)
    from matplotlib.colors import LinearSegmentedColormap,TwoSlopeNorm
    cmap=LinearSegmentedColormap.from_list('skill',['#ad4b22','#faf8f3','#126b87'])
    fig,axes=plt.subplots(1,3,figsize=(14,5.4),sharey=True)
    for ax,t in zip(axes,TARGETS):
        vals=domain[(domain.target==t)&(domain.metric=='rmse')&(domain.benchmark=='ar')].pivot(index='model_id',columns='horizon',values='skill_pct').reindex(index=DOMAINS,columns=HORIZONS)
        im=ax.imshow(vals,cmap=cmap,norm=TwoSlopeNorm(vmin=-30,vcenter=0,vmax=30),aspect='auto')
        ax.set_title(TARGETS[t]);ax.set_xticks(range(4),[str(h) for h in HORIZONS]);ax.set_xlabel('Forecast horizon (months)')
        ax.set_yticks(range(8),[GROUPS[i] for i in range(1,9)])
        for i in range(8):
            for j in range(4):
                v=vals.iloc[i,j];ax.text(j,i,f'{v:+.2f}',ha='center',va='center',fontsize=9,color='white' if abs(v)>18 else '#153443')
    fig.subplots_adjust(left=.23,right=.90,wspace=.10,bottom=.18,top=.86)
    cb=fig.colorbar(im,cax=fig.add_axes([.92,.22,.014,.57]));cb.set_label('AR-relative RMSE improvement (%)')
    fig.suptitle('Horizon patterns depend on the forecasting target',fontsize=15,y=.96)
    fig.text(.5,.04,'Common scale: -30% to +30%. All cells use the same 221 origins. Descriptive comparisons; small positives remain pale.',ha='center',fontsize=9)
    save_plot('horizon_atlas',fig)
    fig,axes=plt.subplots(1,3,figsize=(11.7,4.3),sharey=True)
    for ax,t in zip(axes,TARGETS):
        for model,label,color in [('global3','Global3','#153443'),('zero','Zero change','#9b7a55'),('best','Best domain (retrospective)','#126b87')]:
            vals=[]
            for h in HORIZONS:
                q=c[(c.target==t)&(c.horizon==h)&(c.metric=='rmse')&(c.benchmark=='ar')]
                vals.append(float(q[q.model_id.isin(DOMAINS)].skill_pct.max()) if model=='best' else float(q[q.model_id==model].skill_pct.iloc[0]))
            ax.plot(range(4),vals,marker='o',color=color,label=label)
        ax.axhline(0,lw=.8,color='#70818a',ls='--');ax.set_title(TARGETS[t]);ax.set_xticks(range(4),HORIZONS);ax.set_xlabel('Horizon (months)');ax.set_ylim(-70,40);ax.grid(axis='y',alpha=.13)
    axes[0].set_ylabel('RMSE improvement relative to AR (%)')
    handles,labels=axes[0].get_legend_handles_labels();fig.legend(handles,labels,ncol=3,loc='lower center',bbox_to_anchor=(.5,-.06),frameon=False)
    fig.suptitle('Global factors do not dominate the domain models or simple baselines',fontsize=14,y=1.03);fig.tight_layout();save_plot('global_horizons',fig)
    ar_rmse=signs.query("metric=='rmse' and benchmark=='ar'")
    summary=[]
    for t,g in ar_rmse.groupby('target'):
        summary.append(dict(target=t,positive_all_horizons=g[g.positive_horizons==4].domain.tolist(),negative_all_horizons=g[g.negative_horizons==4].domain.tolist(),sign_changes=g[g.changes_sign].domain.tolist()))
    emit('03_horizon',dict(rmse_ar_patterns=summary,rmse_horizon_counts=counts.query("metric=='rmse' and benchmark=='ar'").to_dict('records'),rank_correlations=rank_corr,global3_rmse=global_table.query("model_id=='global3' and metric=='rmse'").to_dict('records'),domain_error_correlation_range=[float(associations[associations.model_id.isin(DOMAINS)].error_correlation.min()),float(associations[associations.model_id.isin(DOMAINS)].error_correlation.max())],note='A best domain is selected retrospectively within each task. Rank correlation is descriptive for eight domains, not a significance test.'))

def temporal_stability():
    f,cfg=load_data();c=pd.read_csv(TABLES/'comparisons.csv');period_names=list(cfg['periods'])
    d=c[c.model_id.isin(DOMAINS)&c.period.ne('all')];rows=[]
    for (t,h,model,metric,bm),g in d.groupby(['target','horizon','model_id','metric','benchmark']):
        assert len(g)==4
        rows.append(dict(target=t,horizon=int(h),model_id=model,metric=metric,benchmark=bm,positive_periods=int((g.skill_pct>EPS).sum()),negative_periods=int((g.skill_pct<-EPS).sum()),changes_sign=bool((g.skill_pct>EPS).any() and (g.skill_pct<-EPS).any()),minimum_skill_pct=float(g.skill_pct.min()),maximum_skill_pct=float(g.skill_pct.max())))
    stability=pd.DataFrame(rows);save_table('period_stability',stability)
    # Independently recompute each saved rolling row from its original 36 errors.
    roll=[]
    for (t,h),task in f.groupby(['target','horizon']):
        ar=task[task.model_id=='ar'].set_index('origin').sort_index();zero=task[task.model_id=='zero'].set_index('origin').reindex(ar.index)
        for model,g in task.groupby('model_id'):
            g=g.set_index('origin').reindex(ar.index)
            for end in range(35,len(g)):
                window=g.iloc[end-35:end+1];a=ar.iloc[end-35:end+1];z=zero.iloc[end-35:end+1]
                r=dict(target=t,horizon=int(h),model_id=model,window_start=window.index[0],window_end=window.index[-1],n=36,first_endpoint_mature_month=window.endpoint.max(),calendar_months=pd.Period(window.index[-1],'M').ordinal-pd.Period(window.index[0],'M').ordinal+1)
                assert r['first_endpoint_mature_month']==str(pd.Period(r['window_end'],'M')+h)
                for metric in ['rmse','mae']:
                    value=loss(window.error,metric);base=loss(a.error,metric);zz=loss(z.error,metric)
                    r.update({metric:value,'ar_'+metric:base,'zero_'+metric:zz,'ar_skill_'+metric:100*(1-value/base),'zero_skill_'+metric:100*(1-value/zz),'both_skill_'+metric:100*(1-value/min(base,zz))})
                roll.append(r)
    rolling=pd.DataFrame(roll);save_table('rolling_verified',rolling)
    saved=pd.read_csv(RUN/'rolling_metrics.csv');keys=['target','horizon','model_id','window_start','window_end']
    check=saved.merge(rolling,on=keys,suffixes=('_saved','_new'),validate='one_to_one');assert len(check)==len(saved)==len(rolling)==29016
    for saved_name,new_name in [('rmse_saved','rmse_new'),('baseline_rmse','ar_rmse'),('skill_pct','ar_skill_rmse')]:np.testing.assert_allclose(check[saved_name],check[new_name],atol=1e-10,rtol=1e-11)
    # An endpoint-mature view is only a timing correction within the revised-data convention.
    examples=[]
    q=rolling.query("target=='UNRATE' and horizon==12 and model_id=='global3'")
    for asof in ['2009-12','2010-12','2020-04','2021-04','2023-01','2025-08','2026-09']:
        observed=q[q.first_endpoint_mature_month<=asof].sort_values('window_end')
        concurrent=q[q.window_end==asof]
        r=dict(asof=asof,target='UNRATE',horizon=12,model_id='global3',status='available' if len(observed) else 'insufficient matured test windows',retrospective_origin_window_skill_pct=float(concurrent.ar_skill_rmse.iloc[0]) if len(concurrent) else None)
        if len(observed):
            last=observed.iloc[-1];r.update(window_start=last.window_start,window_end=last.window_end,latest_endpoint=last.first_endpoint_mature_month,available_skill_pct=float(last.ar_skill_rmse))
        examples.append(r)
    save_table('rolling_maturity_examples',pd.DataFrame(examples))
    # Concentration keeps target units separate; shares are within a single model/task.
    concentration=[];period_shares=[]
    for (t,h,model),g in f.groupby(['target','horizon','model_id']):
        g=g.assign(squared=g.error**2,absolute=g.error.abs());worst=g.sort_values(['squared','origin'],ascending=[False,True]);sse=float(g.squared.sum());sae=float(g.absolute.sum())
        concentration.append(dict(target=t,horizon=int(h),model_id=model,n=len(g),top_origin=worst.origin.iloc[0],top_endpoint=worst.endpoint.iloc[0],top_error=float(worst.error.iloc[0]),top_1_sse_pct=100*float(worst.squared.iloc[:1].sum())/sse,top_3_sse_pct=100*float(worst.squared.iloc[:3].sum())/sse,top_5_sse_pct=100*float(worst.squared.iloc[:5].sum())/sse,top_5_origins=';'.join(worst.origin.iloc[:5])))
        for period,(lo,hi) in cfg['periods'].items():
            p=g[g.origin.between(lo,hi)]
            period_shares.append(dict(target=t,horizon=int(h),model_id=model,period=period,n=len(p),origin_share_pct=100*len(p)/len(g),squared_error_share_pct=100*float(p.squared.sum())/sse,absolute_error_share_pct=100*float(p.absolute.sum())/sae))
    concentration=pd.DataFrame(concentration);shares=pd.DataFrame(period_shares);save_table('error_concentration',concentration);save_table('error_period_shares',shares)
    sensitivity=[];omitted=[]
    for (t,h),task in f.groupby(['target','horizon']):
        ar=task[task.model_id=='ar'].assign(abs_error=lambda x:x.error.abs()).sort_values(['abs_error','origin'],ascending=[False,True])
        scenarios={f'omit_AR_top_{k}':set(ar.origin.iloc[:k]) for k in [1,3,5]}
        scenarios['omit_2020_2021_origins']=set(task.loc[task.origin.between('2020-01','2021-12'),'origin'])
        scenarios['omit_2020_04_origin']={'2020-04'}
        for scenario,dates in scenarios.items():
            keep=task[~task.origin.isin(dates)]
            omitted.append(dict(target=t,horizon=int(h),scenario=scenario,omitted_origins=';'.join(sorted(dates)),n_remaining=keep.origin.nunique()))
            for metric in ['rmse','mae']:
                values={model:loss(g.error,metric) for model,g in keep.groupby('model_id')}
                for model,value in values.items():
                    sensitivity.append(dict(target=t,horizon=int(h),scenario=scenario,metric=metric,model_id=model,n=keep.origin.nunique(),loss=value,ar_skill_pct=100*(1-value/values['ar']),zero_skill_pct=100*(1-value/values['zero']),both_skill_pct=100*(1-value/min(values['ar'],values['zero']))))
    sensitivity=pd.DataFrame(sensitivity);save_table('influence_sensitivity',sensitivity);save_table('influence_omitted_origins',pd.DataFrame(omitted))
    sensitivity_counts=sensitivity[sensitivity.model_id.isin(DOMAINS)].groupby(['scenario','metric'],as_index=False).agg(ar_positive=('ar_skill_pct',lambda x:int((x>EPS).sum())),both_positive=('both_skill_pct',lambda x:int((x>EPS).sum())),comparisons=('model_id','size'));save_table('influence_counts',sensitivity_counts)
    # Retrospective illustrative cases, with transparent success selection rules.
    episodes=[]
    specifications=[('production_recovery_failure','INDPRO',12,'domain_8','2020-04',None),('labor_metric_failure','UNRATE',12,'domain_2','2020-04',None),('price_short_horizon_relative_gain','CPIAUCSL',1,'domain_8',None,'2007-2009'),('price_long_horizon_relative_gain','CPIAUCSL',12,'domain_3',None,'2022-onward')]
    for eid,t,h,model,origin,period in specifications:
        task=f[(f.target==t)&(f.horizon==h)];piv=task.pivot(index='origin',columns='model_id',values='error').abs()
        advantage=piv[['ar','zero']].min(axis=1)-piv[model]
        if origin is None:
            lo,hi=cfg['periods'][period];candidates=advantage[advantage.index.to_series().between(lo,hi)]
            origin=candidates.idxmax();assert candidates.max()>0
            selection=f'largest absolute-error reduction versus better individual baseline for fixed target/horizon/model within {period}; retrospective'
        else:selection='specified recorded failure, selected after full-test inspection'
        for r in task[(task.origin==origin)&task.model_id.isin([model,'ar','zero'])].itertuples():
            episodes.append(dict(episode=eid,target=t,horizon=h,origin=origin,endpoint=r.endpoint,cutoff=r.cutoff,model_id=r.model_id,y_origin=r.y_origin,predicted_change=r.yhat,realized_change=r.actual,error=r.error,interval_low=r.interval_low,interval_high=r.interval_high,calibration_n=r.calibration_n,unit=r.unit,selected_model=model,selected_model_abs_error_advantage=float(advantage.loc[origin]),selection=selection))
    episode_table=pd.DataFrame(episodes);save_table('historical_episodes',episode_table)
    # Two complementary temporal views, without treating origin dates as outcome availability.
    q=c[(c.target=='UNRATE')&(c.horizon==12)&(c.model_id=='global3')&(c.metric=='rmse')&(c.period!='all')]
    fig,ax=plt.subplots(figsize=(10,4.6));x=np.arange(4)
    for offset,bm,label,color in [(-.18,'ar','Compared with AR','#126b87'),(.18,'both','Compared with both baselines','#9b7a55')]:
        vals=q[q.benchmark==bm].set_index('period').reindex(period_names).skill_pct
        bars=ax.bar(x+offset,vals,.35,label=label,color=color);ax.bar_label(bars,fmt='%+.1f%%',padding=4,fontsize=9)
    ax.axhline(0,color='#647781',lw=.8);ax.set_xticks(x,['2007–2009\n36 origins','2010–2019\n120 origins','2020–2021\n24 origins','2022 onward\n41 origins']);ax.set_ylabel('RMSE improvement (%)');ax.set_title('Global3 unemployment at 12 months: the period changes the conclusion');ax.legend(frameon=False,loc='lower left');ax.margins(y=.28);ax.grid(axis='y',alpha=.12);ax.set_axisbelow(True)
    fig.text(.5,-.02,'Periods select forecast origins. Outcomes can extend into later periods. Both-baseline choice is retrospective.',ha='center',fontsize=9);fig.tight_layout();save_plot('temporal_periods',fig)
    q=rolling.query("target=='UNRATE' and horizon==12 and model_id=='global3'").sort_values('window_end')
    fig,ax=plt.subplots(figsize=(11,4.5));ax.plot(pd.to_datetime(q.window_end),q.ar_skill_rmse,color='#aab7be',ls='--',label='Dated at last forecast origin (retrospective)');ax.plot(pd.to_datetime(q.first_endpoint_mature_month),q.ar_skill_rmse,color='#126b87',label='Dated when all endpoints have matured')
    ax.axhline(0,color='#647781',lw=.7);ax.set_ylabel('36-origin RMSE improvement vs AR (%)');ax.set_xlabel('Month');ax.set_title('The same 12-month forecast window is evaluable twelve months later');ax.grid(alpha=.12)
    handles,labels=ax.get_legend_handles_labels();fig.legend(handles,labels,ncol=2,frameon=False,loc='lower center',bbox_to_anchor=(.5,-.045),fontsize=9)
    fig.text(.5,-.095,'Global3 unemployment. This corrects endpoint timing within revised data; historical release lags remain unmodeled.',ha='center',fontsize=9);fig.tight_layout();save_plot('rolling_maturity',fig)
    fig,axes=plt.subplots(1,3,figsize=(11,4.4),sharey=True)
    for ax,t in zip(axes,TARGETS):
        for model,label,color in [('ar','AR','#153443'),('zero','Zero change','#9b7a55'),('global3','Global3','#126b87')]:
            vals=concentration[(concentration.target==t)&(concentration.model_id==model)].set_index('horizon').reindex(HORIZONS).top_1_sse_pct
            ax.plot(range(4),vals,marker='o',color=color,label=label)
        ax.set_title(TARGETS[t]);ax.set_xticks(range(4),HORIZONS);ax.set_xlabel('Horizon (months)');ax.set_ylim(0,100);ax.grid(axis='y',alpha=.12)
    axes[0].set_ylabel('Squared error from the single largest miss (%)');handles,labels=axes[0].get_legend_handles_labels();fig.legend(handles,labels,ncol=3,loc='lower center',bbox_to_anchor=(.5,-.04),frameon=False);fig.suptitle('A small number of forecasts can dominate squared-error loss',fontsize=14,y=1.04);fig.tight_layout();save_plot('error_concentration',fig)
    ar_st=stability.query("metric=='rmse' and benchmark=='ar'");both_st=stability.query("metric=='rmse' and benchmark=='both'")
    emit('04_temporal',dict(saved_rolling_rows_verified=len(check),max_rolling_skill_difference=float((check.skill_pct-check.ar_skill_rmse).abs().max()),rolling_calendar_months=[int(rolling.calendar_months.min()),int(rolling.calendar_months.max())],rmse_domain_sign_changes_vs_ar=int(ar_st.changes_sign.sum()),rmse_domain_positive_all_periods_vs_ar=int((ar_st.positive_periods==4).sum()),rmse_domain_sign_changes_vs_both=int(both_st.changes_sign.sum()),rmse_domain_positive_all_periods_vs_both=int((both_st.positive_periods==4).sum()),global3_unrate_h12_periods=c.query("target=='UNRATE' and horizon==12 and model_id=='global3' and metric=='rmse' and benchmark=='ar' and period!='all'")[['period','n','skill_pct']].to_dict('records'),largest_concentrations=concentration.nlargest(5,'top_1_sse_pct').to_dict('records'),sensitivity_counts=sensitivity_counts.to_dict('records'),rolling_maturity_examples=examples,episodes=episode_table[episode_table.model_id==episode_table.selected_model].to_dict('records'),note='All exclusions are post-hoc influence diagnostics on common origin sets. Full-test scores, the model specification and frozen forecasts remain unchanged.'))

if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['benchmark','metric','horizon','temporal']);args=p.parse_args()
    {'benchmark':benchmark,'metric':metric_sensitivity,'horizon':horizon_patterns,'temporal':temporal_stability}[args.stage]()
    verify_inputs()
