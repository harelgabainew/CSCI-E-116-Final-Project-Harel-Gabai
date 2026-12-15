"""Read the data behind the historical, pre-test and held-out report figures."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ["INDPRO", "CPIAUCSL", "UNRATE"]
PREDICTORS = ["PAYEMS", "USGOOD", "MANEMP", "GS1", "GS5", "GS10"]


def autocorrelation(x, lag):
    centered = x.to_numpy() - x.mean()
    return centered[lag:] @ centered[:-lag] / (centered @ centered)


def diagnostics():
    source = ROOT / "data/raw/fred_md_2026-11.csv"
    levels = pd.read_csv(source, skiprows=[1], index_col=0)
    levels.index = pd.to_datetime(levels.index, format="%m/%d/%Y").to_period("M")
    levels.index.name = "month"
    assert len(levels) == 814
    changes = levels[TARGETS].copy()
    for name in TARGETS[:2]:
        changes[name] = 100 * np.log(changes[name])
    # Difference first so January 1980 uses December 1979.
    changes = changes.diff().loc["1980-01":"2005-12"]
    codes = pd.read_csv(source, index_col=0, nrows=1).iloc[0]
    assert codes[PREDICTORS].tolist() == [5, 5, 5, 2, 2, 2]
    x = levels[PREDICTORS].copy()
    for name in PREDICTORS[:3]:
        x[name] = np.log(x[name])
    x = x.diff().loc["1980-01":"2005-12"]
    assert len(x) == len(changes) == 312
    assert x.notna().all().all() and changes.notna().all().all()
    examples = levels.loc[x.index, ["PAYEMS", "GS5"]].copy()
    examples["PAYEMS"] /= 1000
    examples.columns = ["payroll_millions", "yield_pct"]
    examples["payroll_log_points"] = 100 * x.PAYEMS
    examples["yield_change_pp"] = x.GS5
    acf = pd.DataFrame({t: [autocorrelation(changes[t], h) for h in range(1, 13)]
                        for t in TARGETS}, index=pd.Index(range(1, 13), name="lag"))
    ledger = pd.read_csv(ROOT / "artifacts/macrosignal-202611-v1/scored_forecasts.csv")
    held = ledger.query("split == 'test' and target == 'UNRATE' and horizon == 12")
    actual = held.query("model_id == 'zero'").set_index("origin").actual
    predictions = held.pivot(index="origin", columns="model_id", values="yhat")
    comparison = actual.to_frame().join(predictions[["domain_2", "ar", "zero"]])
    assert len(comparison) == 221 and comparison.notna().all().all()
    # Leave blank calendar months visible in a line plot.
    calendar = pd.period_range("2007-01", "2025-08", freq="M").astype(str)
    comparison = comparison.reindex(calendar).rename_axis("origin")
    return {"target_levels": levels[TARGETS], "transformations": examples,
            "autocorrelations": acf, "correlations": x.corr(), "held_out": comparison}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New external directory for five CSV tables")
    dest = parser.parse_args().output
    if dest:
        if dest.resolve().is_relative_to(ROOT):
            parser.error("Choose a new directory outside the checkout.")
        dest.mkdir(parents=True)
    for label, table in diagnostics().items():
        print(label, len(table))
        print(table if len(table) <= 12 else table.iloc[[0, -1]])
        if dest:
            table.to_csv(dest / f"{label}.csv")
