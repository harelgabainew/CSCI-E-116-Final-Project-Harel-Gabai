# Data and evidence

[MacroSignal](../README.md) · [Methods](METHODOLOGY.md) · [Reproduction](REPRODUCIBILITY.md)

## Source and attribution

The [Federal Reserve Bank of St. Louis FRED-MD database](https://www.stlouisfed.org/research/economists/mccracken/fred-databases) supplies the November 2026 monthly vintage. See McCracken and Ng (2015), *FRED-MD: A Monthly Database for Macroeconomic Research*. The [acquisition manifest](../data/raw/source_manifest.json) records the retrieval URLs, timestamps, byte counts and SHA-256 hashes. The series run from January 1959 through October 2026, with 814 calendar months and 126 indicator columns.

The [FRED terms](https://fred.stlouisfed.org/legal/) require attention to each provider’s attribution and copyright conditions. Data and appendix rights remain with their respective providers. Any code license applies separately. Before public redistribution of the snapshot or its extracts, establish the rights for third-party series. For example, the panel includes S&P 500 data and [FRED’s S&P 500 series notice](https://fred.stlouisfed.org/series/SP500) identifies a prior-permission requirement. Permission for public redistribution of this panel has not been established here.

## Raw inputs

The [raw folder](../data/raw/) preserves the monthly CSV `fred_md_2026-11.csv` with a leading transformation row, `source_manifest.json`, the original `official_appendix.zip` and its four extracted FRED-MD members. The [updated CSV](../data/raw/FRED-MD_updated_appendix.csv) and [PDF](../data/raw/FRED-MD_updated_appendix.pdf) supply the active crosswalk and human-readable definitions. The [historic CSV](../data/raw/FRED-MD_historic_appendix.csv) and [PDF](../data/raw/FRED-MD_historic_appendix.pdf) document earlier definitions. The source check compares all four members byte for byte against the archive.

The [catalog](../data/processed/series_catalog.csv) records each official description, group, source and metadata codes, date span, inclusion status, initial coverage and exclusion reason. The parser reads the updated appendix as Windows-1252 and checks identifiers without case sensitivity, including `IPB51222s`.

| Group | Domain | Group | Domain |
|---|---|---|---|
| 1 | Output and income | 5 | Money and credit |
| 2 | Labor market | 6 | Interest and exchange rates |
| 3 | Housing | 7 | Prices |
| 4 | Consumption, orders and inventories | 8 | Stock market |

## Transformations and eligibility

For the monthly level $x_t$ use $\Delta x_t=x_t-x_{t-1}$. The codes describe predictor transformations.

| Code | Quantity |
|---|---|
| 1 | $x_t$ |
| 2 | $\Delta x_t$ |
| 3 | $\Delta^2 x_t$ |
| 4 | $\log x_t$ |
| 5 | $\Delta\log x_t$ |
| 6 | $\Delta^2\log x_t$ |
| 7 | $\Delta(x_t/x_{t-1}-1)$ |

Gaps retain their calendar positions. Nonpositive log arguments, zero denominators and nonfinite transformations become missing. Only predictor projection uses training-mean imputation. Target histories and labels require observations. The 1980–1998 screen excludes ACOGNO under the 90% coverage and positive-variance rule, leaving 125 candidates. Removing the target leaves 124. No additional aliases were registered in the [experiment](../config/experiment.yaml).

The target levels are [industrial production](https://fred.stlouisfed.org/series/INDPRO) (index, 2022 = 100), [all-items CPI](https://fred.stlouisfed.org/series/CPIAUCSL) (index, 1982–84 = 100) and the [unemployment rate](https://fred.stlouisfed.org/series/UNRATE) (percent). History includes the current monthly change and five preceding changes, in 100 times log differences for the indices and percentage points for unemployment. Outcomes compare origin and endpoint directly.

An origin needs complete history, at least 80% coverage in each target-specific group and 180 mature training pairs per task. Scoring also needs all endpoints. Five otherwise in-range test dates drop out in October 2024 and April, July, September and October 2025. The [exclusion ledger](../data/processed/exclusions.csv) identifies missing inputs and outcomes across the whole candidate calendar. This gives 72 development and 221 common test origins plus one separate latest origin.

## Processed files

All names below are relative to [data/processed](../data/processed/).

| Files | Purpose |
|---|---|
| `raw_panel.csv`, `raw_audit.json` | Aligned monthly levels, missingness, parsing and target checks |
| `series_catalog.csv` | Indicator crosswalk, screening results and source metadata |
| `transformed_panel.csv`, `transformation_audit.csv`, `transformed_distributions.csv` | Matrix from January 1980, invalid inputs, missing counts and summary statistics |
| `target_levels.csv`, `label_examples.csv` | Three untransformed targets and 36 worked horizon labels |
| `eligibility.json`, `origin_eligibility.csv`, `exclusions.csv` | Fixed predictor sets, dates, monthly flags and reasons |

## How records join

The [primary run](../artifacts/macrosignal-202611-v1/) preserves the following records together with its own source, settings and eligibility snapshots.

- **Forecasts.** The key within `forecasts.csv` is split, target, horizon, origin and model_id. Endpoint, cutoff, training count, origin level, yhat, unit, status and fit_ids are fixed before evaluation. `fit_diagnostics.csv` adds rank, condition, training-index digest and maximum training dates.
- **Evaluation.** `scored_forecasts.csv` adds actual, error, implied endpoint, interval limits, calibration count and flags. Of 34,632 records, 34,476 are scored and 156 latest rows have blank actual and error. `invalid_origin_exclusions.csv` has no failed rows in the primary run.
- **Performance.** `metrics.csv` has 780 target–horizon–model–period records with sample limits, RMSE, MAE, bias, AR loss and skill, interval coverage and width. `rolling_metrics.csv` holds 29,016 windows. `results_summary.json` is the preserved summary required by the web exporter.
- **Components.** Split fit_ids on semicolons. Zero and AR have no factor. Join each ID to `factor_fits.csv` by fit_id and component, then to `factor_weights.csv` by the same keys and series_id. There are 6,426 distinct fits, 7,854 component rows and 354,144 weight rows. The latter preserve means, scales, weights, group and imputation counts. Global1 uses only the first component of the shared global fit.
- **Provenance.** `run_manifest.json` binds the forecasting inputs and forecast digest to the original run. `evaluation_manifest.json` identifies the calibration pool, forecast hash and metric hash. The [extended tables](../analysis/phase2/tables/) cover loss, rank, horizon, period, influence, maturity and selected episodes. See the [findings](../analysis/phase2/FINDINGS.md) for interpretation.

The browser reads two generated bundles and requests individual fits on demand. Its downloadable CSVs preserve the original tabular evidence. Use the source ledgers for calculations at full precision.
