# Python & Data Analysis Portfolio

Six projects, from a published master's-research analysis to machine learning, data cleaning and web scraping.
Every project has a README, tested code (39 unit tests in total), executed notebooks and reproducible results.

| # | Project | What it demonstrates | Headline |
|---|---|---|---|
| 1 | [**Master's research: biomarkers and gene expression**](01_master_research) | Statistics for biology: ANOVA, Tukey, Welch, qPCR 2^-ΔΔCq, publication figures | Rebuilt the analysis from raw data; found a mislabeled-error-bar problem and a spreadsheet formula error |
| 2 | [**Used-car price prediction**](02_used_car) | Feature engineering, leak-free ML pipelines, honest evaluation (188k rows) | R² 0.66 on log-price; shows dollar RMSE barely beats a median baseline |
| 3 | [**Movie analysis**](03_movies) | Multi-sheet data merging, cleaning of placeholder values, exploratory analysis | Genre, budget, season and studio patterns across 3,803 films |
| 4 | [**Titanic survival**](04_titanic) | Rules vs ML, cross-validation, quantifying overfitting | The hand-tuned 83.5% falls to 81.8% on unseen passengers |
| 5 | [**Web scraping and MySQL**](05_web_scraping) | Robust parsing, credentials kept out of code, Python-to-SQL | Card-based scraper verified against the original results |
| 6 | [**Python fundamentals**](06_python_fundamentals) | Clean, validated, tested programs | Student-records manager and NumPy data prep |

## Common practices across the projects

* **Verification:** results are checked against independent calculations or the original outputs, with tests, not just eyeballed.
* **Honest evaluation:** hold-out sets, cross-validation, no leakage, and reporting when extra effort did not help.
* **Documenting corrections:** each README lists what was wrong in the first version and how it was fixed.
* **Security:** no credentials in code; `.env` files are git-ignored.

## Run anything

```bash
cd 02_used_car            # or any project
pip install -r requirements.txt
python -m pytest -q tests
jupyter notebook notebooks/
```

A companion **SQL & Database Design Portfolio** (BikeStore, Company, Parks & Recreation, four ER exercises) is a [separate repository](https://github.com/JohnAshraf/sql-database-portfolio).

## Portfolio PDF

[`docs/Python_Portfolio.pdf`](docs/Python_Portfolio.pdf) is a 15-page shareable summary of all six projects.
The companion repository [sql-database-portfolio](https://github.com/JohnAshraf/sql-database-portfolio) covers the SQL work.

## Data and attribution

| Project | Data in this repo | Note |
|---|---|---|
| 1 Master's research | Group summaries, per-animal data and raw Cq values from the author's own master's study | Shown with the study's permission; remove `data/` files if the data should not be public |
| 2 Used cars | **Not included** (`train.csv` is large); place it in `02_used_car/data/` | Kaggle-style used-car dataset |
| 3 Movies | `movies_cleaned.xlsx` (TMDB-style dataset) | Check the dataset's terms before reuse |
| 4 Titanic | `titanic_data.csv` | Standard public training set |
| 5 Web scraping | No scraped data | Check a site's robots.txt and terms before scraping |

## License

Code and write-ups: MIT (see `LICENSE`). Third-party datasets keep their own licenses.
