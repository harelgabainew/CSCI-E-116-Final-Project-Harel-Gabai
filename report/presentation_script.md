# MacroSignal presentation guide

Harel Gabai, CSCI E-116, Fall 2026

[Watch the presentation on YouTube (9:57)](https://youtu.be/sCbMmxhg5Gw) · [PowerPoint](Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Presentation.pptx) · [Slide PDF](Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Presentation.pdf) · [Report](Harel_Gabai_CSCI_E-116_Final_Project_MacroSignal_Report.pdf)

### Slide 1. MacroSignal

When does looking beyond a series’ own history help us forecast it? The same information can reduce errors for one outcome and increase them for another.

### Slide 2. Where does predictive information exist?

Follow the highlighted stock market links to consumer prices, industrial production and unemployment. Each link represents a question. Do stock indicators improve the forecast for that target one month ahead?

### Slide 3. The data behind MacroSignal

The November 2026 FRED-MD vintage spans 814 months and contains 126 indicators. Three outcomes at four horizons give 12 forecasting tasks. Production and price changes are measured in log points. Unemployment changes are measured in percentage points.

### Slide 4. From indicators to forecasts

Of the 126 series, 125 passed the initial screen. Removing the target leaves 124 candidate predictors. Each domain model combines one principal component with six recent changes in the target.

### Slide 5. The mathematics behind MacroSignal

Principal component analysis summarizes shared variation in the indicators. A separate regression predicts the cumulative change at each horizon. The 13 specifications include two benchmarks, an autoregression and a forecast of zero change.

### Slide 6. How do we know it works?

For a one-year forecast in April 2020, the latest training example begins in April 2019. Its outcome is already known. The April 2020 forecast can only be scored in April 2021. Comparing all models at 221 common test dates gives 34,476 forecasts.

### Slide 7. Where additional information helps

Each cell compares a domain model with the better of the two benchmarks on root mean squared error (RMSE). All eight improvements are for consumer prices. Stock market information lowers one-month RMSE by 2.46%. At twelve months, housing lowers it by 0.32%.

### Slide 8. When more information makes forecasts worse

For twelve-month unemployment, the labor model lowers mean absolute error by 2.86% against zero change but raises RMSE by 40.01%. The largest spike is the forecast made in April 2020. How far did the model miss?

### Slide 9. Inside MacroSignal

Open [Historical replay in MacroSignal](https://macrosignal.harel-gabai-7431.chatgpt.site/) and select the April 2020 unemployment example. The labor model projected 38.4% unemployment a year later. The observed rate was 6.1%. This one forecast accounts for 58.87% of the model’s total squared error.

The [demonstration instructions](demo_instructions.md) also show how to hold the predictions fixed and change the benchmark in Predictive atlas. For the three-factor model in 2020–2021, skill moves from +15.59% against the autoregression to −60.45% against the better benchmark.

### Slide 10. Which RMSE gains held up over time?

Of 96 comparisons, 48 beat the autoregression and eight beat both benchmarks over the full test period. None beat both benchmarks in all four periods. The evidence for improvement depends on the target, horizon and period.
