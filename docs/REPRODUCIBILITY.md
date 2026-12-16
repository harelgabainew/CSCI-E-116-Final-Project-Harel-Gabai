# Reproducing MacroSignal

[Overview](../README.md) · [Data](DATA.md) · [Methods](METHODOLOGY.md)

The project contains pinned scientific inputs, predictions and analytical tables. A fresh checkout has no virtual environment, installed JavaScript dependencies, static web data or compiled application. Commands start at the project root. Each numbered step continues from the preceding one unless noted.

## 1. Install the Python environment

The reference setup uses 64-bit Python 3.13.5, Git on PATH, Node 24.3.0, npm 11.4.2 and installed Microsoft Edge on Windows. Use an ordinary Python interpreter with assertions enabled. In PowerShell run

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt -e .
python -m pip check
```

If activation is unavailable, use `.venv\Scripts\python.exe` for each Python command after environment creation. On Unix-like systems use `source .venv/bin/activate`. Keep the editable installation so source-relative paths resolve correctly. Dependency installation can require package-registry access. Scientific execution uses the files in this checkout. Node is needed only for building or testing the interactive application.

## 2. Inspect the saved evidence without a frontend

```sh
python scripts/restore_sources.py --check
python -m pytest -q tests analysis/phase2/test_analysis.py --ignore=tests/test_frontend_bundle.py
python scripts/report_diagnostics.py
```

The source check uses no network. It compares pinned bytes and four appendix members. Without `--check` the restoration utility can retrieve missing files from the original URLs and rejects any digest change. Leave acquisition, pilot and freeze scripts untouched. The research-only test command explicitly defers web parity to step 4. It checks the original guard, chronology, PCA, labels, metrics, interval maturity and extended evidence.

Inspect [the experiment settings](../config/experiment.yaml), [saved forecasts](../artifacts/macrosignal-202611-v1/forecasts.csv), [scores](../artifacts/macrosignal-202611-v1/metrics.csv) and [extended comparisons](../analysis/phase2/tables/comparisons.csv). The diagnostic command summarizes the level histories, representative transformations, 1980–2005 autocorrelations and correlations, and twelve-month unemployment results with calendar gaps retained. Use `--output ../report-diagnostics` to save the five tables in a new external directory. No estimation is involved.

## 3. Generate the web evidence

```sh
python scripts/export_frontend.py
python scripts/compact_frontend.py
python scripts/export_phase2.py
```

The first command exports saved forecasts and projects data with the saved parameters. The second removes JSON whitespace. The third checks the original inputs and compares its export receipt against [the retained reference](phase2_export_validation.json). The result under `frontend/public/data/` should contain `research.json`, `phase2.json`, ten supporting downloads and 6,426 lazy factor files. No forecasting model is refitted. Regenerate before running dependent checks. On an existing installation, rebuild any prior dist before verification to avoid stale data.

## 4. Build and verify

```sh
cd frontend
npm ci
npm run build
cd ..
python -m pytest -q tests analysis/phase2/test_analysis.py
python scripts/verify_research.py
python scripts/validate_phase2_delivery.py --stage all
```

Vite copies the public files into `frontend/dist/data/`. The full tests include both web parity cases. The independent verifier checks all 83 distinct protected paths before and after execution. It reconstructs the screens and transformations, checks PCA and score histories, compares independent QR predictions, verifies matured-error intervals and aggregate performance, and checks the [claim registry](claim_registry.json). Use its default read-only mode.

Expected evidence includes 221 common test origins, 34,476 scored forecasts, 156 unscored projections, 4,680 benchmark comparisons and 29,016 rolling rows. Web records use finite serialization precision. The bundle tests compare forecasts and metrics at absolute tolerance 1e−9 and relative tolerance 1e−10. Individual projection checks use 1e−10 and 1e−12 respectively.

The delivery validator compares Word paragraphs and table cells with the 18-page report PDF and checks the recording and project links. It compares the ten PowerPoint slides with their PDF pages and the slide guide, verifies the chart data and 96 RMSE comparisons against the saved observations and forecasts, and checks the offline demonstration. Graphical equations and charts also require visual inspection. Use `--stage frontend` to restrict this command to the numerical web checks.

## 5. Browser tests and local exploration

```sh
cd frontend
npm test
cd ..
python scripts/serve.py
```

Use a free port. Playwright uses Edge and Vite preview on port 4173. To isolate the tests, set `$env:MACROSIGNAL_TEST_PORT='4183'` in PowerShell first. The suite checks all six views, domains and underlying indicators, component restrictions, matched dates, outcome concealment, replay, keyboard access, layouts, downloads and the [two-part demonstration](../report/demo_instructions.md). Browser tests need the installed browser and both public and compiled data.

Open [the local application](http://127.0.0.1:4173). Stop it with Ctrl+C. For a different port use `python scripts/serve.py --port 4174` and the corresponding URL. Once built, the local server needs only standard Python and the static dist directory. Neither a login nor an API key is required.

The [hosted encoding receipt](phase2_hosted_encoding_validation.json) records an earlier lossless conversion. To check that representation without publishing, run `python scripts/compact_site_factors.py --source frontend/public/data/factors --target ../paired-histories --receipt ../paired-receipt.json` with fresh destinations. Only history rows change to month/score pairs. Decoding must recover all 3,483,447 observations exactly. The local application accepts either representation.

## 6. Reproduce the fixed experiment independently

This pathway requires only step 1 and verified local sources. Choose a new output directory outside the project and outside other Git checkouts.

```sh
python scripts/reproduce_submission.py --output ../reproduction
```

The [input inventory](../analysis/phase2/input_hashes.json) has 71 paths and the [freeze](../artifacts/forecast_freeze.json) has 20 code paths. Eight overlap. Both original inventories must remain intact. Keep extra files outside the guarded data, configuration, source and artifact directories.

1. The orchestrator verifies and copies the protected inputs into two isolated roots. In `forecasting/` it checks sources, prepares the panel, estimates the fixed development and test designs under new IDs, attaches outcomes and evaluates using the development calibration pool.
2. Each run compares forecasts, scored forecasts, metrics, component fits, weights, fit diagnostics and rolling metrics. This includes the intentionally empty development rolling file. Only the new run identifier is excluded from the table comparison.
3. In `descriptive/` the benchmark, metric, horizon and temporal stages use copies of the original frozen ledger. The 27 analytical filenames and tables must match. Figures and execution logs may have different metadata.
4. Inspect `../reproduction/reproduction_receipt.json` and five stage logs. Require `passed`, `submitted_hashes_unchanged` and `frozen_code_hashes_unchanged`. Table comparisons use absolute tolerance 1e−10 and relative tolerance 1e−12. Review replica outputs under `forecasting/artifacts/replica-development` and `forecasting/artifacts/replica-test`.

Do not run the inner preparation, freeze or estimation commands in the source checkout. The recorded experimental commit IDs belong to the [original chronology](METHODOLOGY.md#experiment-record). A new source checkout or publication commit can have a different HEAD. The replica engine calls Git for its own metadata and can record `uncommitted` outside a Git repository. No original Git objects or release assets are required for numerical comparison.
