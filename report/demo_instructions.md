# Investigating the April 2020 forecast and the benchmark choice

Slide 8 asks how far the labor model missed the April 2021 unemployment rate. Open [MacroSignal](https://macrosignal.harel-gabai-7431.chatgpt.site/) from slide 9 of the [presentation](Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Presentation.pptx) to investigate. The two exercises below take about 2 minutes and 20 seconds. You can also [watch the recorded presentation](https://youtu.be/sCbMmxhg5Gw) or follow the [slide guide](presentation_script.md).

Open three tabs at [MacroSignal](https://macrosignal.harel-gabai-7431.chatgpt.site/). A [local build](../docs/REPRODUCIBILITY.md) also works. Keep the [offline evidence](demo_fallback.html) and [slide PDF](Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Presentation.pdf) ready.

| Demo clock | Action and evidence |
|---|---|
| 0:00–0:15 | **A · Research Discoveries.** Introduce the question about economic information. The production example is one starting point. |
| 0:15–1:00 | **B · Historical Replay.** Preselect **Investigate April 2020**. Confirm 2020-04, Unemployment, 12 months and Labor market. Keep the outcome hidden. Compare the implied rates of 38.4% for labor, 28.5% for AR and 14.8% for zero change. Select **Reveal outcome**. April 2021 unemployment was 6.1%. |
| 1:00–1:20 | One miss of 32.34 percentage points accounts for 58.87% of this model’s squared error. Open the retrospective sensitivity analysis. Omitting April moves RMSE skill against zero from −40.01% to +6.20%. Keep April in the primary result. |
| 1:20–2:05 | **C · Predictive Atlas.** Preselect Unemployment, 12 months, Global PCA · 3 factors, RMSE, AR and 2020–2021. Point to +15.59% across 24 origins. Change only Benchmark to **Both baselines**. Skill becomes −60.45% because zero change has lower aggregate RMSE. |
| 2:05–2:20 | Return to slide 10. Compare the gains over the full test period with those that held up in all four periods. |

For an offline walkthrough, use [the saved examples](demo_fallback.html). Reveal the outcome after comparing the three forecasts. [Report Tables 8–10](Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Report.pdf) give the benchmark comparisons, the April forecast and the sensitivity calculation.
