# Project 4: Titanic survival, from hand-written rules to honest evaluation

The first version of this project (a course exam) predicted survival with hand-written `if` rules and scored **83.5%**.
Here I reproduce those rules exactly and then test the claim properly.

![Honest comparison](figures/02_accuracy_comparison.png)

## What I found

| Model | Accuracy | How it was measured |
|---|---|---|
| Everyone dies | 61.6% | all 891 passengers |
| Sex only | 78.7% | all 891 passengers |
| Hand-tuned rules (exam) | 83.5% | **in-sample**: tuned and scored on the same passengers |
| Same kind of rules, re-tuned | **81.8% ± 2.4** | tuned on 70%, scored on unseen 30% (40 random splits) |
| Logistic regression | 82.2% ± 2.4 | 5-fold CV x 10 repeats |
| Random forest | 82.8% ± 2.4 | same |
| Gradient boosting | 82.8% ± 2.0 | same |
| Decision tree | 81.2% ± 2.6 | same |

* **The 83.5% was optimistic by about 2 points.** Re-tuning the same style of rule on part of the data and testing on the rest gives 81.8% (tuning gains 1.9 points on the training portion that vanish on unseen passengers).
* **ML adds about one point over honest rules, not five.** The three stronger models are statistically indistinguishable, so I chose the interpretable logistic regression.
* **Hold-out check (n = 179):** logistic regression 83.2% accuracy, AUC 0.87, precision 0.79, recall 0.77. The sampling error at this size is about ±2.8 points.
* **Sex and title carry most of the signal.** Women survived at 74% vs 19% for men; first-class women 97%, third-class men 14%. In the model, the title "Master" (boys) multiplies survival odds about 6x, "Mr" divides them by about 3.

![Final model](figures/03_final_model.png)

## Method

* **Features:** class, sex, age, family size, alone flag, log fare, cabin known, port, and the **title** parsed from the name; 177 missing ages get a median fill plus a "missing" flag.
* **No leakage:** imputation, scaling and encoding live inside the scikit-learn pipeline and are fitted on training folds only.
* **Rule-tuning simulation:** random search over the thresholds of the exam's rule family (boy age cut-off and two first-class male age windows), run on training splits only.

## Reproduce

```bash
pip install -r requirements.txt
python -m pytest -q tests                  # 5 tests, including exact reproduction of the exam accuracies
python src/run_experiments.py              # ~40 s: simulation, CV, hold-out, coefficients -> results/
python src/make_figures.py
jupyter notebook notebooks/01_titanic.ipynb
```

```
src/titanic.py          rules, features, pipelines, rule-tuning simulation
src/run_experiments.py  every experiment, writes results/
src/make_figures.py     all figures
data/titanic_data.csv   the standard 891-passenger training set
```

## Limitations

* 891 passengers: cross-validated differences below about 1 point are noise.
* Survival here reflects 1912 evacuation rules ("women and children first", class access to boats); the model describes the past and is not a general survival predictor.
