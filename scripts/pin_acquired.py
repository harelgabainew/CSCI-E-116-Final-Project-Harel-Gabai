"""One-time provenance receipt for the successful transport retry."""
from datetime import datetime, timezone
from macrosignal.common import ROOT, sha, write_json
raw = ROOT/'data/raw'
sources = [
    ('retry.csv', 'fred_md_2026-11.csv', 'https://www.stlouisfed.org/-/media/project/frbstl/stlouisfed/research/fred-md/monthly/2026-11-md.csv?download=1'),
    ('retry.zip', 'official_appendix.zip', 'https://www.stlouisfed.org/-/media/project/frbstl/stlouisfed/research/fred-md/fred-md_appendix0324.zip')]
files=[]
for old,new,url in sources:
    p=raw/old
    (raw/new).write_bytes(p.read_bytes())
    files.append(dict(file=new,url=url,bytes=p.stat().st_size,sha256=sha(p),download_utc=datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat()))
write_json(raw/'source_manifest.json',dict(vintage='2026-11',source_page='https://www.stlouisfed.org/research/economists/mccracken/fred-databases',metadata_version='FRED-MD_updated_appendix.csv from official appendix0324.zip',files=files,failed_attempts=['Index requests timed out at 60s; direct curl CSV and ZIP timed out at 25s.', 'Legacy files/research links redirected to HTML; legacy S3 paths returned 403.', 'Successful retry: default requests headers, query on CSV, no query on ZIP; original bytes preserved.']))
print('PINNED',[(x['file'],x['bytes'],x['sha256']) for x in files])
