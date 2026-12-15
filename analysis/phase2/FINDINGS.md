# When does economic information improve forecasts?

Forecasting conclusions depend on the benchmark, loss function and evaluation period. It does not establish a generally superior factor model. The new evidence comes from the existing predictions; no models were retrained and no observations were removed from the original evaluation.

## Evidence and comparison rules

The study contains 126 source indicators, eight domains, three targets and four horizons. Every full-test task uses the same 221 eligible origins from January 2007 to August 2025: 34,476 forecasts from 13 model specifications. The 156 latest projections remain excluded. This analysis independently verified all 780 saved metric rows and all 29,016 saved rolling rows.

For error `actual − forecast`, RMSE is the square root of mean squared error and MAE is mean absolute error. Relative improvement is `100 × (1 − model loss / benchmark loss)`. **Both baselines** means the lower aggregate loss of AR and zero change within the same target, horizon, origin period and metric. It is a retrospective descriptive comparator, not an error-by-error oracle or a prospective model-selection rule. Raw errors are never pooled across different target units.

## Discovery 1: the benchmark changes the apparent benefit

| Loss | Beat AR | Beat zero change | Beat both baselines |
| --- | --- | --- | --- |
| RMSE | 48/96 | 32/96 | 8/96 |
| MAE | 34/96 | 50/96 | 15/96 |

The brief's RMSE claim is verified: **48/96 becomes 8/96** when requiring improvement over both baselines. All eight remaining comparisons concern CPI. Their improvements range from 0.020% to 2.46%; seven are below 1%. The largest is the stock-market factor at one month. For production and unemployment, zero change beats every domain model on full-test RMSE.

**Interpretation.** An improvement over this fixed six-history-value AR specification can coexist with poorer performance than a simpler forecast. Changing to MAE produces 15 both-baseline domain wins, five for each target. The conclusion “only CPI benefits” therefore depends on choosing full-test RMSE.

**Limits.** These are 96 correlated, retrospective comparisons. Small positive values are not significance results or validated future choices. The zero-change result also does not demonstrate low operational risk.



![Benchmark and metric sensitivity across all 96 domain comparisons](figures/benchmark_sensitivity.png)

Evidence: [comparison counts](tables/benchmark_counts.csv), [counts by target](tables/benchmark_counts_by_target.csv), [eight RMSE comparisons](tables/rmse_both_winners.csv).

## Discovery 2: a model can win on MAE and lose badly on RMSE

Five of the twelve tasks change their top-ranked model between the two losses. Four have zero change as the RMSE winner and a domain model as the MAE winner:

| Target | Horizon | Factor domain | MAE improvement vs zero | RMSE improvement vs zero |
| --- | --- | --- | --- | --- |
| Production | 3 months | Consumption / orders / inventories | +4.07% | -15.58% |
| Production | 6 months | Consumption / orders / inventories | +2.31% | -17.63% |
| Unemployment | 6 months | Labor | +4.12% | -37.35% |
| Unemployment | 12 months | Labor | +2.86% | -40.01% |

For **12-month unemployment**, labor-factor MAE is 1.178 versus 1.212 percentage points, but RMSE is 2.835 versus 2.025. April 2020 predicts **+23.636 pp**, while the realized change through April 2021 is **−8.700 pp**. Its −32.336 pp error contributes **58.87% of the model's total squared error**. It contributes 111.47% of the net squared-error disadvantage relative to zero because other origins offset part of that disadvantage.

**Interpretation.** The ranking reversal is empirically connected to concentrated large misses. Squaring gives those misses more influence. Removing April 2020 alone would change this model's RMSE comparison with zero from −40.01% to +6.20%. That is an influence diagnostic, not a reason to remove the observation. The original full-sample result remains −40.01%.

**Limits.** The example and omission diagnostics were selected after inspection. A lower MAE is lower average absolute loss, not proof that the model is better on most months. Error contributions do not identify the cause of a shock. The October 2019 and April 2019 forecast origins can have endpoints inside 2020; origin dates and economic-event dates must not be conflated.



![The labor model has lower MAE and higher RMSE than zero change for 12-month unemployment](figures/metric_reversal.png)

![April 2020 dominates the labor model's squared-error disadvantage](figures/error_gap_origins.png)

Evidence: [all model rankings](tables/metric_rankings.csv), [reversal cases](tables/metric_reversals.csv), [every paired contribution](tables/metric_error_contributions.csv), [common-origin sensitivity](tables/influence_sensitivity.csv).

## Discovery 3: horizon effects differ by target

AR-relative positive-domain counts at 1/3/6/12 months are **5/5/3/3 for production**, **2/2/2/2 for CPI**, and **6/8/5/5 for unemployment**. Longer horizons do not produce a general increase in predictive usefulness.

Production's stock factor stays positive at every horizon (+2.17% to +2.88%), while labor is negative throughout (−28.63% to −5.23%). For CPI, stock-factor skill falls from +2.46% at one month to −0.26% at twelve, while the price factor changes from −0.35% at one month to small positives thereafter. No CPI domain is positive at all four horizons.

Global3 beats all eight domains for unemployment at 3, 6 and 12 months, but its RMSE is still 20.25%, 22.41% and 19.96% higher than zero change. For CPI, Global3 loses to every domain at every horizon. Global1, Global3 and joint8 each beat both baselines in **0/12 full-test RMSE tasks**.

**Interpretation.** Additional predictors and more components do not reliably improve this design. PCA optimizes predictor variance rather than forecast loss. Domain and AR error correlations range from 0.877 to 0.9998, showing shared forecast failures in these specifications. This association does not identify whether estimation noise, lag choices or another mechanism explains the differences.

**Limits.** Domain ranks are retrospective, and many changes are small. Every model retains the same AR history, so the study does not establish that a domain lacks all economic information. Model misspecification and genuine predictive redundancy cannot be separated by these comparisons alone.



![Domain and horizon comparisons with one shared zero-centered scale](figures/horizon_atlas.png)

Evidence: [all horizon profiles](tables/horizon_patterns.csv), [domain rankings](tables/domain_rankings.csv), [global/domain comparisons](tables/global_domain_comparison.csv), [error associations](tables/forecast_error_associations.csv).

## Discovery 4: apparent skill does not persist across periods

**89/96** domain comparisons switch the sign of AR-relative RMSE skill across the four predefined origin periods. Only unemployment/labor at three months is positive versus AR in all four. **None** is positive versus both baselines in every period.

Global3 unemployment, 12-month horizon:

| Forecast-origin period | Origins | Skill vs AR | Skill vs both |
| --- | --- | --- | --- |
| 2007-2009 | 36 | +10.01% | +10.01% |
| 2010-2019 | 120 | -0.70% | -1.66% |
| 2020-2021 | 24 | +15.59% | -60.45% |
| 2022-onward | 41 | -26.11% | -57.17% |

**Interpretation.** The apparent +15.59% AR-relative gain in 2020–2021 becomes −60.45% against the stronger aggregate baseline. Performance depends jointly on the period and comparator. This establishes instability of descriptive skill estimates, not a formal structural break or a causal economic regime effect.

Large-error concentration is not limited to the factor models: one March 2020 origin accounts for **84.63%** of zero change's one-month unemployment squared error. Conversely, AR's largest CPI error is anchored in **2008 at every horizon**. The evidence does not justify attributing every ranking difference to COVID.

**Limits.** These periods contain 36, 120, 24 and 41 origins. They are unequal and some are small. Horizon outcomes overlap, and endpoints can cross the origin-period boundaries. Removing the 2020–2021 origin block is not equivalent to removing every forecast whose outcome spans the pandemic. Influence diagnostics leave the primary scores unchanged.



![The same Global3 model changes relative performance across periods and benchmarks](figures/temporal_periods.png)

Evidence: [period stability](tables/period_stability.csv), [all verified rolling windows](tables/rolling_verified.csv), [maturity examples](tables/rolling_maturity_examples.csv), [error concentration](tables/error_concentration.csv). Supplemental figures: [rolling maturity](figures/rolling_maturity.png), [largest-error shares](figures/error_concentration.png).

## Retrospective historical examples

The existing April 2020 production example is verified: the stock model predicts −21.943 log points over twelve months versus +15.318 realized. The labor/unemployment example above makes the connection to loss sensitivity more explicit.

A favorable example is February 2022 CPI at twelve months: housing factors predict 5.179 log points versus 5.787 realized, with absolute error 0.608, compared with AR's 0.772. The empirical interval contains the outcome. This is a selected, modest relative gain. October 2008 CPI stock factors also beat both individual baseline errors but still miss substantially and their interval fails to cover the outcome. A replay should distinguish “closer than the baselines” from “an accurate forecast.” Selection rules, cutoffs, intervals and all three model values are saved in [historical episodes](tables/historical_episodes.csv).


[Global-factor comparisons](figures/global_horizons.png) · [Reproduction instructions](../../docs/REPRODUCIBILITY.md)

ChatGPT helped review the research narrative. OpenAI Codex assisted analysis, code, validation, figures and drafting. Statistical forecasting models generated the predictions.

## Inspect the supporting files

The [tables](tables/) and [figures](figures/) accompany four sequential stages in [analyze.py](analyze.py). The [reproduction guide](../../docs/REPRODUCIBILITY.md) describes the isolated run and [test_analysis.py](test_analysis.py) checks the saved evidence. To render an optional local reading copy, run `python analysis/phase2/write_findings.py` from the project root.
