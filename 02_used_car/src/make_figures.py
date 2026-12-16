"""EDA + model-comparison figures for the used-car project (run from the project root after training all models)."""
import json, glob, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
import sys; sys.path.insert(0, "src"); import used_car as uc
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 11})
raw = pd.read_csv("data/train.csv"); X = uc.engineer(raw); X["price"] = raw["price"]
B = "#1f77b4"; R = "#d62728"

# 1 price distribution raw vs log
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
ax[0].hist(raw.price.clip(upper=200_000) / 1e3, bins=60, color=B, edgecolor="white"); ax[0].set(title="Price (clipped at $200k for display)", xlabel="Price ($ thousands)", ylabel="Cars")
ax[1].hist(np.log10(raw.price), bins=60, color=R, edgecolor="white"); ax[1].set(title="log10(price): far more symmetric", xlabel="log10 price")
fig.suptitle(f"Price is heavily right-skewed (median ${raw.price.median():,.0f}, max ${raw.price.max():,.0f})", fontweight="bold"); plt.tight_layout(); fig.savefig("figures/01_price_distribution.png", dpi=170); plt.close()

# 2 age and mileage vs price
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
g = X.groupby("car_age").price.median(); g = g[g.index <= 30]; ax[0].plot(g.index, g.values / 1e3, marker="o", color=B); ax[0].set(title="Median price by car age", xlabel="Age (years)", ylabel="Median price ($k)")
bins = pd.qcut(X.milage, 12, duplicates="drop"); g2 = X.groupby(bins, observed=True).price.median()
ax[1].plot(range(len(g2)), g2.values / 1e3, marker="o", color=R); ax[1].set(title="Median price by mileage band (12 equal-size bands)", xlabel="Mileage band (low to high)", ylabel="Median price ($k)")
plt.tight_layout(); fig.savefig("figures/02_age_mileage.png", dpi=170); plt.close()

# 3 brands and accident
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
b = X.groupby(raw.brand).price.agg(["median", "size"]); b = b[b["size"] >= 500].sort_values("median").tail(15)
ax[0].barh(b.index, b["median"] / 1e3, color=B); ax[0].set(title="Median price: top 15 brands (n ≥ 500)", xlabel="Median price ($k)")
a = X.groupby("accident").price.median(); ax[1].bar(["No accident\nreported", "Accident /\ndamage reported"], a.values / 1e3, color=[B, R]); ax[1].set(title="Median price by accident history", ylabel="Median price ($k)")
for i, v in enumerate(a.values / 1e3): ax[1].text(i, v, f"${v:,.1f}k", ha="center", va="bottom")
plt.tight_layout(); fig.savefig("figures/03_brand_accident.png", dpi=170); plt.close()

# 4 model comparison
rows = [json.load(open(f)) for f in sorted(glob.glob("results/metrics_*.json"))]
m = pd.DataFrame(rows).set_index("model").loc[["baseline", "ridge", "rf", "hgb", "lgbm"]]
m.to_csv("results/model_comparison.csv")
lab = {"baseline": "Median baseline", "ridge": "Ridge", "rf": "Random forest", "hgb": "HistGradientBoosting", "lgbm": "LightGBM"}
fig, ax = plt.subplots(1, 3, figsize=(15, 4.4))
for a_, col, ttl, fmt in [(ax[0], "r2_log", "R² on log(price)  (higher is better)", "{:.3f}"), (ax[1], "median_abs_error_usd", "Median absolute error, $  (lower is better)", "${:,.0f}"),
                          (ax[2], "rmse_usd", "RMSE in $  (dominated by extreme prices)", "${:,.0f}")]:
    v = m[col]; a_.barh([lab[i] for i in v.index], v.values, color=[R if i == "lgbm" else "#9aa5b1" for i in v.index]); a_.set_title(ttl, fontsize=10.5)
    for y, val in enumerate(v.values): a_.text(val, y, " " + fmt.format(val), va="center", fontsize=9)
    a_.set_xlim(0, v.max() * 1.25)
plt.tight_layout(); fig.savefig("figures/04_model_comparison.png", dpi=170); plt.close()

# 5 predicted vs actual + error by price band (LightGBM)
p = pd.read_csv("results/pred_lgbm.csv"); p["ape"] = (p.pred - p.actual).abs() / p.actual
fig, ax = plt.subplots(1, 2, figsize=(13, 5))
s = p.sample(6000, random_state=1); ax[0].scatter(s.actual / 1e3, s.pred / 1e3, s=6, alpha=.35, color=B); lim = 150
ax[0].plot([0, lim], [0, lim], color=R, lw=1.5); ax[0].set(xlim=(0, lim), ylim=(0, lim), title="LightGBM: predicted vs actual (test set, ≤ $150k shown)", xlabel="Actual price ($k)", ylabel="Predicted price ($k)")
q = pd.qcut(p.actual, 10); e = p.groupby(q, observed=True).ape.median() * 100
ax[1].bar(range(10), e.values, color=B); ax[1].set(title="Median % error by price decile", xlabel="Price decile (cheapest to most expensive)", ylabel="Median absolute % error")
plt.tight_layout(); fig.savefig("figures/05_predictions.png", dpi=170); plt.close()
e.round(1).to_csv("results/error_by_price_decile.csv")

# 6 feature importance
imp = pd.read_csv("results/lgbm_importance.csv", index_col=0)["gain"]; imp = (imp / imp.sum() * 100).sort_values().tail(12)
fig, ax = plt.subplots(figsize=(8, 5)); ax.barh(imp.index, imp.values, color=B); ax.set(title="LightGBM feature importance (share of total gain)", xlabel="% of total gain")
plt.tight_layout(); fig.savefig("figures/06_feature_importance.png", dpi=170); plt.close()
print(m[["r2_log", "rmsle", "median_abs_error_usd", "mae_usd", "rmse_usd", "rmse_usd_excl_top1pct"]].round(3).to_string())
print(e.round(1).to_string()); print(imp.tail(6).round(1).to_string())
