# MacroSignal — Speaker notes & live demo guide

Harel Gabai | CSCI E-116 | Harvard Extension School

**Target runtime: 9:00 total (6:40 slides and narration + 2:20 live website demo).** Course maximum: 10:00 including the demo. The remaining full minute is a safety margin; rehearse with a stopwatch. Aim to open the site by 5:50 and return to the deck at 8:10. If running behind, finish the replay, skip the optional scroll or the Atlas interaction, and return to the conclusion no later than 9:05. The slide deck is nine slides, and the same notes are embedded in PowerPoint.

## Before recording

- Open the public website: https://macrosignal.harel-gabai-7431.chatgpt.site/. Keep the app ready in three tabs (landing page, replay, atlas).
- Tab A: Research discoveries (default landing page).
- Tab B: Historical replay → Outcome Unemployment → Horizon 12 months → Labor market → Forecast origin 2020-04. Make sure **Outcome hidden** is visible and the reveal button has not been pressed.
- Tab C: Predictive atlas → Outcome Unemployment → Horizon 12 months → Global PCA · 3 factors → RMSE → AR · target history → Origin period 2020–2021. Check +15.59% skill and n=24.
- If using the validated local app, run `python scripts/serve.py` from its prepared project directory and open http://127.0.0.1:4173. The public website is the preferred demo route.
- Keep the PDF/report available as static backup. If the website fails, use slide 9 for the April 2020 reveal and say the two benchmark skill values on slide 8. Do not spend time troubleshooting during the recording.
- Confirm that browser zoom, recording view and tab transitions are legible. Rehearse once with a stopwatch.

## Timing

| Slide | Time | Duration |
|---|---|---:|
| 1. When more information isn't enough | 0:00–0:35 | 0:35 |
| 2. A broad economy. A controlled comparison. | 0:35–1:20 | 0:45 |
| 3. Same regression. Different information. | 1:20–2:35 | 1:15 |
| 4. A fair test of the future. | 2:35–3:30 | 0:55 |
| 5. The benchmark changes the answer. | 3:30–4:20 | 0:50 |
| 6. Same predictions. Opposite verdicts. | 4:20–5:05 | 0:45 |
| 7. Predictive value changes with time. | 5:05–5:50 | 0:45 |
| 8. Let’s examine the evidence. | 5:50–8:10 | 2:20 |
| 9. More information helps — conditionally. | 8:10–9:00 | 0:50 |
| **Total** | | **9:00** |

## Narration

### Slide 1 — When more information isn't enough (0:00–0:35)

April 2020. U.S. unemployment has reached 14.8 percent. What would we predict for the following year? Combining recent unemployment changes with a labor-market factor, our model implies a rate above 38 percent. I will reveal the outcome during the demo. The question is: when does observing more of the economy actually improve a forecast?

### Slide 2 — A broad economy. A controlled comparison. (0:35–1:20)

I use the November 2026 FRED-MD panel: 126 monthly indicators across eight economic domains. The three targets are industrial production, consumer prices and unemployment. Their histories look quite different. I predict cumulative changes over one, three, six and twelve months: log changes scaled by one hundred for production and prices, and percentage-point changes for unemployment. Each horizon is a separate endpoint prediction. Eight domains, three targets and four horizons give us 96 comparisons.

### Slide 3 — Same regression. Different information. (1:20–2:35)

I want to compare information sets, not unrelated algorithms. First, I apply the official transformations. Screening leaves 125 candidates; removing the exact target leaves 124 predictors. I standardize within each training window, filling missing values with its training mean.

PCA compresses correlated indicators through singular value decomposition. Each domain supplies its first component; global models use one or three components, and Joint8 combines eight domain components. The regression then uses those factor scores alongside the current monthly target change and five preceding changes. I fit a separate OLS regression for each horizon, at each origin. The AR benchmark omits the factors; zero change carries the level forward. In total there are thirteen specifications. PCA explains predictor variance; the regression tests whether that information actually improves predictions.

### Slide 4 — A fair test of the future. (2:35–3:30)

The chronology is critical. In the April 2020 example, the forecast horizon is twelve months. PCA and training anchors end in April 2019, so the latest training outcome is already known by April 2020. I project the current predictors through the fitted transformation and forecast the April 2021 endpoint. The window expands as outcomes mature.

Development ends before testing begins. All thirteen specifications use the same 221 eligible test origins, giving 34,476 scored forecasts. This prevents future-outcome leakage within the fixed revised snapshot, not the effects of historical publication delays or revisions.

### Slide 5 — The benchmark changes the answer. (3:30–4:20)

On RMSE, 48 of the 96 domain comparisons beat AR. Thirty-two beat zero change. Require improvement over both, and only eight remain. Both means the smaller aggregate loss of the two baselines on the same dates, not an oracle that chooses after every outcome. All eight gains concern CPI; seven are smaller than one percent. For production and unemployment, zero change beats every individual domain. So the choice of benchmark can radically change what appears useful. These small gains are descriptive.

### Slide 6 — Same predictions. Opposite verdicts. (4:20–5:05)

For twelve-month unemployment, the labor factor reduces MAE by 2.86 percent relative to zero change, yet RMSE is 40.01 percent worse. MAE averages absolute errors. RMSE squares the errors before averaging, making large misses much more influential. The same predictions therefore produce opposite conclusions. Five of twelve target-horizon tasks change their leading model when I switch the loss. What explains the large reversal here?

### Slide 7 — Predictive value changes with time. (5:05–5:50)

Predictive value also changes with time. For CPI, the stock factor improves RMSE over AR at one month, but its twelve-month skill is slightly negative. Across four historical periods, 89 of 96 domain comparisons change the sign of AR-relative skill. The right-hand chart illustrates the instability with Global3, an economy-wide unemployment model outside those 96 comparisons. These are descriptive patterns, not formal structural-break tests. Now let us investigate the evidence directly.

### Slide 8 — Let’s examine the evidence. (5:50–8:10)

This is MacroSignal. The research question appears first; the AI-economy case is one guided example. The website lets us explore the entire forecasting experiment.

[REPLAY] Back to April 2020. Our labor-factor prediction implies 38.4 percent unemployment a year later, AR implies 28.5, and zero change implies 14.8. Reveal the outcome: the rate was 6.1 percent. The labor model misses by more than 32 percentage points. One forecast accounts for 58.87 percent of its full-test squared error. Omitting it retrospectively would turn minus 40.01 percent RMSE skill into plus 6.20 percent. We keep the failure in our main result.

[ATLAS] Now consider Global3 for twelve-month unemployment in 2020–2021. Against AR, skill is plus 15.59 percent. I switch only the benchmark to both. Skill becomes minus 60.45 percent. The same 24 origins and predictions remain. The stronger baseline has lower error. That is the value of making every comparison inspectable.

**Actions during demo**

- 0:00–0:15: point to the research-first landing page on this slide or in preloaded Tab A.
- 0:15–1:00: switch to Tab B (Historical replay; UNRATE; 12 months; Labor market; origin 2020-04; outcome hidden). Reveal outcome. Point to three model endpoints and realized change.
- 1:00–1:20: scroll to the replay interpretation / squared-error concentration; explain 58.87% and retrospective omission.
- 1:20–2:05: switch to Tab C (Predictive atlas; UNRATE; 12 months; Global PCA · 3 factors; RMSE; AR; 2020–2021). Change benchmark to Both baselines; point to evidence and n=24.
- 2:05–2:20: return to deck; advance to slide 9. If website fails, use slide 9 as static evidence and narrate +15.59% → −60.45% verbally (Table 8 of report).

### Slide 9 — More information helps — conditionally. (8:10–9:00)

We began by asking whether more information improves forecasting. The answer is conditional: choose a meaningful benchmark, match the loss to the decision, and test whether improvements persist. No domain beats both baselines on RMSE in every period.

The study uses revised data rather than historical vintages, and overlapping outcomes and multiple comparisons limit inference. The contribution is a reproducible map of predictive information and its failures, not a universally superior model. Thank you.

## Recording and disclosure

The final presentation, including the website demonstration, must fit within ten minutes. For a recording involving a live website, record the entire screen and narration, upload the recording to YouTube, and include the link in the report; the course also allows PowerPoint-recorded slides. The report contains the one-sentence AI acknowledgment; keep it accurate when submitting. The deck uses conventional statistical forecasts from the completed research.

Sources for numerical claims and figures appear in each slide's PowerPoint notes. No models were refitted to create these slides.
