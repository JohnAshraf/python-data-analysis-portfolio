"""
Titanic survival: hand-written rules (reproduced from the exam) vs. cross-validated machine-learning models.

Honest comparison: the rules were tuned by eye on all 891 passengers, so their accuracy is IN-SAMPLE.
The models are evaluated with repeated stratified cross-validation and a final untouched hold-out set.
"""
import re
import numpy as np, pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier

SEED = 42
RARE = {"Mlle": "Miss", "Ms": "Miss", "Mme": "Mrs", "Lady": "Rare", "Countess": "Rare", "the Countess": "Rare", "Capt": "Rare", "Col": "Rare", "Don": "Rare", "Dona": "Rare",
        "Dr": "Rare", "Major": "Rare", "Rev": "Rare", "Sir": "Rare", "Jonkheer": "Rare"}


def load(path="data/titanic_data.csv"):
    return pd.read_csv(path)


# ------------------------------------------------------------------ rule-based models (vectorised versions of the exam's functions)
def rule_all_die(d):   return pd.Series(0, index=d.index)
def rule_sex(d):       return (d["Sex"] == "female").astype(int)
def rule_hand_tuned(d):
    """predictions_6 from the exam notebook: reproduces its 83.5% accuracy on the full data (in-sample)."""
    f, m = d["Sex"] == "female", d["Sex"] == "male"; fam = (d["SibSp"] < 3) & (d["Parch"] < 3)
    r = (f & (d["SibSp"] < 3) & (d["Parch"] <= 3)) | (m & (d["Age"] < 15) & fam) \
        | (m & (d["Age"] > 22) & (d["Age"] < 28) & (d["Pclass"] == 1) & fam) | (m & (d["Age"] > 31) & (d["Age"] < 37) & (d["Pclass"] == 1) & fam)
    return r.astype(int)                    # NaN ages compare False, exactly like the original loop


# ------------------------------------------------------------------ feature engineering
def title_of(name: str) -> str:
    m = re.search(r",\s*([^.]+)\.", name); t = m.group(1).strip() if m else "Unknown"
    return RARE.get(t, t)


class Features(BaseEstimator, TransformerMixin):
    """Row-wise feature creation (no statistics are learned here, so no leakage)."""
    def fit(self, X, y=None): return self
    def transform(self, X):
        d = pd.DataFrame(index=X.index)
        d["Pclass"] = X["Pclass"].astype(int); d["Sex"] = (X["Sex"] == "female").astype(int)
        d["Age"] = X["Age"]; d["SibSp"] = X["SibSp"]; d["Parch"] = X["Parch"]; d["LogFare"] = np.log1p(X["Fare"])
        d["FamilySize"] = X["SibSp"] + X["Parch"] + 1; d["IsAlone"] = (d["FamilySize"] == 1).astype(int)
        d["HasCabin"] = X["Cabin"].notna().astype(int)
        d["Title"] = X["Name"].map(title_of); d["Embarked"] = X["Embarked"].fillna("S")
        d["AgeMissing"] = X["Age"].isna().astype(int)
        return d


NUM = ["Pclass", "Sex", "Age", "SibSp", "Parch", "LogFare", "FamilySize", "IsAlone", "HasCabin", "AgeMissing"]
CAT = ["Title", "Embarked"]


def make_model(name):
    pre = ColumnTransformer([("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUM),
                             ("cat", OneHotEncoder(handle_unknown="ignore"), CAT)])
    clf = {"logreg": LogisticRegression(C=1.0, max_iter=2000),
           "tree": DecisionTreeClassifier(max_depth=4, min_samples_leaf=10, random_state=SEED),
           "forest": RandomForestClassifier(n_estimators=400, max_depth=6, min_samples_leaf=3, random_state=SEED, n_jobs=1),
           "hgb": HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=200, l2_regularization=1.0, random_state=SEED)}[name]
    return Pipeline([("feat", Features()), ("pre", pre), ("clf", clf)])


# ------------------------------------------------------------------ how optimistic is hand-tuning? (simulation)
def tune_rule_random_search(train: pd.DataFrame, n_candidates=3000, seed=0):
    """Mimic what was done by hand in the exam: search thresholds of the SAME rule family on the training rows and keep the best.
    Rule = female(small family) | boy under `a` | 1st-class man aged in (l1,u1) | 1st-class man aged in (l2,u2)."""
    rng = np.random.default_rng(seed)
    f = (train["Sex"] == "female").to_numpy(); m = ~f; age = train["Age"].to_numpy(); p1 = (train["Pclass"] == 1).to_numpy()
    famf = ((train["SibSp"] < 3) & (train["Parch"] <= 3)).to_numpy(); fam = ((train["SibSp"] < 3) & (train["Parch"] < 3)).to_numpy(); y = train["Survived"].to_numpy()
    best, best_acc = None, -1
    for _ in range(n_candidates):
        a = rng.uniform(5, 20); l1, u1 = np.sort(rng.uniform(15, 55, 2)); l2, u2 = np.sort(rng.uniform(15, 60, 2))
        pred = (f & famf) | (m & (age < a) & fam) | (m & p1 & (age > l1) & (age < u1) & fam) | (m & p1 & (age > l2) & (age < u2) & fam)
        acc = (pred == y).mean()
        if acc > best_acc: best_acc, best = acc, (a, l1, u1, l2, u2)
    return best, best_acc


def apply_rule(d: pd.DataFrame, params):
    a, l1, u1, l2, u2 = params
    f = d["Sex"] == "female"; m = ~f; p1 = d["Pclass"] == 1; fam = (d["SibSp"] < 3) & (d["Parch"] < 3)
    return (((f & (d["SibSp"] < 3) & (d["Parch"] <= 3)) | (m & (d["Age"] < a) & fam) | (m & p1 & (d["Age"] > l1) & (d["Age"] < u1) & fam)
             | (m & p1 & (d["Age"] > l2) & (d["Age"] < u2) & fam))).astype(int)


def overfit_simulation(d: pd.DataFrame, n_splits=40, test_size=0.3, n_candidates=3000):
    from sklearn.model_selection import StratifiedShuffleSplit
    rows = []
    for k, (tr, te) in enumerate(StratifiedShuffleSplit(n_splits=n_splits, test_size=test_size, random_state=SEED).split(d, d["Survived"])):
        params, tr_acc = tune_rule_random_search(d.iloc[tr], n_candidates, seed=k)
        rows.append((tr_acc, (apply_rule(d.iloc[te], params) == d.iloc[te]["Survived"]).mean(), (rule_sex(d.iloc[te]) == d.iloc[te]["Survived"]).mean()))
    return pd.DataFrame(rows, columns=["train_acc", "test_acc", "sex_only_test_acc"])
