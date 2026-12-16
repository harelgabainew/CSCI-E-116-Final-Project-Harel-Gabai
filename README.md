# MacroSignal

**When More Information Isn't Enough**<br>
Mapping Economic Predictive Information Across Time<br>
Harel Gabai · Harvard Extension School · CSCI E-116 · Dynamic Modeling and Forecasting in Big Data

[Explore MacroSignal](https://macrosignal.harel-gabai-7431.chatgpt.site/) · [Research report](report/Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Report.pdf) · [Slides](report/Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Presentation.pdf) · [Watch the presentation (9:57)](https://youtu.be/sCbMmxhg5Gw) · [Detailed findings](analysis/phase2/FINDINGS.md)

**When does information from other parts of the economy improve a forecast beyond the target’s own history?** MacroSignal compares forecasts of US industrial production, consumer prices and unemployment at 1, 3, 6 and 12 months. The November 2026 FRED-MD snapshot supplies 126 monthly indicators in eight economic domains. At each eligible date, direct regressions use target history alone or add principal components estimated on earlier observations.

## What the comparison shows

- **The benchmark matters.** On root mean squared error (RMSE), 48 of 96 domain comparisons beat target history. Eight beat both target history and zero change. All eight concerned consumer prices, and seven gains were below 1%.
- **A single miss can reverse the ranking.** At twelve months the labor factor reduced mean absolute error for unemployment by 2.86% versus zero change, yet increased RMSE by 40.01%. April 2020 contributed 58.87% of its total squared error.
- **The gains rarely persisted.** In 89 of 96 comparisons, RMSE skill relative to target history changed sign across four periods.

All 13 specifications share 221 test origins, yielding 34,476 scored forecasts. The study uses revised data and overlapping outcomes. The results describe this sample and do not reconstruct the information available on historical release dates.

## Explore the evidence

In **Research Discoveries**, choose a domain, target and horizon. Open **Historical Replay** to predict the April 2021 unemployment rate before revealing it. In **Predictive Atlas**, switch the benchmark while keeping the dates fixed. **Signal Network**, **Forecast Laboratory** and **Factor Inspector** connect model comparisons to predictions, indicators and fitted weights. The AI-economy example illustrates one production forecast.

[Editable report](report/Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Report.docx) · [PowerPoint](report/Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Presentation.pptx) · [Slide guide](report/presentation_script.md) · [Demonstration](report/demo_instructions.md) · [Offline evidence](report/demo_fallback.html)

## Run locally

Use Python 3.13, Git and an activated virtual environment. The checkout includes the pinned inputs and results. Build the application from source with Node 24 and npm.

```sh
python -m pip install -r requirements.txt -e .
python scripts/restore_sources.py --check
python scripts/export_frontend.py
python scripts/compact_frontend.py
python scripts/export_phase2.py
cd frontend
npm ci
npm run build
cd ..
python scripts/serve.py
```

Open [localhost:4173](http://127.0.0.1:4173). For a full numerical rerun, use `python scripts/reproduce_submission.py --output ../reproduction` from the project root in the Python environment. Choose a new external directory. This comparison runs independently of the application.

## Project map

| Path | Contents |
|---|---|
| [Methodology](docs/METHODOLOGY.md) · [Data](docs/DATA.md) · [Reproducibility](docs/REPRODUCIBILITY.md) | Study design, provenance, setup, tests and validation |
| [config](config/) · [data](data/) · [src/macrosignal](src/macrosignal/) | Frozen specification, monthly inputs and forecasting code |
| [artifacts](artifacts/) · [analysis/phase2](analysis/phase2/) | Forecasts, factors, diagnostics and matched comparisons |
| [scripts](scripts/) · [tests](tests/) · [frontend](frontend/) | Execution, independent checks and interactive application |
| [report](report/) | Editable and reading copies of the academic deliverables |

This original course project uses the interactive application for Option B. No previously submitted analysis was reused. ChatGPT and OpenAI Codex were used to assist with project development, analysis, and preparation of project materials.
