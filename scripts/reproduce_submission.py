"""Run the existing research scripts in isolated copies and compare their outputs.

This regenerates the unchanged design for verification. It never replaces the
submitted fits, modifies the source checkout, downloads data or tunes models.
"""
import argparse,hashlib,json,os,platform,shutil,subprocess,sys,time
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    output=a.output.resolve()
    if output==ROOT or ROOT in output.parents:p.error('Choose a new directory outside the submitted project.')
    if output.exists():p.error('Output already exists; choose a new directory. Nothing is overwritten.')
    guard=json.loads((ROOT/'analysis/phase2/input_hashes.json').read_text())
    before={name:sha(ROOT/name) for name in guard};assert before==guard,'Submitted scientific input mismatch'
    frozen_code=json.loads((ROOT/'artifacts/forecast_freeze.json').read_text())['code_hashes']
    assert {name:sha(ROOT/name) for name in frozen_code}==frozen_code,'Frozen code mismatch'
    output.mkdir(parents=True);start=time.perf_counter();steps=[]
    receipt={'passed':False,'python':platform.python_version(),'platform':platform.system(),'protected_files':len(guard),'original_experiment_tables':14,'phase2_tables':[],'tolerances':{'atol':1e-10,'rtol':1e-12},'steps':steps,'scope':'Regeneration of the fixed specification in isolated copies; no new model selection or replacement of submitted fits.'}
    def copy_file(rel,dest):
        target=dest/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/rel,target)
    def run(args,cwd,label):
        env=os.environ.copy();env['PYTHONPATH']=str(cwd/'src');env['PYTHONUTF8']='1'
        for key in ['OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS']:env[key]='1'
        t=time.perf_counter();print('Running',label,flush=True)
        with (output/(label+'.log')).open('w',encoding='utf-8') as log:
            process=subprocess.run([sys.executable,*args],cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT)
        steps.append({'stage':label,'command':[Path(sys.executable).name,*args],'seconds':round(time.perf_counter()-t,3),'returncode':process.returncode})
        if process.returncode:raise RuntimeError(f'{label} failed; inspect {output/(label+".log")}')
        print('Passed',label,steps[-1]['seconds'],'seconds',flush=True)
    try:
        # Two roots keep the original 71-file Phase II guard meaningful. New
        # reproduction run IDs exist only in the forecasting copy.
        forecast=output/'forecasting';analysis=output/'descriptive'
        for dest in [forecast,analysis]:
            # Phase II also checks original script hashes outside the 71-file
            # data/config/src/artifact inventory. Preserve that complete guard.
            for rel in sorted(set(guard)|set(frozen_code)):copy_file(rel,dest)
            (dest/'docs').mkdir(exist_ok=True)
        for source in (ROOT/'scripts').glob('*.py'):copy_file(source.relative_to(ROOT),forecast)
        run(['scripts/reproduce.py','--prefix','replica'],forecast,'01_frozen_experiment')
        for rel in ['analysis/phase2/input_hashes.json','analysis/phase2/analyze.py']:
            copy_file(rel,analysis)
        for stage in ['benchmark','metric','horizon','temporal']:
            run(['analysis/phase2/analyze.py',stage],analysis,'02_phase2_'+stage)
        expected=sorted((ROOT/'analysis/phase2/tables').glob('*.csv'))
        produced=sorted((analysis/'analysis/phase2/tables').glob('*.csv'))
        assert [x.name for x in expected]==[x.name for x in produced],'Phase II table inventory mismatch'
        for source,replica in zip(expected,produced):
            x=pd.read_csv(source);y=pd.read_csv(replica)
            pd.testing.assert_frame_equal(x,y,check_exact=False,atol=1e-10,rtol=1e-12)
            receipt['phase2_tables'].append({'file':source.name,'rows':len(x),'byte_identical':sha(source)==sha(replica)})
        receipt['passed']=True
    finally:
        receipt['submitted_hashes_unchanged']={name:sha(ROOT/name) for name in guard}==before
        receipt['frozen_code_hashes_unchanged']={name:sha(ROOT/name) for name in frozen_code}==frozen_code
        receipt['passed']=receipt['passed'] and receipt['submitted_hashes_unchanged'] and receipt['frozen_code_hashes_unchanged']
        receipt['elapsed_seconds']=round(time.perf_counter()-start,3)
        (output/'reproduction_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
        assert receipt['submitted_hashes_unchanged'],'Submitted files changed'
        assert receipt['frozen_code_hashes_unchanged'],'Frozen code changed'
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
