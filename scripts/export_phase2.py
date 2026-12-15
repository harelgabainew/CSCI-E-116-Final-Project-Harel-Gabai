"""Export approved saved-table evidence. No forecasts are fitted or changed."""
import hashlib
import json
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'analysis/phase2'
protected = json.loads((source / 'input_hashes.json').read_text())
for name, expected in protected.items():
    assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == expected, name
tables = {}
hashes = {}
for name in ['comparisons', 'rolling_verified', 'historical_episodes', 'influence_sensitivity']:
    path = source / 'tables' / f'{name}.csv'
    frame = pd.read_csv(path)
    tables[name] = {'columns': list(frame.columns), 'rows': json.loads(frame.to_json(orient='values', double_precision=15))}
    hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
result = {'tables': tables, 'source_hashes': hashes, 'protected_inputs': len(protected)}
out = ROOT / 'frontend/public/data/phase2.json'
out.write_text(json.dumps(result, separators=(',', ':'), allow_nan=False), encoding='utf-8')
receipt = {'passed': True, 'protected_inputs': len(protected), 'tables': {k: len(v['rows']) for k,v in tables.items()}, 'bytes': out.stat().st_size, 'sha256': hashlib.sha256(out.read_bytes()).hexdigest(), 'source_hashes': hashes, 'model_refits': 0}
reference = json.loads((ROOT / 'docs/phase2_export_validation.json').read_text())
if receipt != reference:
    raise ValueError('Static export differs from the reference receipt. Check input files and dependency versions.')
print(json.dumps(receipt, indent=2))
