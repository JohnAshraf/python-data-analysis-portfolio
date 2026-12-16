"""
Relative gene expression by the Livak 2^-ΔΔCq method, rebuilt from raw Cq values.

For each gene:   ΔCq   = Cq(target) - Cq(reference gene, beta-actin)
                 ΔΔCq  = ΔCq - mean ΔCq of the calibrator group (sample A)
                 fold  = 2 ** -ΔΔCq
Bars show mean fold change ± SE (SE = SD / sqrt(n), n = 3 technical/biological replicates per sample).
Statistics (ANOVA, Tukey HSD vs. calibrator) are run on ΔCq, the log-scale quantity, not on fold change.

Input  : data/bladder_genes_raw_cq.csv   (gene, sample, replicate, cq_reference, cq_target)
Usage  : python src/qpcr_analysis.py [--raw data/bladder_genes_raw_cq.csv] [--calibrator A] [--out .]
"""
import argparse, math, os
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Sample letters in the workbook correspond, in order, to the six experimental groups of the biomarker study (confirmed by the author)
SAMPLE_GROUPS = {"A": "Control", "B": "Treatment (SP 30%)", "C": "Treatment (SP 100%)", "D": "Cancer Group", "E": "Cancer + SP 30%", "F": "Cancer + SP 100%"}
COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#9f4689"]


def load_raw(path="data/bladder_genes_raw_cq.csv"):
    d = pd.read_csv(path); d["sample"] = d["sample"].astype(str).str.strip()
    return d


def delta_delta_cq(raw: pd.DataFrame, calibrator="A") -> pd.DataFrame:
    d = raw.copy()
    d["dcq"] = d["cq_target"] - d["cq_reference"]
    cal = d[d["sample"] == calibrator].groupby("gene")["dcq"].mean().rename("calibrator_dcq")
    d = d.join(cal, on="gene")
    d["ddcq"] = d["dcq"] - d["calibrator_dcq"]
    d["fold_change"] = 2.0 ** (-d["ddcq"])
    return d


def summarize(d: pd.DataFrame) -> pd.DataFrame:
    g = d.groupby(["gene", "sample"], sort=False)["fold_change"].agg(["count", "mean", "std"]).reset_index()
    g.columns = ["gene", "sample", "n", "mean_fold", "sd"]
    g["se"] = g["sd"] / np.sqrt(g["n"])
    return g


def anova_tukey(d: pd.DataFrame, calibrator="A"):
    """One-way ANOVA and Tukey HSD of every sample vs. the calibrator, on ΔCq."""
    a_rows, t_rows = [], []
    for gene, x in d.groupby("gene", sort=False):
        samples = list(dict.fromkeys(x["sample"]))
        groups = [x.loc[x["sample"] == s, "dcq"].to_numpy() for s in samples]
        F, p = stats.f_oneway(*groups); a_rows.append((gene, F, len(samples) - 1, len(x) - len(samples), p))
        res = stats.tukey_hsd(*groups); ci = res.confidence_interval(); ic = samples.index(calibrator)
        for j, s in enumerate(samples):
            if s == calibrator: continue
            t_rows.append((gene, s, calibrator, groups[j].mean() - groups[ic].mean(), res.pvalue[j, ic], ci.low[j, ic], ci.high[j, ic], res.pvalue[j, ic] < 0.05))
    return (pd.DataFrame(a_rows, columns=["gene", "F", "df_between", "df_within", "p_value"]),
            pd.DataFrame(t_rows, columns=["gene", "sample", "vs", "mean_dcq_diff", "p_adj", "ci_lower", "ci_upper", "significant"]))


def stars(p): return "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""


def plot(summary, tukey, path, labels=None, ylabel="Relative expression (2^-ΔΔCq)", calibrator="A"):
    cal_name = SAMPLE_GROUPS.get(calibrator, f"sample {calibrator}")
    genes = list(dict.fromkeys(summary["gene"])); fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle("Bladder gene expression", fontsize=16, fontweight="bold", y=0.98)
    fig.text(0.5, 0.935, f"Mean ± SE (n = 3);  * p<0.05, ** p<0.01, *** p<0.001 vs. {cal_name} (Tukey HSD on ΔCq)",
             ha="center", fontsize=11, style="italic")
    for ax, gene in zip(axes.flatten(), genes):
        s = summary[summary.gene == gene].reset_index(drop=True); x = np.arange(len(s))
        top = (s["mean_fold"] + s["se"]).max()
        ax.bar(x, s["mean_fold"], yerr=s["se"], capsize=5, color=COLORS[:len(s)], edgecolor="black", linewidth=1.2, alpha=0.85)
        ax.axhline(1, color="grey", lw=1, ls=":"); ax.set_ylim(0, top * 1.22)
        t = tukey[tukey.gene == gene].set_index("sample")
        for i, smp in enumerate(s["sample"]):
            if smp in t.index and t.loc[smp, "significant"]:
                ax.text(i, s["mean_fold"][i] + s["se"][i] + top * 0.02, stars(t.loc[smp, "p_adj"]), ha="center", va="bottom", fontsize=18)
        names = labels if labels and len(labels) == len(s) else [SAMPLE_GROUPS.get(x, x) for x in s["sample"]]
        ax.set_title(gene, fontsize=13, fontweight="bold"); ax.set_ylabel(ylabel)
        ax.set_xticks(x); ax.set_xticklabels(names, rotation=45, ha="right", fontsize=9)
        ax.grid(axis="y", alpha=0.3, linestyle="--"); ax.set_axisbelow(True)
    plt.tight_layout(rect=[0, 0, 1, 0.92]); fig.savefig(path, dpi=300, bbox_inches="tight"); plt.close(fig)


def run(raw_path="data/bladder_genes_raw_cq.csv", calibrator="A", out=".", labels=None):
    os.makedirs(f"{out}/results", exist_ok=True); os.makedirs(f"{out}/figures", exist_ok=True)
    d = delta_delta_cq(load_raw(raw_path), calibrator); s = summarize(d); a, t = anova_tukey(d, calibrator)
    for tbl in (d, s, t):
        tbl.insert(tbl.columns.get_loc("sample") + 1, "group", tbl["sample"].map(SAMPLE_GROUPS))
    d.round(5).to_csv(f"{out}/results/qpcr_per_replicate.csv", index=False)
    s.round(5).to_csv(f"{out}/results/qpcr_group_summary.csv", index=False)
    a.to_csv(f"{out}/results/qpcr_anova.csv", index=False); t.to_csv(f"{out}/results/qpcr_tukey_vs_calibrator.csv", index=False)
    plot(s, t, f"{out}/figures/bladder_genes.png", labels, calibrator=calibrator)
    return d, s, a, t


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/bladder_genes_raw_cq.csv"); ap.add_argument("--calibrator", default="A")
    ap.add_argument("--out", default="."); ap.add_argument("--labels", default=None, help="comma-separated names for samples A..F")
    a = ap.parse_args()
    d, s, an, t = run(a.raw, a.calibrator, a.out, a.labels.split(",") if a.labels else None)
    print(s.round(4).to_string(index=False)); print(); print(an.round(5).to_string(index=False)); print(); print(t.round(4).to_string(index=False))
