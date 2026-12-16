"""
Biomarker analysis: one-way ANOVA + Tukey HSD vs. control, with publication-style figures.

Works in two modes that share the same statistics code:
  * raw mode      : python src/biomarker_analysis.py --raw data/biomarkers_raw.csv
  * summary mode  : python src/biomarker_analysis.py            (uses data/biomarker_summary.csv)

Raw CSV format: one row per animal, a numeric `Groups` column (1-6) and one column per biomarker.
Everything is computed from per-group n, mean and variance, so a published summary table is enough
to reproduce the ANOVA and Tukey results.
"""
import argparse, itertools, os
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

GROUP_MAP = {1: "Control", 2: "Treatment (SP 30%)", 3: "Treatment (SP 100%)",
             4: "Cancer Group", 5: "Cancer + SP 30%", 6: "Cancer + SP 100%"}
GROUP_ORDER = list(GROUP_MAP.values())
HEMATOLOGICAL = ["RBCS", "WBCS", "HGB", "PLT"]
BIOCHEMICAL = ["Urea", "Creatnine", "SGPT", "SGOT"]
BIOMARKERS = HEMATOLOGICAL + BIOCHEMICAL
DISPLAY = {"Creatnine": "Creatinine"}      # fixes the spelling used in the source column name
COLORS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#9f4689"]


# ----------------------------------------------------------------------------- loading
def summarize_raw(raw: pd.DataFrame) -> pd.DataFrame:
    """Per-group n / mean / variance for every biomarker (long format)."""
    raw = raw.copy()
    raw["Groups"] = raw["Groups"].replace(GROUP_MAP)
    raw["Groups"] = pd.Categorical(raw["Groups"], categories=GROUP_ORDER, ordered=True)
    out = []
    for m in BIOMARKERS:
        g = raw.groupby("Groups", observed=False)[m].agg(["count", "mean", "var"]).reset_index()
        g.columns = ["group", "n", "mean", "variance"]
        g.insert(0, "marker", m)
        out.append(g)
    return pd.concat(out, ignore_index=True)


def load_raw(path="data/biomarkers_raw.csv") -> pd.DataFrame:
    """Per-animal data: one row per animal, numeric Groups (1-6) and one column per biomarker."""
    d = pd.read_csv(path)
    d["Groups"] = d["Groups"].astype(int)
    return d


def _groups(raw, marker):
    g = raw.assign(group=raw["Groups"].map(GROUP_MAP))
    return [g.loc[g.group == k, marker].to_numpy(float) for k in GROUP_ORDER]


def levene_kruskal(raw: pd.DataFrame) -> pd.DataFrame:
    """Raw-data checks: Levene (Brown-Forsythe, median-centred) for equal variances and Kruskal-Wallis (rank-based ANOVA)."""
    rows = []
    for m in BIOMARKERS:
        g = _groups(raw, m)
        lv = stats.levene(*g, center="median"); kw = stats.kruskal(*g)
        rows.append((m, lv.statistic, lv.pvalue, kw.statistic, kw.pvalue))
    return pd.DataFrame(rows, columns=["marker", "levene_W", "levene_p", "kruskal_H", "kruskal_p"])


def load_summary(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    df["group"] = df["group"].str.replace(r"Cancer \+SP 30%", "Cancer + SP 30%", regex=True)
    return df


def add_spread(s: pd.DataFrame) -> pd.DataFrame:
    s = s.copy()
    s["sd"] = np.sqrt(s["variance"])
    s["sem"] = s["sd"] / np.sqrt(s["n"])
    return s


# ----------------------------------------------------------------------------- statistics
def _marker(s, marker):
    d = s[s.marker == marker].set_index("group").loc[GROUP_ORDER]
    return d["n"].to_numpy(float), d["mean"].to_numpy(float), d["variance"].to_numpy(float), d


def anova(s: pd.DataFrame) -> pd.DataFrame:
    """Classic one-way ANOVA (equal-variance) from group summaries."""
    rows = []
    for m in BIOMARKERS:
        n, mu, v, _ = _marker(s, m)
        k, N = len(n), n.sum()
        grand = (n * mu).sum() / N
        ssb = (n * (mu - grand) ** 2).sum(); ssw = ((n - 1) * v).sum()
        dfb, dfw = k - 1, N - k
        F = (ssb / dfb) / (ssw / dfw)
        rows.append((m, F, dfb, dfw, stats.f.sf(F, dfb, dfw)))
    return pd.DataFrame(rows, columns=["marker", "F", "df_between", "df_within", "p_value"])


def welch_anova(s: pd.DataFrame) -> pd.DataFrame:
    """Welch's ANOVA: sensitivity check that does NOT assume equal variances."""
    rows = []
    for m in BIOMARKERS:
        n, mu, v, _ = _marker(s, m)
        k = len(n); w = n / v; W = w.sum(); mw = (w * mu).sum() / W
        a = (w * (mu - mw) ** 2).sum() / (k - 1)
        lam = ((1 - w / W) ** 2 / (n - 1)).sum()
        b = 1 + 2 * (k - 2) / (k ** 2 - 1) * lam
        F = a / b; df2 = (k ** 2 - 1) / (3 * lam)
        rows.append((m, F, k - 1, df2, stats.f.sf(F, k - 1, df2)))
    return pd.DataFrame(rows, columns=["marker", "welch_F", "df1", "df2", "welch_p"])


def bartlett(s: pd.DataFrame) -> pd.DataFrame:
    """Bartlett's test for equal variances, computed from group summaries."""
    rows = []
    for m in BIOMARKERS:
        n, _, v, _ = _marker(s, m)
        k, N = len(n), n.sum(); sp2 = ((n - 1) * v).sum() / (N - k)
        T = ((N - k) * np.log(sp2) - ((n - 1) * np.log(v)).sum()) / \
            (1 + (1 / (3 * (k - 1))) * ((1 / (n - 1)).sum() - 1 / (N - k)))
        rows.append((m, T, stats.chi2.sf(T, k - 1)))
    return pd.DataFrame(rows, columns=["marker", "bartlett_T", "bartlett_p"])


def tukey_vs_control(s: pd.DataFrame, alpha=0.05) -> pd.DataFrame:
    """Tukey(-Kramer) HSD of every group against Control.
    mean_diff is ALWAYS (group - Control), so the sign has one consistent meaning."""
    rows = []
    for m in BIOMARKERS:
        n, mu, v, d = _marker(s, m)
        k, N = len(n), n.sum(); mse = ((n - 1) * v).sum() / (N - k); dfw = N - k
        qcrit = stats.studentized_range.ppf(1 - alpha, k, dfw)
        for j in range(1, k):                                   # index 0 is Control
            diff = mu[j] - mu[0]
            se = np.sqrt(mse / 2 * (1 / n[j] + 1 / n[0]))
            q = abs(diff) / se
            p = stats.studentized_range.sf(q, k, dfw)
            rows.append((m, GROUP_ORDER[j], diff, p, diff - qcrit * se, diff + qcrit * se, p < alpha))
    return pd.DataFrame(rows, columns=["marker", "group", "mean_diff_vs_control", "p_adj", "ci_lower", "ci_upper", "significant"])


def tukey_all_pairs(s: pd.DataFrame, alpha=0.05) -> pd.DataFrame:
    """Tukey(-Kramer) HSD for all 15 pairwise comparisons. mean_diff = group2 - group1."""
    rows = []
    for m in BIOMARKERS:
        n, mu, v, _ = _marker(s, m)
        k, N = len(n), n.sum(); mse = ((n - 1) * v).sum() / (N - k); dfw = N - k
        qcrit = stats.studentized_range.ppf(1 - alpha, k, dfw)
        for i, j in itertools.combinations(range(k), 2):
            diff = mu[j] - mu[i]; se = np.sqrt(mse / 2 * (1 / n[i] + 1 / n[j]))
            p = stats.studentized_range.sf(abs(diff) / se, k, dfw)
            rows.append((m, GROUP_ORDER[i], GROUP_ORDER[j], diff, p, diff - qcrit * se, diff + qcrit * se, p < alpha))
    return pd.DataFrame(rows, columns=["marker", "group1", "group2", "mean_diff", "p_adj", "ci_lower", "ci_upper", "significant"])


def stars(p):
    return "***" if p < 0.001 else "**" if p < 0.01 else "*" if p < 0.05 else ""


# ----------------------------------------------------------------------------- figures
def plot_panel(s, tukey, markers, title, path, error="sd", raw=None):
    """2x2 bar panel, mean +/- SD (or SEM) computed from the data, * = Tukey p<0.05 vs control."""
    err_label = {"sd": "SD", "sem": "SEM"}[error]
    fig, axes = plt.subplots(2, 2, figsize=(14, 10))
    fig.suptitle(title, fontsize=16, fontweight="bold", y=0.98)
    fig.text(0.5, 0.935, f"Mean ± {err_label}, dots = individual animals (n = 3 per group);  * p<0.05, ** p<0.01, *** p<0.001 vs. Control (Tukey HSD)",
             ha="center", fontsize=11, style="italic")
    for ax, m in zip(axes.flatten(), markers):
        d = s[s.marker == m].set_index("group").loc[GROUP_ORDER]
        x = np.arange(len(d)); top = (d["mean"] + d[error]).max()
        ax.bar(x, d["mean"], yerr=d[error], capsize=5, color=COLORS, edgecolor="black", linewidth=1.2, alpha=0.85)
        if raw is not None:                                    # show every animal
            for i, vals in enumerate(_groups(raw, m)):
                ax.scatter(np.full(len(vals), i) + np.linspace(-0.14, 0.14, len(vals)), vals, s=22, color="white", edgecolor="black", linewidth=0.9, zorder=3)
            top = max(top, max(v.max() for v in _groups(raw, m)))
        ax.set_ylim(0, top * 1.22)
        t = tukey[tukey.marker == m].set_index("group")
        for i, g in enumerate(GROUP_ORDER[1:], start=1):
            st = stars(t.loc[g, "p_adj"])
            if st:
                ax.text(i, d["mean"].iloc[i] + d[error].iloc[i] + top * 0.02, st, ha="center", va="bottom", fontsize=18)
        ax.set_title(DISPLAY.get(m, m), fontsize=13, fontweight="bold")
        ax.set_xticks(x); ax.set_xticklabels(GROUP_ORDER, rotation=45, ha="right", fontsize=9)
        ax.grid(axis="y", alpha=0.3, linestyle="--"); ax.set_axisbelow(True)
    plt.tight_layout(rect=[0, 0, 1, 0.92])
    fig.savefig(path, dpi=300, bbox_inches="tight"); plt.close(fig)


# ----------------------------------------------------------------------------- main
def run(summary: pd.DataFrame, outdir=".", error="sd", raw=None):
    os.makedirs(f"{outdir}/results", exist_ok=True); os.makedirs(f"{outdir}/figures", exist_ok=True)
    s = add_spread(summary)
    a = anova(s).merge(welch_anova(s), on="marker").merge(bartlett(s), on="marker")
    if raw is not None:
        a = a.merge(levene_kruskal(raw), on="marker")
    t = tukey_vs_control(s)
    s.round(4).to_csv(f"{outdir}/results/group_summary.csv", index=False)
    a.to_csv(f"{outdir}/results/anova.csv", index=False)
    t.to_csv(f"{outdir}/results/tukey_vs_control.csv", index=False)
    tukey_all_pairs(s).to_csv(f"{outdir}/results/tukey_all_pairs.csv", index=False)
    plot_panel(s, t, HEMATOLOGICAL, "Hematological parameters", f"{outdir}/figures/hematological.png", error, raw)
    plot_panel(s, t, BIOCHEMICAL, "Biochemical parameters", f"{outdir}/figures/biochemical.png", error, raw)
    return s, a, t


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", default="data/biomarkers_raw.csv", help="raw per-animal CSV (columns: Groups + biomarkers); used when it exists")
    ap.add_argument("--summary", default="data/biomarker_summary.csv")
    ap.add_argument("--out", default=".")
    ap.add_argument("--error", choices=["sd", "sem"], default="sd")
    args = ap.parse_args()
    raw = load_raw(args.raw) if os.path.exists(args.raw) else None
    summ = summarize_raw(raw) if raw is not None else load_summary(args.summary)
    s, a, t = run(summ, args.out, args.error, raw)
    print(a.round(6).to_string(index=False)); print(); print(t.round(4).to_string(index=False))
