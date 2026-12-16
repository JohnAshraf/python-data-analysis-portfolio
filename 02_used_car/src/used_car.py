"""
Used-car price prediction: feature engineering, leak-free pipelines, evaluation.

    python src/used_car.py --model lgbm          # baseline | ridge | hgb | rf | lgbm
Results go to results/metrics_<model>.json and results/pred_<model>.csv

Design choices
  * every row is kept (the original notebook dropped rows with missing values; a deployed model cannot do that)
  * all imputation / encoding is fitted INSIDE the training fold only (no leakage from the test split)
  * target = log(price): price is heavily right-skewed; errors are reported on both log and dollar scales
"""
import argparse, json, time, re
import numpy as np, pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score, median_absolute_error
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, TargetEncoder, StandardScaler
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.dummy import DummyRegressor

REF_YEAR = 2024
NUM = ["milage", "car_age", "miles_per_year", "horsepower", "engine_l", "cylinders", "n_speeds", "accident", "clean_title"]
CAT_HIGH = ["brand", "model", "ext_col", "int_col"]
CAT_LOW = ["fuel", "trans_type"]
SEED = 42


def _num(s, pattern):
    return pd.to_numeric(s.str.extract(pattern, flags=re.I)[0], errors="coerce")


def engineer(df: pd.DataFrame) -> pd.DataFrame:
    d = pd.DataFrame(index=df.index)
    eng = df["engine"].fillna("")
    d["horsepower"] = _num(eng, r"(\d+\.?\d*)\s*HP")
    d["engine_l"] = _num(eng, r"(\d+\.?\d*)\s*L(?:iter)?\b")
    d["cylinders"] = _num(eng, r"(\d+)\s*Cylinder")
    # fuel: use the column, fall back to the engine text when it is missing or a dash
    fuel = df["fuel_type"].where(~df["fuel_type"].isin(["–", "not supported"]))
    from_engine = np.select([eng.str.contains("Electric", case=False) & ~eng.str.contains("Hybrid|Gasoline", case=False),
                             eng.str.contains("Diesel", case=False), eng.str.contains("Hybrid", case=False),
                             eng.str.contains("Flex", case=False), eng.str.contains("Gasoline", case=False)],
                            ["Electric", "Diesel", "Hybrid", "E85 Flex Fuel", "Gasoline"], default="Unknown")
    d["fuel"] = fuel.fillna(pd.Series(from_engine, index=df.index))
    t = df["transmission"].fillna("")
    d["trans_type"] = np.select([t.str.contains("CVT", case=False), t.str.contains("Dual|DCT", case=False),
                                 t.str.contains(r"M/T|Manual", case=False), t.str.contains(r"A/T|Auto", case=False)],
                                ["CVT", "Dual-clutch", "Manual", "Automatic"], default="Other")
    d["n_speeds"] = _num(t, r"(\d+)-Speed")
    d["accident"] = df["accident"].map({"None reported": 0, "At least 1 accident or damage reported": 1})      # NaN stays NaN
    d["clean_title"] = (df["clean_title"] == "Yes").astype(int)
    d["car_age"] = REF_YEAR - df["model_year"]
    d["milage"] = df["milage"]
    d["miles_per_year"] = df["milage"] / (d["car_age"].clip(lower=0) + 1)
    d["brand"] = df["brand"]; d["model"] = df["model"]
    d["ext_col"] = df["ext_col"].fillna("Unknown"); d["int_col"] = df["int_col"].fillna("Unknown")
    return d


def load_xy(path="data/train.csv"):
    raw = pd.read_csv(path)
    return engineer(raw), np.log1p(raw["price"].to_numpy()), raw["price"].to_numpy()


def make_model(name: str):
    num = Pipeline([("imp", SimpleImputer(strategy="median", add_indicator=True))])
    if name == "baseline":
        return DummyRegressor(strategy="median")
    if name == "lgbm":
        import lightgbm as lgb
        return lgb.LGBMRegressor(n_estimators=900, learning_rate=0.06, num_leaves=63, min_child_samples=40, subsample=0.8, subsample_freq=1,
                                 colsample_bytree=0.8, reg_lambda=1.0, cat_smooth=20, cat_l2=10, max_cat_to_onehot=8, random_state=SEED, n_jobs=1, verbose=-1)
    pre = ColumnTransformer([
        ("num", num, NUM),
        ("hi", TargetEncoder(target_type="continuous", random_state=SEED), CAT_HIGH),    # fitted with internal CV: no target leakage
        ("lo", OneHotEncoder(handle_unknown="ignore", min_frequency=50), CAT_LOW)], sparse_threshold=0)
    if name == "ridge":
        return Pipeline([("pre", pre), ("sc", StandardScaler()), ("m", Ridge(alpha=3.0))])
    if name == "hgb":
        return Pipeline([("pre", pre), ("m", HistGradientBoostingRegressor(max_iter=500, learning_rate=0.06, max_leaf_nodes=48, l2_regularization=1.0, early_stopping=True, random_state=SEED))])
    if name == "rf":
        return Pipeline([("pre", pre), ("m", RandomForestRegressor(n_estimators=60, max_depth=18, min_samples_leaf=5, max_samples=0.35, n_jobs=1, random_state=SEED))])
    raise ValueError(name)


def metrics(y_log, p_log, y_usd):
    p_usd = np.expm1(p_log); cap = np.quantile(y_usd, 0.99); m = y_usd <= cap
    return {"rmse_usd": float(np.sqrt(mean_squared_error(y_usd, p_usd))), "mae_usd": float(mean_absolute_error(y_usd, p_usd)),
            "median_abs_error_usd": float(median_absolute_error(y_usd, p_usd)),
            "rmse_usd_excl_top1pct": float(np.sqrt(mean_squared_error(y_usd[m], p_usd[m]))),
            "rmsle": float(np.sqrt(mean_squared_error(y_log, p_log))), "r2_log": float(r2_score(y_log, p_log)), "r2_usd": float(r2_score(y_usd, p_usd))}


def split(X, y_log, y_usd, test_size=0.2):
    return train_test_split(X, y_log, y_usd, test_size=test_size, random_state=SEED)


def fit_predict(name, Xtr, ytr, Xte):
    m = make_model(name)
    if name == "lgbm":
        import lightgbm as lgb
        Xtr = Xtr.copy(); Xte = Xte.copy()
        cats = CAT_HIGH + CAT_LOW
        for c in cats:
            ct = pd.CategoricalDtype(sorted(Xtr[c].astype(str).unique()))
            Xtr[c] = Xtr[c].astype(str).astype(ct); Xte[c] = Xte[c].astype(str).astype(ct)          # unseen levels -> NaN
        Xtr_fit, Xval, ytr_fit, yval = train_test_split(Xtr, ytr, test_size=0.1, random_state=SEED)
        m.fit(Xtr_fit, ytr_fit, eval_set=[(Xval, yval)], callbacks=[lgb.early_stopping(60, verbose=False)])
        return m, m.predict(Xte)
    m.fit(Xtr, ytr)
    return m, m.predict(Xte)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--model", required=True); ap.add_argument("--data", default="data/train.csv")
    a = ap.parse_args()
    X, ylog, yusd = load_xy(a.data)
    Xtr, Xte, ltr, lte, utr, ute = split(X, ylog, yusd)
    t0 = time.time(); m, p = fit_predict(a.model, Xtr, ltr, Xte); secs = time.time() - t0
    res = metrics(lte, p, ute); res.update({"model": a.model, "seconds": round(secs, 1), "n_train": len(Xtr), "n_test": len(Xte)})
    if a.model == "lgbm": res["best_iteration"] = int(m.best_iteration_)
    json.dump(res, open(f"results/metrics_{a.model}.json", "w"), indent=1)
    pd.DataFrame({"actual": ute, "pred": np.expm1(p)}).to_csv(f"results/pred_{a.model}.csv", index=False)
    if a.model == "lgbm":
        pd.Series(m.booster_.feature_importance("gain"), index=Xtr.columns).sort_values(ascending=False).to_csv("results/lgbm_importance.csv", header=["gain"])
    print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in res.items()})
