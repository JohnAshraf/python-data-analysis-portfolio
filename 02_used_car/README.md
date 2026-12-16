# Project 2: Used-car price prediction

Predict a used car's listing price from brand, model, age, mileage, engine, transmission, fuel, colour and accident history.
**188,533 listings, 12 raw columns, regression on log(price).**

![Model comparison](figures/04_model_comparison.png)

| Model | R² (log price) | Median abs. error | RMSE ($) |
|---|---|---|---|
| Median baseline | −0.003 | $15,298 | 75,703 |
| Ridge | 0.613 | $7,360 | 69,954 |
| Random forest | 0.657 | $6,568 | 68,741 |
| HistGradientBoosting | 0.660 | $6,588 | 68,673 |
| **LightGBM** | **0.661** | **$6,592** | **68,558** |

*80/20 split (random_state 42), 37,707 held-out cars.*

## What this project shows

* **Honest evaluation.** Predicting the median for every car already gives an RMSE of $75.7k, so dollar RMSE barely separates models: it is dominated by a few extreme prices (the maximum is $2.95M). I report log-scale R², median error and RMSE excluding the top 1% alongside it.
* **Leak-free pipeline.** Imputation and categorical encoding are fitted on the training split only (target encoding uses internal cross-fitting; LightGBM uses native categoricals with early stopping). The first version scaled the whole dataset before splitting.
* **No rows dropped.** The first version deleted rows with missing fuel type, accident or engine values. Here the engine string is parsed into horsepower, displacement and cylinders, missing fuel is recovered from the engine text, and the remaining gaps are handled inside the model, so it can score every car.
* **Negative results reported.** Trim keywords from the model name and extra tuning changed R² by only ±0.002 (`results/lgbm_experiments.json`), so I kept the simpler model.

## Findings

* **Age and mileage drive price**: together about 69% of the model's total gain. Value falls steeply in the first years; cars with a reported accident sell for less.
* **Mid-priced cars ($15k to $55k)** are predicted to within about 18 to 25% (median). The cheapest decile (about 51%) and the most expensive (about 41%) are hardest.
* The remaining error is mostly information the listing does not contain (condition, options, location).

![Predictions](figures/05_predictions.png)

## Reproduce

```bash
pip install -r requirements.txt
# put train.csv in data/   (not included in the repo; Kaggle-style used-car dataset)
python -m pytest -q tests                      # 6 tests
for m in baseline ridge rf hgb lgbm; do python src/used_car.py --model $m; done
python src/make_figures.py
jupyter notebook notebooks/01_used_car.ipynb
```

```
src/used_car.py        feature engineering, pipelines, metrics, CLI
src/make_figures.py    EDA and result figures
tests/                 unit tests for parsing and metrics
results/               metrics, predictions, comparison and error tables
```

## Limitations and next steps

* One random split; add k-fold CV for confidence intervals on the metrics.
* `test.csv` has no prices, so it cannot be scored here.
* Ideas: quantile regression for price ranges, grouped CV by model, and SHAP for per-car explanations.
