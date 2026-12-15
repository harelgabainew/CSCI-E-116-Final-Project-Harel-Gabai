"""Lossless JSON whitespace removal; values and scientific artifacts are unchanged."""
import json
from macrosignal.common import ROOT
p=ROOT/'frontend/public/data'
before=after=0
for f in p.rglob('*.json'):
    before+=f.stat().st_size
    data=json.loads(f.read_text())
    f.write_text(json.dumps(data,separators=(',',':'),ensure_ascii=False,allow_nan=False),encoding='utf-8')
    after+=f.stat().st_size
print('JSON bytes before/after:',before,after,'main JSON bytes:',(p/'research.json').stat().st_size)
