"""Serve the built, offline-capable frontend using Python's standard static server."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=4173);a=p.parse_args()
dist=ROOT/'frontend/dist'
if not (dist/'index.html').exists(): raise SystemExit('Built frontend missing. Run npm ci and npm run build in frontend first.')
data=dist/'data'
if not all((data/name).is_file() for name in ('research.json','phase2.json')) or len(list((data/'factors').glob('*.json'))) != 6426:
    raise SystemExit('Incomplete research data. Run the three documented exports, then rebuild frontend/dist.')
print(f'MacroSignal: http://127.0.0.1:{a.port} (Ctrl+C to stop)',flush=True)
ThreadingHTTPServer(('127.0.0.1',a.port),partial(SimpleHTTPRequestHandler,directory=str(dist))).serve_forever()
