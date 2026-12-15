import pandas as pd
from macrosignal.backtest import load_engine,save_fits
from macrosignal.common import ROOT
from macrosignal.transforms import labels
e=load_engine(); rows=[];diags=[]
for origin in ['2000-01','2003-01','2005-12']:
    for h in [1,12]:
        r,d,_=e.fold('INDPRO',h,origin,['ar','domain_1','domain_2','zero']); rows+=r; diags+=d
out=ROOT/'artifacts/pilot'; out.mkdir(parents=True,exist_ok=True)
f=pd.DataFrame(rows);f.to_csv(out/'forecasts.csv',index=False)
pd.DataFrame(diags).to_csv(out/'fit_diagnostics.csv',index=False);save_fits(e,out)
f['actual']=[labels(e.raw[r.target],r.target,r.horizon).loc[r.origin] for r in f.itertuples()];f['error']=f.actual-f.yhat
f.to_csv(out/'scored_forecasts.csv',index=False)
print(f[['origin','horizon','model_id','cutoff','n_train','yhat','actual','error']].to_string(index=False))
print(f.groupby(['horizon','model_id']).error.agg(rmse=lambda s:(s.pow(2).mean())**.5,mae=lambda s:s.abs().mean()).to_string())
