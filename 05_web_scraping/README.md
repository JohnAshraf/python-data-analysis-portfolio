# Project 5: Web scraping and Python-to-MySQL

Three small, reproducible pieces: a listing scraper with an offline-testable parser, a link-extraction notebook,
and a MySQL analysis notebook whose credentials live **outside** the code.

| Notebook | What it shows |
|---|---|
| `01_century21_listings.ipynb` | Scrape one search page → one record per listing → numeric cleaning → price analysis |
| `02_link_extraction.ipynb` | Extract and summarise every hyperlink on a public page |
| `03_mysql_from_python.ipynb` | Connect to the BikeStore database from Python, run SQL, chart monthly revenue |

![Price distribution and price vs size](figures/price_distribution.png)

## Scraper design

`src/century21_scraper.py` parses **each property card into one record** (address, price, beds, baths, sq ft, ZIP, URL path).
The first version collected beds, baths, prices and square footage into four separate lists; if one listing lacked a field,
every later value would silently shift into the wrong row. The card-based parser prevents that, turns missing values into `<NA>`,
and converts text such as `$1,695,000` to integers (the original homework item).

* **Verified:** on the saved results page from the original notebook (24 listings) the new parser returns the *same* bedrooms, prices and square footage as the original lists.
* **Tested:** `tests/test_parser.py` uses a synthetic page with a missing price and a missing square footage (4 tests).
* **Polite by default:** descriptive User-Agent, timeout, fixed delay, `raise_for_status()`.

## Credentials: no passwords in code

`src/db.py` reads `DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME` from environment variables or a local `.env` file.
`.env` is in `.gitignore`; `.env.example` shows the format. If `DB_PASSWORD` is missing the code stops with a clear message.

```bash
cp .env.example .env          # then edit .env
pip install -r requirements.txt
python -m pytest -q tests
jupyter notebook notebooks/
```

`tools/scrub_secret.py` removes a leaked secret from existing notebooks (code, outputs and metadata) without printing it.

## Findings (page of 24 Chicago listings)

* Median list price about **$450k**, mean about **$774k**: a long right tail of high-end listings.
* Price correlates with square footage (r ≈ 0.76) and bathrooms (r ≈ 0.74), which are themselves related.
* One results page is a sample of one search, not the Chicago market.

## Notes on data and ethics

Check robots.txt and the terms of use before scraping any site, keep volume low, and do not republish scraped data.
This repo does not include scraped CSVs (`data/*.csv` is git-ignored) and the notebook does not display addresses.
The figure and summary statistics come from a page you saved when you ran the original notebook.
