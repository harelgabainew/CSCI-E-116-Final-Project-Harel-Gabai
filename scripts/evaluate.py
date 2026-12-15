import argparse
from macrosignal.evaluate import evaluate
p=argparse.ArgumentParser();p.add_argument('--run',required=True);p.add_argument('--development');a=p.parse_args();evaluate(a.run,a.development)
