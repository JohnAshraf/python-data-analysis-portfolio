"""Tables and figures for the movie analysis (run from project root)."""
import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
from scipy import stats
sys.path.insert(0, "src"); import movies as mv
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 11})
B, R, G = "#1f77b4", "#d62728", "#2ca02c"
raw = mv.load(); d = mv.clean(raw); out = {}

# 0 data quality
n = len(d); out["films"] = n
out["budget_zero_pct"] = float((raw.budget == 0).mean() * 100); out["revenue_zero_pct"] = float((raw.revenue == 0).mean() * 100)
out["usable_finance"] = int(d.roi.notna().sum()); out["english_pct"] = float(d.is_english.mean() * 100)
fig, ax = plt.subplots(figsize=(7.5, 3.6)); vals = [(raw.budget == 0).mean() * 100, (raw.revenue == 0).mean() * 100, 100 - d.roi.notna().mean() * 100]
ax.barh(["Budget recorded as 0", "Revenue recorded as 0", "Missing either (excluded from ROI)"], vals, color=[R, R, "#9aa5b1"])
for y, v in enumerate(vals): ax.text(v, y, f" {v:.0f}%", va="center")
ax.set(xlim=(0, 45), title="A fifth of the financial fields are placeholders (0), not real values", xlabel="% of 3,803 films"); plt.tight_layout(); fig.savefig("figures/01_data_quality.png", dpi=170); plt.close()

# 1 genres
g = mv.genre_table(d); g.round(3).to_csv("results/genre_table.csv")
gs = g.sort_values("films"); fig, ax = plt.subplots(1, 3, figsize=(15, 5.6), sharey=True)
ax[0].barh(gs.index, gs.films, color=B); ax[0].set(title="Films per genre\n(a film can have several genres)")
gr = g.sort_values("median_revenue").reindex(gs.index); ax[1].barh(gs.index, gs.median_revenue / 1e6, color="#ff7f0e"); ax[1].set(title="Median revenue ($ millions)")
ax[2].barh(gs.index, gs.median_roi, color=G); ax[2].axvline(0, color="k", lw=.8); ax[2].set(title="Median ROI\n(revenue − budget) ÷ budget")
for a in ax: a.grid(axis="x", alpha=.3)
plt.tight_layout(); fig.savefig("figures/02_genres.png", dpi=170); plt.close()

# 2 trends
y = mv.yearly_table(d, 1980); dec = d[d.year >= 1980].groupby("decade").agg(films=("id", "size"), med_budget=("budget_valid", "median"), med_rev=("revenue_valid", "median"))
dec.round(0).to_csv("results/by_decade.csv")
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4)); ax[0].bar(y.index, y.films, color=B); ax[0].set(title="Films per release year in the dataset", xlabel="Year")
x = np.arange(len(dec)); ax[1].bar(x - .2, dec.med_budget / 1e6, .4, label="Median budget", color="#9aa5b1"); ax[1].bar(x + .2, dec.med_rev / 1e6, .4, label="Median revenue", color=R)
ax[1].set_xticks(x); ax[1].set_xticklabels([f"{int(i)}s" for i in dec.index]); ax[1].set(title="Median budget and revenue by decade ($M, not inflation-adjusted)"); ax[1].legend()
plt.tight_layout(); fig.savefig("figures/03_trends.png", dpi=170); plt.close()

# 3 budget vs revenue
fit = mv.loglog_fit(d); out["loglog"] = {k: float(v) for k, v in fit.items()}
v = d.dropna(subset=["budget_valid", "revenue_valid"]); fig, ax = plt.subplots(figsize=(7.5, 6.2))
ax.scatter(v.budget_valid / 1e6, v.revenue_valid / 1e6, s=10, alpha=.35, color=B); xs = np.logspace(np.log10(v.budget_valid.min()), np.log10(v.budget_valid.max()), 50)
ax.plot(xs / 1e6, 10 ** fit["intercept"] * xs ** fit["slope"] / 1e6, color=R, lw=2, label=f"fit: revenue ∝ budget^{fit['slope']:.2f}  (r = {fit['r']:.2f} on logs)")
ax.plot(xs / 1e6, xs / 1e6, color="k", ls="--", lw=1, label="break-even (revenue = budget)"); ax.set(xscale="log", yscale="log", xlabel="Budget ($M, log scale)", ylabel="Revenue ($M, log scale)", title=f"Bigger budgets earn more, but not proportionally  (n = {fit['n']:,})"); ax.legend(loc="upper left")
plt.tight_layout(); fig.savefig("figures/04_budget_revenue.png", dpi=170); plt.close()

# 4 seasonality
mt = mv.month_table(d); mt.round(2).to_csv("results/by_month.csv"); names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
fig, ax = plt.subplots(1, 2, figsize=(13, 4.2)); ax[0].bar(names, mt.median_revenue / 1e6, color=[R if m in (5, 6, 7, 11, 12) else "#9aa5b1" for m in mt.index]); ax[0].set(title="Median revenue by release month ($M)")
ax[1].bar(names, mt.median_roi, color=[R if m in (5, 6, 7, 11, 12) else "#9aa5b1" for m in mt.index]); ax[1].set(title="Median ROI by release month")
plt.tight_layout(); fig.savefig("figures/05_seasonality.png", dpi=170); plt.close()

# 5 companies
c = mv.company_table(d, 10); c.round(2).to_csv("results/company_table.csv"); top = c.head(12).sort_values("total_revenue")
fig, ax = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True); ax[0].barh(top.index, top.total_revenue / 1e9, color=B); ax[0].set(title="Total revenue of films credited ($ billions)\nco-productions count for every credited company")
ax[1].barh(top.index, top.median_roi, color=G); ax[1].axvline(0, color="k", lw=.8); ax[1].set(title="Median ROI per company")
plt.tight_layout(); fig.savefig("figures/06_companies.png", dpi=170); plt.close()

# 6 ratings & runtime
r = d.dropna(subset=["rating", "revenue_valid"]); rho = stats.spearmanr(r.rating, r.revenue_valid); out["rating_revenue_spearman"] = [float(rho.statistic), float(rho.pvalue), len(r)]
rt = d.dropna(subset=["rating", "runtime"]); rho2 = stats.spearmanr(rt.runtime, rt.rating); out["runtime_rating_spearman"] = [float(rho2.statistic), float(rho2.pvalue), len(rt)]
fig, ax = plt.subplots(1, 2, figsize=(13, 4.8)); ax[0].scatter(r.rating, r.revenue_valid / 1e6, s=8, alpha=.3, color=B); ax[0].set(yscale="log", xlabel=f"Average rating (films with ≥ {mv.MIN_VOTES} votes)", ylabel="Revenue ($M, log)", title=f"Rating vs revenue (Spearman ρ = {rho.statistic:.2f}, n = {len(r):,})")
b = pd.cut(rt.runtime, [0, 90, 100, 110, 120, 140, 300]); rb = rt.groupby(b, observed=True).rating.median(); ax[1].bar([str(i) for i in rb.index], rb.values, color=R); ax[1].set(ylim=(5.5, 7.2), title=f"Median rating by runtime band, minutes (ρ = {rho2.statistic:.2f})", ylabel="Median rating")
plt.tight_layout(); fig.savefig("figures/07_ratings_runtime.png", dpi=170); plt.close()

# 7 directors
dr = mv.director_table(d, 8); dr.round(2).to_csv("results/director_table.csv"); t = dr.head(12).sort_values("median_revenue")
fig, ax = plt.subplots(figsize=(8.5, 5.2)); ax.barh(t.index, t.median_revenue / 1e6, color=B); ax.set(title="Directors with the highest median revenue (≥ 8 films, ≥ 5 with revenue)", xlabel="Median revenue ($M)")
plt.tight_layout(); fig.savefig("figures/08_directors.png", dpi=170); plt.close()

# language
lang = d.original_language.value_counts(); out["lang_top"] = lang.head(5).to_dict()
out["profitable_pct"] = float(d.profitable.mean() * 100); out["roi_median"] = float(d.roi.median())
json.dump(out, open("results/key_numbers.json", "w"), indent=1)
pd.set_option("display.width", 220); pd.set_option("display.float_format", "{:,.2f}".format)
print(json.dumps(out, indent=1)[:900]); print(g[["films", "median_revenue", "median_roi", "pct_profitable", "median_rating"]].sort_values("median_roi", ascending=False).head(6))
print(g[["films", "median_revenue", "median_roi", "pct_profitable", "median_rating"]].sort_values("median_roi").head(4))
print(c.head(5)[["films", "total_revenue", "median_roi"]]); print(dr.head(4)[["films", "median_revenue"]]); print(dec)
