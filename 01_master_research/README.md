# Project 1: Biomarker and gene-expression analysis (Master's research)

Statistical analysis and figures for a master's study comparing six experimental groups
(control, two SP doses, cancer, and two cancer + SP doses; "SP" is the study's treatment, given at 30% and 100% dose levels). The results were used in a
published master's thesis; my role was **data analysis and visualization** *(edit this line to match your agreed credit)*.

| | |
|---|---|
| **Design** | 6 groups x 3 animals; 8 biomarkers (4 hematological: RBCS, WBCS, HGB, PLT; 4 biochemical: urea, creatinine, SGPT, SGOT); 4 genes (NFKAPP, COX1, TNF-α, CAM) |
| **Methods** | One-way ANOVA, Tukey HSD post-hoc (vs. control and all pairs), Welch's ANOVA, Bartlett's and Levene's tests and Kruskal–Wallis as sensitivity checks |
| **Tools** | Python, pandas, SciPy, Matplotlib, pytest, Jupyter |

![Hematological](figures/hematological.png)
![Biochemical](figures/biochemical.png)

## Key results

* **Every biomarker shows an overall group effect** (classic ANOVA p ≤ 0.014; `results/anova.csv`).
* **Cancer vs. control:** red blood cells and hemoglobin are lower, white blood cells and platelets higher (Tukey p < 0.01 for all four).
* **Adding SP to the cancer group:** hemoglobin and platelets differ from the untreated cancer group at both doses (HGB p = 0.012 / 0.003, PLT p ≤ 0.002), and RBCS at the 100% dose (p = 0.020). No significant difference between cancer and cancer + SP for WBCS, urea, creatinine, SGPT or SGOT (`results/tukey_all_pairs.csv`).
* **SGPT and SGOT** are lower than control in every other group.

## Statistical care (limitations that matter)

* **n = 3 per group**, so power is low and "not significant" does not mean "no effect".
* **Equal variances.** Bartlett's test flags RBCS, WBCS, PLT, SGPT and SGOT, but it is sensitive to non-normality; the robust **Levene test flags none** (all p > 0.15). Welch's ANOVA and Kruskal–Wallis agree with the classic ANOVA for every marker **except creatinine** (Welch p ≈ 0.12, Kruskal–Wallis p ≈ 0.063), so the creatinine finding is reported as suggestive only.
* Tukey corrects for multiple comparisons within each biomarker, not across all eight.

## What I corrected from the first version of this analysis

| Issue in the original notebook | Fix |
|---|---|
| Final figures were labeled "M ± SD", but the error bars were **5% of each mean** (not a measure of variability) | Bars are now the real sample SD from the data (SEM available via `--error sem`) |
| `bladder_genes` also had a "Mean ± 5%" panel version | Dropped; error bars are the real SE from the replicates |
| **CAM group D** in the source workbook shows group B's Mean/SD/SE (the formulas point at rows `N5:N7` instead of `N11:N13`) | Recomputed from raw Cq: **0.382 ± 0.079** instead of 0.474 ± 0.061. The other 23 groups reproduce exactly |
| Exported `Tukey_vs_Control.xlsx`: group labels were swapped but the **sign of `meandiff` and its CI was not**: 17 of the 40 rows are *group − control* and 23 are *control − group* | `mean_diff_vs_control` is always *group − control* (p-values and significance were unaffected) |
| `pairwise_tukeyhsd` used without being imported; absolute `C:\Users\...` paths | Self-contained modules, relative paths |

The re-implementation is **verified three ways**: against the original notebook's output, against the original Excel "Anova: Single Factor" results stored with the raw data (RBCS F = 8.4689, SGPT F = 51.34), and against `statsmodels` Tukey HSD on the real per-animal data for all 8 markers (see `tests/`).

## Reproduce

```bash
pip install -r requirements.txt
python -m pytest -q tests                                   # 11 tests
python src/biomarker_analysis.py                            # uses data/biomarkers_raw.csv (per-animal data) when present, else the group summaries
python src/qpcr_analysis.py                                 # qPCR: raw Cq -> fold change, stats, figure
jupyter notebook notebooks/01_biomarker_analysis.ipynb
```

## Repository map

```
data/biomarkers_raw.csv         per-animal raw data (18 animals x 8 biomarkers)
data/biomarker_summary.csv      group n / mean / variance per biomarker (identical to the raw data)
data/bladder_genes_raw_cq.csv   raw Cq values (reference + target) for 4 genes x 6 samples x 3 replicates
src/biomarker_analysis.py       ANOVA, Welch, Bartlett, Tukey (vs. control and all pairs), figures
src/qpcr_analysis.py            2^-ΔΔCq pipeline from raw Cq, ANOVA/Tukey on ΔCq, figure
notebooks/                      executed walkthrough
results/                        ANOVA, Tukey, group summary tables (CSV)
figures/                        corrected biomarker figures + bladder-gene expression figure
tests/                          verification against the original results
```

## Gene expression (qPCR) in brief

Relative expression by the Livak 2^-ΔΔCq method, **Control** as calibrator and beta-actin as reference; Tukey HSD on ΔCq.
The workbook's sample letters A to F are, in order, the six groups of the biomarker study: A = Control, B = Treatment (SP 30%), C = Treatment (SP 100%),
D = Cancer Group, E = Cancer + SP 30%, F = Cancer + SP 100%.

![Bladder genes](figures/bladder_genes.png)

Significant differences versus Control (Tukey HSD on ΔCq):

* **NFKAPP:** lower in Treatment (SP 100%), Cancer Group and Cancer + SP 100% (all p < 0.001).
* **COX1:** lower in Treatment (SP 100%) (p < 0.001) and Cancer + SP 100% (p = 0.010).
* **TNF-α:** higher in Treatment (SP 30%) (p < 0.001), Cancer + SP 100% (p = 0.007) and Cancer + SP 30% (p = 0.015); the Cancer Group itself is unchanged (0.96x).
* **CAM:** only Treatment (SP 100%) is significantly lower (p < 0.001). Cancer + SP 30% looks high (about 3x) but its replicates scatter too much to reach significance (p = 0.28).

*Data note:* the raw per-animal and raw Cq files are included so every figure can be reproduced; remove `data/biomarkers_raw.csv` and `data/bladder_genes_raw_cq.csv` before publishing if the study data should not be public.
