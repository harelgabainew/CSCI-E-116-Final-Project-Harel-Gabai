import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GROUPS = {1: 'Output and income', 2: 'Labor market', 3: 'Housing',
          4: 'Consumption, orders and inventories', 5: 'Money and credit',
          6: 'Interest and exchange rates', 7: 'Prices', 8: 'Stock market'}
TARGETS = {'INDPRO': {'name': 'Industrial production', 'unit': '% log points', 'level_unit': 'Index, 2022=100'},
           'CPIAUCSL': {'name': 'Consumer prices', 'unit': '% log points', 'level_unit': 'Index, 1982-84=100'},
           'UNRATE': {'name': 'Unemployment', 'unit': 'percentage points', 'level_unit': '%'}}

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, default=str, allow_nan=False), encoding='utf-8')

def journal(text):
    with (ROOT / 'docs/journal.md').open('a', encoding='utf-8') as f:
        f.write('\n\n' + text + '\n')
