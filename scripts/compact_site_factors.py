"""Losslessly encode factor histories as [month, score] rows for bounded hosting."""
import argparse,copy,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('--source',type=Path,required=True)
p.add_argument('--target',type=Path,required=True)
p.add_argument('--receipt',type=Path,required=True)
a=p.parse_args();a.target.mkdir(parents=True,exist_ok=True)
before=after=histories=0;checks=[]
for i,path in enumerate(sorted(a.source.glob('*.json'))):
    original=json.loads(path.read_text(encoding='utf-8'))
    compact=copy.deepcopy(original)
    for component in compact['components']:
        component['history']=[[r['month'],r['score']] for r in component['history']]
        histories+=len(component['history'])
    payload=json.dumps(compact,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
    restored=json.loads(payload)
    for component in restored['components']:
        component['history']=[dict(month=r[0],score=r[1]) for r in component['history']]
    assert restored==original,path.name
    (a.target/path.name).write_bytes(payload)
    before+=path.stat().st_size;after+=len(payload)
    checks.append(hashlib.sha256(payload).hexdigest())
    if i%2000==0:print('Verified factor files:',i,flush=True)
receipt=dict(passed=True,files=len(checks),history_rows=histories,source_bytes=before,hosted_bytes=after,
             saved_bytes=before-after,all_decoded_values_equal=True,rounding=False,model_refits=0,
             encoding='Only history records change from objects to [month, score] arrays; all fields and numeric values are preserved.',
             encoded_file_hash_digest=hashlib.sha256(''.join(checks).encode()).hexdigest())
a.receipt.write_text(json.dumps(receipt,indent=2),encoding='utf-8',newline='\n')
print(json.dumps(receipt,indent=2))
