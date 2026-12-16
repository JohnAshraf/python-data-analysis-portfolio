# Project 3: Movie analysis (3,803 films)

What do budgets, genres, release timing and studios tell us about a film's financial and critical performance?
Data: a TMDB-style workbook with seven sheets (movies, finance, release, companies, cast, crew) merged on film id.

![Genres](figures/02_genres.png)

## Data cleaning decisions (and why)

| Problem in the first version | Fix |
|---|---|
| Budget or revenue = 0 treated as a real number (15% and 22% of films) | Treated as **missing**; values under $100k (e.g. a budget of $10) are also placeholders. 2,846 films have usable budget *and* revenue |
| "return_on_investment" = revenue − budget, which is **profit** | ROI = (revenue − budget) ÷ budget, so 1.0 means revenue is double the budget |
| Genres split on spaces, so "Science Fiction" became "Science" and "Fiction" | Multi-word genres kept intact |
| Language code `xx` recoded to `fr` | Left alone (TMDB uses `xx` for "no language"; only 1 film) |
| Ratings from films with a handful of votes | Ratings analysed only for films with at least 50 votes |

## Key findings

* **76% of films with finance data were profitable**; the median film earned 2.2x its budget (ROI 1.21).
* **Genres.** Animation, Adventure, Fantasy and Family have the highest median revenue ($125M to $210M). Horror, Music and Animation have the highest median ROI (1.75 to 1.96); Horror achieves this with small budgets (median revenue about $52M, 83% profitable). Drama is the most common genre (47% of films) but has ROI 0.94 and a 70% profit rate. Western is weakest (ROI 0.27, only 41 films with finance data).
* **Budget vs revenue.** On log scales, revenue grows as budget^0.92 (r = 0.60): a 10% bigger budget goes with roughly 9% more revenue, so returns per dollar fall as budgets grow.
* **Release timing.** Median revenue is highest for June ($129M), May, July, and Nov to Dec, and lowest for September ($37M). Studios schedule their biggest films in those windows, so this mixes timing with film size.
* **Ratings.** Rating is only weakly related to revenue (Spearman ρ = 0.16). Longer films are rated higher (ρ = 0.44).
* **Companies and directors.** Warner Bros., Universal, Paramount, Fox and Disney lead on credited revenue; Peter Jackson, Sam Raimi and Christopher Nolan have the highest median director revenue (8 to 12 films each).

![Budget vs revenue](figures/04_budget_revenue.png)

## Caveats

* Revenue and budget are **not inflation-adjusted**, so decade comparisons overstate growth.
* Company totals credit every co-producer with a film's full revenue, so they overlap.
* 94.8% of films are English-language, and the dataset covers films that reached wide audiences; conclusions do not generalise to all films.
* All findings are associations, not causal effects.

## Reproduce

```bash
pip install -r requirements.txt
python -m pytest -q tests                  # 6 tests
python src/make_figures.py                 # tables in results/, figures in figures/
jupyter notebook notebooks/01_movies_analysis.ipynb
```

```
src/movies.py          loading, cleaning, parsing, analysis tables
src/make_figures.py    all figures and result tables
tests/                 unit tests for the cleaning rules
data/                  movies_cleaned.xlsx (source workbook)
```
