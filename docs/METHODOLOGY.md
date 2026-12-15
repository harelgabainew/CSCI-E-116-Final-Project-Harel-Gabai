# Methodology

[MacroSignal](../README.md) · [Data dictionary](DATA.md) · [Reproduction](REPRODUCIBILITY.md)

## The comparison

Does a summary of one economic domain improve a forecast beyond the target’s own recent changes? Holding the sample, horizon and estimator fixed makes the additional information interpretable. The study uses PCA-based factor-augmented direct regression. It does not estimate a latent state transition or observation equation.

Let $Y_t$ denote a monthly target level. For $h \in \{1,3,6,12\}$, the cumulative change is

$$
G_{t,h} =
\begin{cases}
100\log(Y_{t+h}/Y_t), & \text{industrial production or consumer prices},\\
Y_{t+h}-Y_t, & \text{unemployment rate}.
\end{cases}
$$

Production and prices use log points. Unemployment uses percentage points. With $r_t=G_{t-1,1}$ the shared history vector is $R_t=(r_t,\ldots,r_{t-5})^\top$. The horizon specifies a separate endpoint regression. The model never iterates one-month predictions to form a longer forecast.

## From the panel to a factor

The [official crosswalk and transformation rules](DATA.md) supply group membership and predictor codes. Apply levels, differences, logs or changes in relative growth on a complete monthly calendar before splitting the sample. The initial January 1980–December 1998 screen requires at least 90% finite transformed observations and positive standard deviation. One of 126 series fails. Remove the exact target and any registered aliases from the remaining 125, leaving 124 predictors per target. This keeps the target in its own history and out of PCA.

For forecast origin $t$, let $c=t-h$. Estimate predictor means and population standard deviations on available observations from January 1980 through $c$. For each column $j$ and month $s$ use

$$
z_{sj}=\frac{x_{sj}-\mu_{j,c}}{\sigma_{j,c}}.
$$

Replace missing standardized entries with zero, equivalent to imputing the training mean. Project the current row with those same parameters. No future moments enter this calculation. Each domain must have at least 80% coverage at the forecast origin.

Within a domain or the entire eligible panel, compute $Z_c=U\Sigma V^\top$. The first right singular vector of each domain gives its loading vector. The global fit retains three vectors. For each vector, make its largest absolute loading positive, breaking ties in sorted series-ID order. The score is $F_s=V_k^\top z_s$. The signs describe this convention, and the weights describe shared variation. A selected series weight alone does not measure forecast value or causal influence.

## Thirteen specifications

For a given target and horizon estimate by ordinary least squares

$$
G_{s,h}=\alpha_h+\beta_h^\top R_s+\gamma_h^\top F_s+\varepsilon_{s,h},
\qquad s+h\leq t.
$$

Use the fitted coefficients with $R_t$ and the current projected factor vector. Each design includes an intercept except for the fixed zero-change rule. At least 180 complete training pairs and a full-rank regression are required.

| Specifications | Count | Information used |
|---|---:|---|
| `zero` | 1 | Predict zero cumulative change |
| `ar` | 1 | Six monthly history terms |
| `domain_1` through `domain_8` | 8 | History plus the first component of one domain at a time |
| `global1` and `global3` | 2 | History plus the first or first three global components |
| `joint8` | 1 | History plus the first component of each domain jointly |

The 96 individual domain comparisons are eight domains × three targets × four horizons. Global and joint specifications offer context. The full ledger has 156 model–task pairs.

## Chronology and matching

- The estimation window expands from January 1980. PCA uses the calendar rows through $c$. Regression uses only complete anchors $s$ through $c$ whose outcome is known at $t$. For an April 2020 twelve-month forecast the last training anchor is April 2019. Its endpoint is April 2020. The forecast endpoint is April 2021.
- All 72 development origins from January 2000 to December 2005 mature before January 2007. The held-out comparison uses 221 common dates from January 2007 through August 2025. The [origin screen](../data/processed/origin_eligibility.csv) keeps feature eligibility distinct from outcome availability.
- Save forecasts before joining outcomes. Match the same origin dates across models and tasks. September 2026 contributes 156 separate, unscored latest projections. They have no realized change or error in the ledger and cannot affect the scores.

## Loss, skill and uncertainty

Use signed error $e_i=G_i-\widehat{G}_i$. On a common set of $n$ origins,

$$
\mathrm{MAE}=\frac{1}{n}\sum_i |e_i|,\quad
\mathrm{RMSE}=\sqrt{\frac{1}{n}\sum_i e_i^2},\quad
S=100(1-L_{\mathrm{model}}/L_{\mathrm{benchmark}}).
$$

The benchmark can be AR, zero change or the smaller **aggregate** loss of AR and zero on these dates. Select the latter after computing both sample losses. Choosing a winner separately at each date would give an infeasible oracle. Positive skill means a lower loss. Compare absolute losses within the same target, units and horizon.

For each model, target and horizon, collect earlier signed errors whose endpoints are no later than the forecast origin. Include mature development errors in the test calibration pool. Once there are at least 60 such errors, add the linearly interpolated 10th and 90th empirical error quantiles to the prediction. These nominal 80% intervals describe past uncertainty. Coverage counts endpoints inclusively. The recorded binary floating-point calculation gives the published results. At the original decimal precision, twelve additional zero-change unemployment observations fall on covered boundaries across the four horizons. This precision sensitivity affects coverage counts, leaving the point forecasts and their losses unchanged.

## Stability and limits

Historical periods group origins in 2007–09, 2010–19, 2020–21 and 2022 onward. Endpoints can cross those boundaries. Rolling comparisons use 36 eligible origins and become observable only after the last required endpoint matures. A change in skill sign describes instability without establishing a structural break.

For an influential origin $i$, its share of squared error is $e_i^2/\sum_j e_j^2$. Paired omission diagnostics remove the same dates from each comparator and recompute aggregate loss. The April 2020 labor miss remains in the primary evaluation. Episode selection and omission checks are retrospective. Overlapping multi-month outcomes, shared predictors, screening choices and multiple comparisons limit inference. November 2026 revised observations cannot reconstruct publication delays or historical data revisions.

## Experiment record

The [pilot](../artifacts/pilot/) and [earlier development run](../artifacts/development-core/) precede the [final development calibration](../artifacts/development-final/). The development manifests identify `5655041e090c5bacfb0764c0d10deeac9313725e`. The [pre-test decision](../artifacts/forecast_freeze.json) records the fixed design and original commit `1b248c57556c1e3f51ae4373e931e43fb871aa93` before held-out evaluation. The [run manifest](../artifacts/macrosignal-202611-v1/run_manifest.json) and [evaluation receipt](../artifacts/macrosignal-202611-v1/evaluation_manifest.json) link the forecast digest to scoring. Subsequent [descriptive comparisons](../analysis/phase2/FINDINGS.md) use those saved predictions. Original identifiers refer to development history and remain valid provenance when the current checkout has a different Git history.
