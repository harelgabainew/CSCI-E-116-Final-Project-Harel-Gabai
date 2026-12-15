"""Download once; never silently replace a pinned source."""
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin
import re
import zipfile
import requests
from bs4 import BeautifulSoup
from macrosignal.common import ROOT, sha, write_json

base = 'https://www.stlouisfed.org/research/economists/mccracken/fred-databases'
out = ROOT / 'data/raw'
out.mkdir(parents=True, exist_ok=True)
assert not (out / 'source_manifest.json').exists(), 'Source already pinned; use existing bytes.'
session = requests.Session()
page = session.get(base + '?research=1', timeout=30)
page.raise_for_status()
soup = BeautifulSoup(page.content, 'html.parser')
links = [(a.get_text(' ', strip=True), urljoin(base, a['href'])) for a in soup.select('a[href]')]
monthly = sorted([(text[:7], url) for text, url in links if re.fullmatch(r'\d{4}-\d{2}\.csv', text) and 'monthly' in url], reverse=True)
assert monthly, 'No dated official monthly links found'
files, attempts = [], []
def save(url, filename, expected):
    r = session.get(url, timeout=30)
    r.raise_for_status()
    if expected == 'csv':
        assert b'Transform' in r.content[:5000] and b'INDPRO' in r.content[:5000], 'Not FRED-MD CSV'
    if expected == 'zip':
        assert r.content[:2] == b'PK', 'Not a ZIP archive'
    p = out / filename
    p.write_bytes(r.content)
    files.append({'file': filename, 'url': url, 'resolved_url': r.url, 'bytes': len(r.content), 'sha256': sha(p), 'download_utc': datetime.now(timezone.utc).isoformat()})
    return p
for vintage, url in monthly:
    try:
        save(url + '?download=1', f'fred_md_{vintage}.csv', 'csv')
        break
    except Exception as e:
        attempts.append({'vintage': vintage, 'error': repr(e)})
else:
    raise RuntimeError(attempts)
appendix = next(url for text, url in links if 'FRED-MD Appendix' in text)
archive = save(appendix.split('?')[0], 'official_appendix.zip', 'zip')
with zipfile.ZipFile(archive) as z:
    print('APPENDIX MEMBERS:', z.namelist())
    for name in z.namelist():
        if name.lower().endswith(('.csv', '.xlsx', '.pdf')) and not name.startswith('__MACOSX'):
            (out / Path(name).name).write_bytes(z.read(name))
write_json(out / 'source_manifest.json', {'vintage': vintage, 'source_page': base, 'files': files, 'failed_attempts': attempts, 'metadata_version': 'official appendix linked at retrieval'})
print((out / f'fred_md_{vintage}.csv').read_text()[:2000])
print('Pinned', vintage, 'with', len(files), 'hashed source downloads')
