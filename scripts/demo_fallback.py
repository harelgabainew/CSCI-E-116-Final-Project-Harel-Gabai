"""Render the two slide 8 investigations with only local scientific inputs."""
from argparse import ArgumentParser
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]


def render():
    data = pd.read_csv(ROOT / 'artifacts/macrosignal-202611-v1/scored_forecasts.csv')
    sample = data.query("split == 'test' and target == 'UNRATE' and horizon == 12")
    models = ['domain_2', 'ar', 'zero', 'global3']
    errors = sample.pivot(index='origin', columns='model_id', values='error')[models]
    assert len(errors) == 221 and errors.notna().all().all()
    april = sample.query("origin == '2020-04'").set_index('model_id')
    labor = april.loc['domain_2']
    share = 100 * labor.error**2 / errors.domain_2.pow(2).sum()

    def skill(frame):
        return 100 * (1 - np.linalg.norm(frame.domain_2) / np.linalg.norm(frame.zero))

    period = errors.loc['2020-01':'2021-12']
    assert len(period) == 24
    loss = period.pow(2).mean().pow(0.5)
    better = min(loss.ar, loss.zero)
    assert better == loss.zero

    def comparison(label, model, baseline):
        gain = 100 * (1 - model / baseline)
        color = '#036861' if gain > 0 else '#9e391b'
        end = 292 + gain * 2.3
        return f"""<section>
<h3>{label}</h3>
<svg viewBox="0 0 650 64" role="img" aria-label="RMSE skill {gain:+.2f}%">
<line x1="292" y1="3" x2="292" y2="62" stroke="#617884"/>
<rect x="{min(292, end):.3f}" y="15" width="{abs(end-292):.3f}" height="32" fill="{color}"/>
<text x="640" y="43" text-anchor="end" font-size="31" font-weight="700" fill="{color}">{gain:+.2f}%</text>
</svg>
<p>RMSE in percentage points · model {model:.4f} · baseline {baseline:.4f}</p>
</section>"""

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MacroSignal · Two investigations</title>
<style>
body{{background:#f5f6f2;color:#123242;font:18px/1.5 system-ui;margin:auto;padding:3vw;max-width:840px}}
h1,h2,h3{{line-height:1.15}} h2{{margin-top:2em}} h3,p{{margin:.55em 0}}
small,footer{{color:#465f6b}} summary{{cursor:pointer;font-weight:700;color:#04615d}}
details,section{{padding:1rem;background:white;border-left:4px solid #147973;margin:1rem 0}}
section svg{{width:100%;max-width:610px}}footer{{font-size:.85em}}summary:focus-visible{{outline:3px solid #956111}}
</style></head><body><main>
<small>MACROSIGNAL · SLIDE 8 · OFFLINE EVIDENCE</small>
<h1>What changes our assessment of a forecast?</h1>
<h2>1. Replay April 2020</h2>
<p>Unemployment is {labor.y_origin:.1f}%. For April 2021 the labor factor predicts
<strong>{labor.implied_endpoint:.4f}%</strong>, AR predicts {april.loc['ar','implied_endpoint']:.4f}%
and zero change predicts {april.loc['zero','implied_endpoint']:.4f}%.</p>
<details><summary>Reveal the outcome</summary>
<p>Unemployment fell to <strong>{labor.y_origin+labor.actual:.1f}%</strong>.
The labor forecast missed by {abs(labor.error):.4f} percentage points.
This single forecast contributes {share:.2f}% of the model’s full-test squared error.</p>
<p>RMSE skill against zero change is {skill(errors):+.2f}%. Retrospectively omitting April
gives {skill(errors.drop('2020-04')):+.2f}%. The main comparison keeps all 221 dates.</p></details>
<h2>2. Change only the benchmark</h2>
<p>Global3 · unemployment · 12 months · 24 origins in 2020–2021.
Positive skill means lower RMSE. Both baselines uses the lower of the two aggregate losses.</p>
{comparison('Global3 against AR', loss.global3, loss.ar)}
{comparison('Global3 against both baselines', loss.global3, better)}
<p>Zero change sets the stronger benchmark. The predictions and dates are identical.</p>
<details><summary>Additional Signal Network comparison</summary>
{comparison('Labor factor against both baselines', loss.domain_2, better)}
</details>
<footer>November 2026 FRED-MD · Revised-data evaluation · Report tables 8–10.
Skill = 100 × (1 − model RMSE / baseline RMSE).</footer>
</main></body></html>
"""


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    path = parser.parse_args().output
    with path.open('x', encoding='utf-8', newline='\n') as output:
        output.write(render())
