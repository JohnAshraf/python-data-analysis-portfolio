"""Rebuilds the qPCR summary from raw Cq values and compares with the values stored in the original workbook."""
import sys, pathlib
import numpy as np, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import qpcr_analysis as q

D = q.delta_delta_cq(q.load_raw(ROOT / "data/bladder_genes_raw_cq.csv")); S = q.summarize(D)
WB = pd.read_csv(ROOT / "tests/expected_workbook_summary.csv")
M = S.merge(WB, on=["gene", "sample"])

def test_matches_workbook_for_23_of_24_groups():
    ok = M[~((M.gene == "CAM") & (M["sample"] == "D"))]
    assert len(ok) == 23
    assert np.allclose(ok.mean_fold, ok.mean_wb, atol=1e-6)
    assert np.allclose(ok.sd, ok.sd_wb, atol=1e-6)
    assert np.allclose(ok.se, ok.se_wb, atol=1e-6)

def test_workbook_formula_error_in_cam_group_d():
    """In the workbook the CAM / group D summary formulas point at group B's rows (N5:N7 instead of N11:N13),
    so the workbook shows group B's numbers for group D. Recomputing from raw Cq gives different values."""
    row = M[(M.gene == "CAM") & (M["sample"] == "D")].iloc[0]
    b = M[(M.gene == "CAM") & (M["sample"] == "B")].iloc[0]
    assert np.isclose(row.mean_wb, b.mean_wb) and np.isclose(row.sd_wb, b.sd_wb)      # workbook: D == B
    assert abs(row.mean_fold - row.mean_wb) > 0.05                                    # recomputed: D differs
    assert np.isclose(row.mean_fold, 0.3817, atol=1e-3) and np.isclose(row.se, 0.0792, atol=1e-3)

def test_each_group_has_three_replicates():
    assert (S.n == 3).all() and len(S) == 24
