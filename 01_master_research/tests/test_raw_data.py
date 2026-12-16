import sys, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import biomarker_analysis as ba

RAW = ba.load_raw(ROOT / "data/biomarkers_raw.csv")

def test_raw_data_shape_and_design():
    assert RAW.shape == (18, 9) and RAW.Groups.value_counts().eq(3).all() and not RAW.isna().any().any()

def test_raw_summaries_equal_the_committed_summary_table():
    a = ba.summarize_raw(RAW); b = ba.load_summary(ROOT / "data/biomarker_summary.csv")
    m = a.merge(b, on=["marker", "group"], suffixes=("_raw", "_sum"))
    assert len(m) == 48 and np.allclose(m.mean_raw, m.mean_sum, atol=1e-9) and np.allclose(m.variance_raw, m.variance_sum, rtol=1e-9)

def test_anova_matches_the_original_excel_output():
    """The raw file also holds the original Excel 'Anova: Single Factor' results for RBCS and SGPT."""
    a = ba.anova(ba.add_spread(ba.summarize_raw(RAW))).set_index("marker")
    assert abs(a.loc["RBCS", "F"] - 8.468920954) < 1e-6 and abs(a.loc["RBCS", "p_value"] - 0.001241291) < 1e-8
    assert abs(a.loc["SGPT", "F"] - 51.3408547) < 1e-5

def test_robust_checks_creatinine_is_the_fragile_result():
    chk = ba.levene_kruskal(RAW).set_index("marker"); w = ba.welch_anova(ba.add_spread(ba.summarize_raw(RAW))).set_index("marker")
    assert (chk.levene_p > 0.15).all()                                   # no evidence of unequal variances with the robust test
    assert 0.05 < chk.loc["Creatnine", "kruskal_p"] < 0.07 and w.loc["Creatnine", "welch_p"] > 0.1
    assert (chk.drop(index="Creatnine").kruskal_p < 0.05).all()
