import argparse
from macrosignal.backtest import run
p=argparse.ArgumentParser(); p.add_argument('--config',default='config/experiment.yaml'); p.add_argument('--run-id',required=True); p.add_argument('--split',choices=['development','test'],required=True)
a=p.parse_args(); run(a.config,a.run_id,a.split)
