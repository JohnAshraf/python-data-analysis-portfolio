"""Runs every experiment and writes results/ (run from the project root)."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "src"); import titanic as t
from sklearn.model_selection import RepeatedStratifiedKFold, cross_validate, train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score, confusion_matrix, roc_curve, f1_score, precision_score, recall_score

d = t.load(); y = d["Survived"]; X = d.drop(columns="Survived"); out = {}
out["in_sample"] = {n: float((f(d) == y).mean()) for n, f in [("all_die", t.rule_all_die), ("sex_only", t.rule_sex), ("hand_tuned", t.rule_hand_tuned)]}

sim = t.overfit_simulation(d); sim.to_csv("results/rule_tuning_simulation.csv", index=False)
out["rule_tuning_simulation"] = {"n_splits": len(sim), "train_acc_mean": float(sim.train_acc.mean()), "test_acc_mean": float(sim.test_acc.mean()),
                                 "test_acc_sd": float(sim.test_acc.std()), "sex_only_test_mean": float(sim.sex_only_test_acc.mean()), "optimism_pts": float((sim.train_acc - sim.test_acc).mean() * 100)}

cv = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=t.SEED); rows = []
for n in ["logreg", "tree", "forest", "hgb"]:
    r = cross_validate(t.make_model(n), X, y, cv=cv, scoring=["accuracy", "roc_auc", "f1"], n_jobs=1)
    rows.append({"model": n, "cv_accuracy": r["test_accuracy"].mean(), "cv_accuracy_sd": r["test_accuracy"].std(), "cv_auc": r["test_roc_auc"].mean(), "cv_f1": r["test_f1"].mean()})
cvt = pd.DataFrame(rows).set_index("model"); cvt.round(4).to_csv("results/cv_results.csv")

# final: untouched stratified hold-out (20%) for the two leading models
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=t.SEED); hold = {}
for n in ["logreg", "hgb"]:
    m = t.make_model(n).fit(Xtr, ytr); p = m.predict_proba(Xte)[:, 1]; pr = (p >= .5).astype(int)
    hold[n] = {"accuracy": accuracy_score(yte, pr), "auc": roc_auc_score(yte, p), "precision": precision_score(yte, pr), "recall": recall_score(yte, pr), "f1": f1_score(yte, pr),
               "confusion": confusion_matrix(yte, pr).tolist(), "fpr_tpr": [x.tolist() for x in roc_curve(yte, p)[:2]]}
    out_rule = float((t.rule_hand_tuned(Xte.assign(Survived=yte)) == yte).mean())
out["holdout"] = {k: {kk: vv for kk, vv in v.items() if kk != "fpr_tpr"} for k, v in hold.items()}; out["holdout_n"] = len(yte); out["holdout_hand_tuned_rule_acc"] = out_rule
json.dump(hold, open("results/holdout_roc.json", "w"))

# logistic-regression coefficients on the full data (odds ratios)
m = t.make_model("logreg").fit(X, y); names = m.named_steps["pre"].get_feature_names_out(); coef = m.named_steps["clf"].coef_[0]
co = pd.DataFrame({"feature": [n.split("__")[1] for n in names], "coef": coef, "odds_ratio": np.exp(coef)}).sort_values("coef"); co.round(3).to_csv("results/logreg_coefficients.csv", index=False)
json.dump(out, open("results/key_numbers.json", "w"), indent=1, default=float)
print(json.dumps(out, indent=1, default=float)); print(cvt.round(4)); print(co.round(2).to_string(index=False))
