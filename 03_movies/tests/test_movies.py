import sys, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import movies as mv

def test_multiword_genres_kept_intact():
    assert mv.parse_genres("Action Adventure Science Fiction") == ["Action", "Adventure", "Science Fiction"]
    assert mv.parse_genres("TV Movie Drama") == ["TV Movie", "Drama"]
    assert mv.parse_genres("") == [] and mv.parse_genres(None) == []

def test_parse_names_handles_bad_input():
    assert mv.parse_names('[{"name": "A", "id": 1}, {"name": "B", "id": 2}]') == ["A", "B"]
    assert mv.parse_names("not json") == [] and mv.parse_names(None) == []

def _df():
    return pd.DataFrame({"id": [1, 2, 3, 4], "budget": [100_000_000, 0, 10, 50_000_000], "revenue": [300_000_000, 5_000_000, 10_000_000, 0],
                         "runtime": [100, 0, 90, 120], "vote_average": [7.0, 6.0, 8.0, 5.0], "vote_count": [500, 10, 80, 200],
                         "release_date": ["2010-05-01", "2011-06-01", None, "2012-12-25"], "original_language": ["en", "xx", "fr", "en"],
                         "genres": ["Action", "Drama", "Comedy", "Horror"], "production_companies": ["[]"] * 4, "production_countries": ["[]"] * 4})

def test_zero_and_placeholder_money_become_missing():
    d = mv.clean(_df())
    assert d.budget_valid.isna().tolist() == [False, True, True, False]       # 0 and $10 are not real budgets
    assert d.revenue_valid.isna().tolist() == [False, False, False, True]

def test_roi_is_return_multiple_not_profit():
    d = mv.clean(_df())
    assert d.loc[0, "profit"] == 200_000_000 and d.loc[0, "roi"] == 2.0       # revenue = 3x budget -> ROI 2.0
    assert d.roi.isna().tolist() == [False, True, True, True]

def test_runtime_zero_and_low_vote_counts_are_missing():
    d = mv.clean(_df())
    assert np.isnan(d.loc[1, "runtime"]) and d.rating.isna().tolist() == [False, True, False, False]

def test_language_code_not_recoded():
    assert mv.clean(_df()).loc[1, "original_language"] == "xx"
