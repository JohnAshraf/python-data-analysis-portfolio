import sys, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import titanic as t

D = t.load(ROOT / "data/titanic_data.csv")

def test_rules_reproduce_the_exam_accuracies():
    y = D.Survived
    assert round((t.rule_all_die(D) == y).mean() * 100, 2) == 61.62
    assert round((t.rule_sex(D) == y).mean() * 100, 2) == 78.68
    assert round((t.rule_hand_tuned(D) == y).mean() * 100, 2) == 83.50

def test_title_extraction_and_grouping():
    assert t.title_of("Braund, Mr. Owen Harris") == "Mr"
    assert t.title_of("Heikkinen, Miss. Laina") == "Miss"
    assert t.title_of("Rothes, the Countess. of (Lucy Noel Martha Dyer-Edwards)") == "Rare"
    assert t.title_of("Leonard, Mlle. Anna") == "Miss"
    assert t.title_of("no comma here") == "Unknown"

def test_feature_builder_keeps_rows_and_flags_missing_age():
    f = t.Features().transform(D)
    assert len(f) == len(D) and f["AgeMissing"].sum() == D.Age.isna().sum() == 177
    assert set(f.Embarked.unique()) <= {"S", "C", "Q"}                # the 2 missing ports are filled

def test_pipeline_fits_on_train_and_scores_unseen_rows():
    from sklearn.model_selection import train_test_split
    X, y = D.drop(columns="Survived"), D.Survived
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.25, stratify=y, random_state=1)
    m = t.make_model("logreg").fit(Xtr, ytr)
    assert (m.predict(Xte) == yte).mean() > 0.75

def test_tuned_rule_family_evaluates_on_new_rows():
    params, acc = t.tune_rule_random_search(D.iloc[:400], n_candidates=200, seed=0)
    assert 0.6 < acc < 1 and set(t.apply_rule(D.iloc[400:], params).unique()) <= {0, 1}
