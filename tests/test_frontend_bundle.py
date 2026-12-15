"""Cross-check the browser's cached evidence against the scientific artifacts."""
import json
import numpy as np
import pandas as pd
from macrosignal.common import ROOT
import pytest


@pytest.fixture(scope="module")
def bundle():
    candidates = [ROOT / "frontend" / name / "data" for name in ("public", "dist")]
    for folder in candidates:
        if (folder / "research.json").is_file():
            return folder
    pytest.fail("Generate frontend evidence first. Follow docs/REPRODUCIBILITY.md, step 3.")


def test_frontend_forecasts_and_metrics_match_saved_results(bundle):
    data=json.loads((bundle/'research.json').read_text())
    for key,filename in [('forecasts','scored_forecasts.csv'),('metrics','metrics.csv')]:
        a=pd.DataFrame(data[key]);b=pd.read_csv(ROOT/'artifacts/macrosignal-202611-v1'/filename)
        # JSON null and a blank CSV cell encode the same missing value.
        assert a.isna().equals(b.isna())
        a=a.astype(b.dtypes.to_dict())
        pd.testing.assert_frame_equal(a,b,check_dtype=False,check_exact=False,atol=1e-9,rtol=1e-10)
    assert pd.DataFrame(data['forecasts']).query("split=='latest'").actual.isna().all()

def test_factor_cache_projects_each_selected_origin_with_its_exact_fit(bundle):
    base=ROOT/'artifacts/macrosignal-202611-v1'
    weights=pd.read_csv(base/'factor_weights.csv')
    X=pd.read_csv(ROOT/'data/processed/transformed_panel.csv',index_col=0)
    for target in ['INDPRO','CPIAUCSL','UNRATE']:
        for origin in ['2007-01','2020-04','2026-09']:
            for horizon in [1,12]:
                cutoff=str(pd.Period(origin)-horizon)
                for group in ['1','8','global']:
                    fid=f'{target}_{cutoff}_{group}'
                    cache=json.loads((bundle/'factors'/f'{fid}.json').read_text())
                    assert cache['fit_id']==fid
                    w=weights[weights.fit_id==fid]
                    for c in cache['components']:
                        table=w[w.component==c['metadata']['component']]
                        assert c['metadata']['cutoff']==cutoff and target not in table.series_id.tolist()
                        z=(X.loc[origin,table.series_id].to_numpy()-table['mean'].to_numpy())/table['std'].to_numpy()
                        expected=np.nan_to_num(z,nan=0)@table.weight.to_numpy()
                        observed=next(row['score'] for row in c['history'] if row['month']==origin)
                        np.testing.assert_allclose(observed,expected,atol=1e-10,rtol=1e-12)
