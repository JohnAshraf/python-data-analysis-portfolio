import sys, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import used_car as uc

RAW = pd.DataFrame({
    "brand": ["MINI", "Tesla", "Ford", "BMW"], "model": ["Cooper S Base", "Model S", "F-150 XLT", "M3"], "model_year": [2007, 2020, 2015, 2018],
    "milage": [213000, 20000, 90000, 40000],
    "fuel_type": ["Gasoline", None, "–", "Gasoline"],
    "engine": ["172.0HP 1.6L 4 Cylinder Engine Gasoline Fuel", "Dual Motor - Electric", "3.5L V6 Engine Twin Turbo Diesel", None],
    "transmission": ["A/T", "Single-Speed Fixed Gear", "10-Speed Automatic", "6-Speed M/T"],
    "ext_col": ["Yellow", None, "Black", "Red"], "int_col": ["Gray", "Black", None, "Black"],
    "accident": ["None reported", "At least 1 accident or damage reported", None, "None reported"], "clean_title": ["Yes", None, "Yes", "Yes"]})

def test_engine_parsing():
    d = uc.engineer(RAW)
    assert d.loc[0, ["horsepower", "engine_l", "cylinders"]].tolist() == [172.0, 1.6, 4.0]
    assert d.loc[2, "engine_l"] == 3.5 and np.isnan(d.loc[2, "horsepower"]) and np.isnan(d.loc[3, "engine_l"])

def test_fuel_falls_back_to_engine_text():
    d = uc.engineer(RAW)
    assert d.fuel.tolist() == ["Gasoline", "Electric", "Diesel", "Gasoline"]

def test_transmission_and_speeds():
    d = uc.engineer(RAW)
    assert d.trans_type.tolist() == ["Automatic", "Other", "Automatic", "Manual"]
    assert d.loc[2, "n_speeds"] == 10 and d.loc[3, "n_speeds"] == 6

def test_accident_and_title_flags_keep_missing_information():
    d = uc.engineer(RAW)
    assert d.accident.iloc[[0, 1]].tolist() == [0, 1] and np.isnan(d.accident.iloc[2])
    assert d.clean_title.tolist() == [1, 0, 1, 1]

def test_no_rows_dropped_and_age():
    d = uc.engineer(RAW)
    assert len(d) == len(RAW) and d.car_age.tolist() == [17, 4, 9, 6]

def test_metrics_perfect_prediction():
    y = np.log1p(np.array([1000., 20000., 35000.]))
    m = uc.metrics(y, y, np.array([1000., 20000., 35000.]))
    assert m["rmse_usd"] < 1e-6 and abs(m["r2_log"] - 1) < 1e-12
