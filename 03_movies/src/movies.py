"""
Movie analysis (TMDB-style data, 3,803 films across 7 sheets).

Fixes vs. the first version of this analysis
  * budget / revenue of 0 (or an implausible placeholder < $100k) are MISSING values, not real zeros
  * "return on investment" = (revenue - budget) / budget  (the first version used revenue - budget, which is profit)
  * multi-word genres ("Science Fiction", "TV Movie") are kept intact instead of being split on spaces
  * the language code 'xx' (= no linguistic content in TMDB) is kept as is rather than recoded to French
"""
import json, re
import numpy as np, pandas as pd

MIN_VALID_MONEY = 100_000          # budgets/revenues below this are treated as missing/placeholder
MIN_VOTES = 50                      # ratings with fewer votes are too noisy to analyse
MULTI_WORD_GENRES = {"Science Fiction": "Science_Fiction", "TV Movie": "TV_Movie"}


def parse_genres(s):
    if not isinstance(s, str) or not s.strip():
        return []
    for k, v in MULTI_WORD_GENRES.items():
        s = s.replace(k, v)
    return [g.replace("_", " ") for g in s.split()]


def parse_names(s, key="name"):
    """'[{"name": "A", "id": 1}, ...]' -> ['A', ...]  (empty list on missing or malformed input)"""
    try:
        return [d[key] for d in json.loads(s)]
    except (TypeError, ValueError, KeyError):
        return []


def load(path="data/movies_cleaned.xlsx") -> pd.DataFrame:
    x = pd.ExcelFile(path)
    df = (x.parse("Movies").merge(x.parse("Finance"), on="id").merge(x.parse("Release"), on="id")
           .merge(x.parse("Companies"), on="id").merge(x.parse("Crew")[["id", "director"]], on="id"))
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    d = df.copy()
    d["release_date"] = pd.to_datetime(d["release_date"], errors="coerce")
    d["year"] = d["release_date"].dt.year; d["month"] = d["release_date"].dt.month; d["decade"] = (d["year"] // 10 * 10)
    d["budget_valid"] = d["budget"].where(d["budget"] >= MIN_VALID_MONEY)
    d["revenue_valid"] = d["revenue"].where(d["revenue"] >= MIN_VALID_MONEY)
    d["profit"] = d["revenue_valid"] - d["budget_valid"]
    d["roi"] = d["profit"] / d["budget_valid"]                          # 1.0 = revenue is double the budget
    d["profitable"] = np.where(d["profit"].notna(), d["profit"] > 0, np.nan)
    d["runtime"] = d["runtime"].where(d["runtime"] > 0)
    d["rating"] = d["vote_average"].where(d["vote_count"] >= MIN_VOTES)
    d["genre_list"] = d["genres"].map(parse_genres)
    d["company_list"] = d["production_companies"].map(parse_names)
    d["country_list"] = d["production_countries"].map(parse_names)
    d["is_english"] = d["original_language"].eq("en")
    return d


def explode(d, col):
    return d.explode(col).rename(columns={col: col.replace("_list", "")}).dropna(subset=[col.replace("_list", "")])


def genre_table(d, min_n=30):
    e = explode(d, "genre_list")
    g = e.groupby("genre").agg(films=("id", "size"), median_budget=("budget_valid", "median"), median_revenue=("revenue_valid", "median"),
                               median_roi=("roi", "median"), pct_profitable=("profitable", "mean"), median_rating=("rating", "median"),
                               n_with_finance=("roi", "count"))
    g["share_of_films_pct"] = (g["films"] / len(d) * 100).round(1)
    return g[g.films >= min_n].sort_values("films", ascending=False)


def yearly_table(d, since=1980):
    t = d[d.year >= since].groupby("year").agg(films=("id", "size"), median_budget=("budget_valid", "median"), median_revenue=("revenue_valid", "median"),
                                              median_roi=("roi", "median"))
    return t


def month_table(d):
    return d.groupby("month").agg(films=("id", "size"), median_revenue=("revenue_valid", "median"), median_roi=("roi", "median"), n_finance=("roi", "count"))


def company_table(d, min_films=10):
    e = explode(d, "company_list")
    c = e.groupby("company").agg(films=("id", "size"), total_revenue=("revenue_valid", "sum"), median_revenue=("revenue_valid", "median"),
                                 median_roi=("roi", "median"), median_rating=("rating", "median"), n_finance=("roi", "count"))
    return c[c.films >= min_films].sort_values("total_revenue", ascending=False)


def director_table(d, min_films=8):
    t = d.dropna(subset=["director"]).groupby("director").agg(films=("id", "size"), median_revenue=("revenue_valid", "median"),
                                                               median_rating=("rating", "median"), n_finance=("revenue_valid", "count"))
    return t[(t.films >= min_films) & (t.n_finance >= 5)].sort_values("median_revenue", ascending=False)


def loglog_fit(d):
    """OLS of log10(revenue) on log10(budget): slope = elasticity, plus Pearson r on the logs."""
    v = d.dropna(subset=["budget_valid", "revenue_valid"]); x, y = np.log10(v.budget_valid), np.log10(v.revenue_valid)
    slope, icpt = np.polyfit(x, y, 1); return {"n": len(v), "slope": slope, "intercept": icpt, "r": float(np.corrcoef(x, y)[0, 1])}
