"""Exercise discovery before generating any static payloads."""
import runpy
from pathlib import Path

import pytest

from macrosignal import common


def test_missing_web_data_fails_at_use_not_collection(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "ROOT", tmp_path)
    module = runpy.run_path(str(Path(__file__).with_name("test_frontend_bundle.py")))
    # Discovery must succeed even on a machine with no prior web exports.
    find_data = module["bundle"].__wrapped__
    with pytest.raises(pytest.fail.Exception, match="Generate frontend evidence"):
        find_data()
    directory = tmp_path / "frontend/public/data"
    directory.mkdir(parents=True)
    (directory / "research.json").write_text("{}")
    assert find_data() == directory


def test_clone_has_export_inputs():
    root = common.ROOT
    tables = root / "analysis/phase2/tables"
    assert len(list(tables.glob("*.csv"))) == 27
    for name in ("comparisons", "rolling_verified", "historical_episodes", "influence_sensitivity"):
        assert (tables / f"{name}.csv").is_file()
    assert (root / "artifacts/macrosignal-202611-v1/results_summary.json").is_file()
    assert (root / "docs/phase2_export_validation.json").is_file()
