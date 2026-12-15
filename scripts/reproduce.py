"""Reproduce the frozen design under new IDs and compare the resulting evidence."""
import argparse,subprocess,sys
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--prefix',required=True);a=p.parse_args()
if not a.prefix.replace('-','').replace('_','').isalnum():p.error('Use a simple letters/digits/dashes prefix.')
dev=a.prefix+'-development';test=a.prefix+'-test'
if any((ROOT/'artifacts'/n).exists() for n in [dev,test]):p.error('Run IDs already exist; choose a new prefix.')
for args in [['restore_sources.py','--check'],['audit.py'],['prepare.py'],['backtest.py','--run-id',dev,'--split','development'],['evaluate.py','--run',dev],['backtest.py','--run-id',test,'--split','test'],['evaluate.py','--run',test,'--development',dev]]:
    print('\nRunning:',*args,flush=True);subprocess.run([sys.executable,str(ROOT/'scripts'/args[0]),*args[1:]],cwd=ROOT,check=True)
for original,replica in [('development-final',dev),('macrosignal-202611-v1',test)]:
    for filename in ['forecasts.csv','scored_forecasts.csv','metrics.csv','factor_fits.csv','factor_weights.csv','fit_diagnostics.csv','rolling_metrics.csv']:
        first=ROOT/'artifacts'/original/filename;second=ROOT/'artifacts'/replica/filename
        if not first.read_text().strip(): assert not second.read_text().strip();continue
        before=pd.read_csv(first).drop(columns=['run_id'],errors='ignore');after=pd.read_csv(second).drop(columns=['run_id'],errors='ignore')
        pd.testing.assert_frame_equal(before,after,check_exact=False,atol=1e-10,rtol=1e-12)
        print('MATCH',original,filename,len(before),flush=True)
print('PASS: reproduced scientific evidence agrees with the submitted run.')
