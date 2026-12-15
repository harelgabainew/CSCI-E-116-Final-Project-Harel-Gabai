"""Restore only the pinned source bytes; never silently adopt a newer vintage."""
import argparse, hashlib, io, json, urllib.request, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--check',action='store_true',help='Verify existing bytes without network or writes');a=p.parse_args()
raw=ROOT/'data/raw';manifest=json.loads((raw/'source_manifest.json').read_text())
for item in manifest['files']:
    dest=raw/item['file']
    if dest.exists():
        content=dest.read_bytes()
    elif a.check:
        raise SystemExit(f'Missing pinned source: {item["file"]}')
    else:
        print('Downloading pinned source:',item['url'],flush=True)
        with urllib.request.urlopen(item['url'],timeout=60) as response: content=response.read()
    if len(content)!=item['bytes'] or hashlib.sha256(content).hexdigest()!=item['sha256']:
        raise SystemExit(f'Source mismatch: {item["file"]}; original file retained, no new vintage accepted.')
    if not dest.exists(): dest.write_bytes(content)
    print('Verified:',item['file'])
with zipfile.ZipFile(raw/'official_appendix.zip') as archive:
    for basename in ['FRED-MD_updated_appendix.csv','FRED-MD_updated_appendix.pdf','FRED-MD_historic_appendix.csv','FRED-MD_historic_appendix.pdf']:
        matches=[n for n in archive.namelist() if Path(n).name==basename]
        if len(matches)!=1: raise SystemExit(f'Unexpected appendix contents: {basename}')
        content=archive.read(matches[0]);dest=raw/basename
        if dest.exists():
            if dest.read_bytes()!=content: raise SystemExit(f'Extracted appendix mismatch: {basename}')
        elif a.check: raise SystemExit(f'Missing appendix: {basename}')
        else: dest.write_bytes(content)
print('Pinned sources and all four appendix files verified.')
