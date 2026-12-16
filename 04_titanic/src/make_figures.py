"""Figures for the Titanic project (run from project root after run_experiments.py)."""
import sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, "src"); import titanic as t
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 11})
B, R, G, GR = "#1f77b4", "#d62728", "#2ca02c", "#9aa5b1"
d = t.load(); d["Title"] = d.Name.map(t.title_of); d["FamilySize"] = d.SibSp + d.Parch + 1
rate = lambda s: s.mean() * 100

fig, ax = plt.subplots(2, 3, figsize=(15, 8.5))
s = d.groupby("Sex").Survived.agg(rate); ax[0, 0].bar(s.index, s.values, color=[R, B]); ax[0, 0].set(title="Survival rate by sex (%)", ylim=(0, 100))
c = d.pivot_table(index="Pclass", columns="Sex", values="Survived", aggfunc=rate); c.plot.bar(ax=ax[0, 1], color=[R, B], rot=0); ax[0, 1].set(title="Survival rate by class and sex (%)", ylim=(0, 105), xlabel="Passenger class")
a = d.groupby(pd.cut(d.Age, [0, 5, 12, 18, 30, 45, 60, 90]), observed=True).Survived.agg(rate); ax[0, 2].bar([str(i) for i in a.index], a.values, color=B); ax[0, 2].set(title="Survival rate by age (%, known ages)", ylim=(0, 80)); ax[0, 2].tick_params(axis="x", rotation=40)
f = d.groupby("FamilySize").Survived.agg(["mean", "size"]); f = f[f["size"] >= 10]; ax[1, 0].bar(f.index.astype(str), f["mean"] * 100, color=G); ax[1, 0].set(title="Survival rate by family size (%, groups ≥ 10)", xlabel="Family size (incl. self)", ylim=(0, 100))
ti = d.groupby("Title").Survived.agg(["mean", "size"]); ti = ti[ti["size"] >= 10].sort_values("mean"); ax[1, 1].barh(ti.index, ti["mean"] * 100, color=B); ax[1, 1].set(title="Survival rate by title (%, groups ≥ 10)", xlim=(0, 100))
fq = d.groupby(pd.qcut(d.Fare, 4)).Survived.agg(rate); ax[1, 2].bar(["Q1\n(cheapest)", "Q2", "Q3", "Q4\n(dearest)"], fq.values, color=R); ax[1, 2].set(title="Survival rate by fare quartile (%)", ylim=(0, 80))
fig.suptitle(f"Titanic: who survived? (n = {len(d)}, overall {d.Survived.mean()*100:.1f}%)", fontsize=15, fontweight="bold"); plt.tight_layout(rect=[0, 0, 1, .96]); fig.savefig("figures/01_eda.png", dpi=170); plt.close()

k = json.load(open("results/key_numbers.json")); cv = pd.read_csv("results/cv_results.csv", index_col=0); sim = k["rule_tuning_simulation"]
labels = ["Everyone dies", "Sex only", "Hand-tuned rules\n(in-sample)", "Same rules re-tuned,\nheld-out (40 splits)", "Logistic regression", "Decision tree", "Random forest", "Gradient boosting"]
vals = [k["in_sample"]["all_die"] * 100, k["in_sample"]["sex_only"] * 100, k["in_sample"]["hand_tuned"] * 100, sim["test_acc_mean"] * 100] + list(cv.cv_accuracy * 100)
errs = [0, 0, 0, sim["test_acc_sd"] * 100] + list(cv.cv_accuracy_sd * 100); cols = [GR, GR, "#f4a582", R, B, B, B, B]
fig, ax = plt.subplots(figsize=(11, 5.2)); y = np.arange(len(vals))[::-1]
ax.barh(y, vals, xerr=errs, color=cols, capsize=4, hatch=None)
ax.patches[2].set_hatch("//")
for yy, v, e in zip(y, vals, errs): ax.text(v + e + .4, yy, f"{v:.1f}%", va="center", fontsize=10)
ax.set_yticks(y); ax.set_yticklabels(labels); ax.set(xlim=(55, 92), xlabel="Accuracy (%)", title="Honest comparison: the hand-tuned 83.5% is measured on the data it was tuned on")
fig.text(.01, .01, "Bars with error = mean ± 1 SD over repeated cross-validation (models) or 40 random 70/30 splits (re-tuned rules).", fontsize=8.5, style="italic")
plt.tight_layout(rect=[0, .03, 1, 1]); fig.savefig("figures/02_accuracy_comparison.png", dpi=170); plt.close()

h = json.load(open("results/holdout_roc.json")); co = pd.read_csv("results/logreg_coefficients.csv")
fig, ax = plt.subplots(1, 3, figsize=(16, 4.8))
cm = np.array(h["logreg"]["confusion"]); ax[0].imshow(cm, cmap="Blues")
for i in range(2):
    for j in range(2): ax[0].text(j, i, cm[i, j], ha="center", va="center", fontsize=18, color="white" if cm[i, j] > cm.max() / 2 else "black")
ax[0].set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Died", "Survived"], yticklabels=["Died", "Survived"], xlabel="Predicted", ylabel="Actual", title=f"Logistic regression, hold-out (n = {k['holdout_n']})")
for n, c_, lab in [("logreg", B, "Logistic regression"), ("hgb", R, "Gradient boosting")]:
    fpr, tpr = h[n]["fpr_tpr"]; ax[1].plot(fpr, tpr, color=c_, lw=2, label=f"{lab} (AUC {k['holdout'][n]['auc']:.2f})")
ax[1].plot([0, 1], [0, 1], "k--", lw=1); ax[1].set(xlabel="False-positive rate", ylabel="True-positive rate", title="ROC curves, hold-out"); ax[1].legend(loc="lower right")
sel = co[~co.feature.isin(["Title_the Countess", "Embarked_C", "Embarked_Q", "AgeMissing", "IsAlone", "Parch"])].sort_values("odds_ratio"); ax[2].barh(sel.feature, sel.odds_ratio, color=[R if v < 1 else G for v in sel.odds_ratio])
ax[2].axvline(1, color="k", lw=1); ax[2].set(xscale="log", title="Odds ratios (per +1 SD for numeric features)", xlabel="Odds ratio of survival (log scale)")
plt.tight_layout(); fig.savefig("figures/03_final_model.png", dpi=170); plt.close(); print("figures ok")
