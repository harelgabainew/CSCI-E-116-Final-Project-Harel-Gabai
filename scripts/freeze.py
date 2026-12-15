import subprocess
from datetime import datetime,timezone
from macrosignal.common import ROOT,sha,write_json
files=list((ROOT/'src/macrosignal').glob('*.py'))+list((ROOT/'scripts').glob('*.py'))+list((ROOT/'tests').glob('*.py'))
write_json(ROOT/'artifacts/forecast_freeze.json',dict(timestamp=datetime.now(timezone.utc).isoformat(),git_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),config_sha256=sha(ROOT/'config/experiment.yaml'),eligibility_sha256=sha(ROOT/'data/processed/eligibility.json'),source_sha256=sha(ROOT/'data/raw/source_manifest.json'),code_hashes={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in files},test_outcomes_inspected=False,decision='No test-driven tuning; fixed global1/joint8 and matured-error intervals included after runtime validation.'))
print((ROOT/'artifacts/forecast_freeze.json').read_text())
