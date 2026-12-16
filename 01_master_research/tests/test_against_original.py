"""Cross-checks the re-implementation against the numbers printed by the original notebook
(master_graphs.ipynb) and against statsmodels on data that has identical group means/variances."""
import sys, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import biomarker_analysis as ba
from statsmodels.stats.multicomp import pairwise_tukeyhsd

S = ba.add_spread(ba.load_summary(ROOT / "data/biomarker_summary.csv"))

def test_anova_matches_original_notebook():
    exp = pd.read_csv(ROOT / "tests/expected_anova_original.csv").set_index("marker")
    got = ba.anova(S).set_index("marker")
    # The notebook printed variances to 6 decimals, so tiny variances (creatinine) carry ~1e-4 relative rounding.
    assert np.allclose(got.loc[exp.index, "F"], exp["F"], rtol=1e-3)
    assert np.allclose(got.loc[exp.index, "p_value"], exp["p_value"], rtol=1e-3, atol=1e-8)

def test_tukey_matches_original_notebook_up_to_sign():
    exp = pd.read_csv(ROOT / "tests/expected_tukey_original.csv")
    got = ba.tukey_vs_control(S)
    m = exp.merge(got, on=["marker", "group"])
    assert len(m) == len(exp) == 40
    assert np.allclose(m["p_adj_x"], m["p_adj_y"], atol=6e-5)
    assert np.allclose(m["meandiff_as_exported"].abs(), m["mean_diff_vs_control"].abs(), atol=1e-4)
    assert (m["reject"] == m["significant"]).all()

def test_original_export_had_inconsistent_sign():
    """The original export flipped group labels but not the sign of meandiff."""
    exp = pd.read_csv(ROOT / "tests/expected_tukey_original.csv")
    got = ba.tukey_vs_control(S)
    m = exp.merge(got, on=["marker", "group"])
    same = np.sign(m["meandiff_as_exported"]) == np.sign(m["mean_diff_vs_control"])
    assert same.any() and (~same).any()      # both conventions are mixed in the old table

def test_matches_statsmodels_on_the_real_raw_data():
    """All 8 markers: Tukey HSD vs control from the real per-animal data (statsmodels) equals the summary-based implementation."""
    raw = ba.load_raw(ROOT / "data/biomarkers_raw.csv"); mine = ba.tukey_vs_control(S).set_index(["marker", "group"])
    long = raw.assign(g=raw["Groups"].map(ba.GROUP_MAP))
    for marker in ba.BIOMARKERS:
        res = pairwise_tukeyhsd(long[marker], long["g"], alpha=0.05)
        sm = pd.DataFrame(res._results_table.data[1:], columns=res._results_table.data[0])
        sm = sm[(sm.group1 == "Control") | (sm.group2 == "Control")]
        for _, r in sm.iterrows():
            other = r.group2 if r.group1 == "Control" else r.group1
            assert abs(float(r["p-adj"]) - mine.loc[(marker, other), "p_adj"]) < 5e-4
            assert bool(r["reject"]) == bool(mine.loc[(marker, other), "significant"])
