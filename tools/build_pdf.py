#!/usr/bin/env python3
"""Build the single-file portfolio PDF (run from repo root): python3 tools/build_pdf.py Python_Portfolio.pdf"""
import sys, textwrap
from datetime import date
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, PageBreak, Image, Table, TableStyle, KeepTogether, Preformatted, NextPageTemplate)
from reportlab.platypus.tableofcontents import TableOfContents
from PIL import Image as PILImage

OUT = sys.argv[1] if len(sys.argv) > 1 else "docs/Python_Portfolio.pdf"; AUTHOR = "John Ashraf"; D = "/usr/share/fonts/truetype/dejavu/"
for n, f in [("Sans", "DejaVuSans.ttf"), ("Sans-B", "DejaVuSans-Bold.ttf"), ("Sans-I", "DejaVuSans-Oblique.ttf"), ("Sans-BI", "DejaVuSans-BoldOblique.ttf"), ("Mono", "DejaVuSansMono.ttf")]:
    pdfmetrics.registerFont(TTFont(n, D + f))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-B", italic="Sans-I", boldItalic="Sans-BI")
NAVY, BLUE, GREY, LIGHT = colors.HexColor("#14284B"), colors.HexColor("#1F6FB2"), colors.HexColor("#5B6475"), colors.HexColor("#F3F6FA")
W, H = A4; M = 2 * cm; AVAIL = W - 2 * M
st = {
 "body": ParagraphStyle("body", fontName="Sans", fontSize=9.5, leading=14, textColor=colors.HexColor("#222222"), spaceAfter=6),
 "small": ParagraphStyle("small", fontName="Sans", fontSize=8, leading=11, textColor=GREY),
 "bullet": ParagraphStyle("bullet", fontName="Sans", fontSize=9.5, leading=13.5, leftIndent=14, bulletIndent=2, spaceAfter=3),
 "h1": ParagraphStyle("h1", fontName="Sans-B", fontSize=20, leading=24, textColor=NAVY, spaceAfter=4),
 "h1n": ParagraphStyle("h1n", fontName="Sans-B", fontSize=20, leading=24, textColor=NAVY, spaceAfter=4),
 "h2": ParagraphStyle("h2", fontName="Sans-B", fontSize=12.5, leading=16, textColor=BLUE, spaceBefore=11, spaceAfter=5, keepWithNext=1),
 "tag": ParagraphStyle("tag", fontName="Sans", fontSize=10.5, leading=15, textColor=GREY, spaceAfter=10),
 "cap": ParagraphStyle("cap", fontName="Sans-I", fontSize=8, leading=10, textColor=GREY, alignment=TA_CENTER, spaceAfter=8),
 "code": ParagraphStyle("code", fontName="Mono", fontSize=6.8, leading=9, backColor=LIGHT, borderPadding=(5, 6, 5, 6), borderColor=colors.HexColor("#D5DCE8"), borderWidth=0.5, spaceBefore=4, spaceAfter=10, textColor=colors.HexColor("#1B2A41")),
 "cell": ParagraphStyle("cell", fontName="Sans", fontSize=8.4, leading=11.2), "cellb": ParagraphStyle("cellb", fontName="Sans-B", fontSize=8.4, leading=11.2, textColor=colors.white),
 "toc1": ParagraphStyle("toc1", fontName="Sans-B", fontSize=10.5, leading=20, textColor=NAVY), "toc2": ParagraphStyle("toc2", fontName="Sans", fontSize=9, leading=15, leftIndent=16, textColor=GREY)}
P = lambda t, s="body": Paragraph(t, st[s])
bullets = lambda items: [Paragraph(i, st["bullet"], bulletText="•") for i in items]

def code(path, start, end, maxlines=44):
    s = open(path).read(); i = s.index(start); j = s.index(end, i) + len(end)
    out = []
    for l in s[i:j].split("\n"):
        out += textwrap.wrap(l.rstrip(), 118, subsequent_indent="      ", drop_whitespace=False) if len(l) > 118 else [l.rstrip()]
    return KeepTogether([Preformatted("\n".join(out[:maxlines]), st["code"])])

def img(path, maxh=None, caption=None, width=None):
    w, h = PILImage.open(path).size; tw = min(AVAIL, width or AVAIL); th = tw * h / w
    if maxh and th > maxh: tw, th = tw * maxh / th, maxh
    t = Table([[Image(path, width=tw, height=th)]], colWidths=[AVAIL]); t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER")]))
    return KeepTogether([t] + ([Paragraph(caption, st["cap"])] if caption else []))

def table(rows, widths):
    data = [[Paragraph(str(c), st["cellb" if r == 0 else "cell"]) for c in row] for r, row in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("GRID", (0, 0), (-1, -1), .4, colors.HexColor("#CBD3E1")), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                           ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]), ("BACKGROUND", (0, 0), (-1, 0), NAVY)])); return t

class Doc(BaseDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("h1", "h2t"):
            lvl = 0 if f.style.name == "h1" else 1; key = "h" + self.seq.nextf("toc")
            self.canv.bookmarkPage(key); self.canv.addOutlineEntry(f.getPlainText(), key, lvl, 0); self.notify("TOCEntry", (lvl, f.getPlainText(), self.page, key))

def cover(c, doc):
    c.saveState(); c.setFillColor(NAVY); c.rect(0, H * 0.42, W, H * 0.58, fill=1, stroke=0); c.setFillColor(BLUE); c.rect(0, H * 0.42 - 6, W, 6, fill=1, stroke=0)
    c.setFillColor(colors.white); c.setFont("Sans-B", 33); c.drawString(M, H - 7.2 * cm, "Python & Data Analysis"); c.drawString(M, H - 8.9 * cm, "Portfolio")
    c.setFont("Sans", 13); c.setFillColor(colors.HexColor("#BFD3EE")); c.drawString(M, H - 10.4 * cm, "Research statistics, machine learning, data cleaning and web scraping")
    c.setFont("Sans-B", 14); c.setFillColor(colors.white); c.drawString(M, H - 13.2 * cm, AUTHOR)
    c.setFont("Sans", 10); c.setFillColor(colors.HexColor("#BFD3EE")); c.drawString(M, H - 14.0 * cm, "pandas  ·  scikit-learn  ·  SciPy  ·  LightGBM  ·  SQL  ·  39 unit tests")
    c.setFillColor(NAVY); c.setFont("Sans-B", 11); c.drawString(M, H * 0.42 - 1.6 * cm, "Projects")
    c.setFont("Sans", 10); c.setFillColor(colors.HexColor("#333333"))
    for k, t in enumerate(["1   Master's research: biomarkers and gene expression", "2   Used-car price prediction", "3   Movie analysis", "4   Titanic survival", "5   Web scraping and MySQL", "6   Python fundamentals"]):
        c.drawString(M, H * 0.42 - (2.5 + k * 0.66) * cm, t)
    c.setFont("Sans", 8); c.setFillColor(GREY); c.drawString(M, 1.5 * cm, date.today().strftime("%B %Y")); c.restoreState()

def page(c, doc):
    c.saveState(); c.setFont("Sans", 7.5); c.setFillColor(GREY); c.drawString(M, 1.1 * cm, f"{AUTHOR}  ·  Python & Data Analysis Portfolio"); c.drawRightString(W - M, 1.1 * cm, str(doc.page))
    c.setStrokeColor(colors.HexColor("#D5DCE8")); c.setLineWidth(.5); c.line(M, 1.5 * cm, W - M, 1.5 * cm); c.restoreState()

doc = Doc(OUT, pagesize=A4, leftMargin=M, rightMargin=M, topMargin=1.8 * cm, bottomMargin=2.0 * cm, title="Python & Data Analysis Portfolio", author=AUTHOR)
fr = Frame(M, 2.0 * cm, AVAIL, H - 3.8 * cm, id="f", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
doc.addPageTemplates([PageTemplate("cover", [fr], onPage=cover), PageTemplate("main", [fr], onPage=page)])
toc = TableOfContents(); toc.levelStyles = [st["toc1"], st["toc2"]]
S = [NextPageTemplate("main"), PageBreak(), P("Contents", "h1n"), Spacer(1, 8), toc, PageBreak()]
H2 = lambda t: Paragraph(t, st["h2"])
SEC = lambda t: Paragraph(t, st["h1"])
R1, R2, R3, R4, R5, R6 = ["0%d_" % i for i in range(1, 7)]
f1, f2, f3, f4, f5 = "01_master_research/", "02_used_car/", "03_movies/", "04_titanic/", "05_web_scraping/"

# ---------------------------------------------------------------- overview
S += [SEC("Overview"), P("Six projects covering statistics for biological research, machine learning, data cleaning, exploratory analysis, web scraping and clean Python. "
      "Each project was rebuilt with verified results, unit tests, and an explicit list of what was wrong in the first version and how it was fixed.", "tag"),
      table([["#", "Project", "What it demonstrates", "Headline"],
             ["1", "Master's research", "ANOVA, Tukey, Welch, qPCR 2^-ΔΔCq, publication figures", "Found mislabeled error bars and a spreadsheet formula error"],
             ["2", "Used-car prices", "Feature engineering, leak-free pipelines, 188k rows", "R² 0.66 on log-price; dollar RMSE barely beats a median baseline"],
             ["3", "Movie analysis", "Multi-sheet merge, placeholder cleaning, EDA", "Genre, budget, season and studio patterns in 3,803 films"],
             ["4", "Titanic survival", "Rules vs ML, cross-validation, overfitting simulation", "Hand-tuned 83.5% falls to 81.8% on unseen passengers"],
             ["5", "Web scraping + MySQL", "Robust parsing, credentials out of code", "Card-based parser verified against the original results"],
             ["6", "Python fundamentals", "Validated, tested programs", "Student-records manager, NumPy data prep"]],
            [0.7 * cm, 3.4 * cm, 6.0 * cm, AVAIL - 10.1 * cm]),
      H2("Practices that run through every project")] + bullets([
 "<b>Verification over eyeballing.</b> Results are checked against independent calculations or the original outputs; 39 unit tests cover the logic.",
 "<b>Honest evaluation.</b> Hold-out sets, cross-validation, no data leakage, and reporting when extra effort did not help.",
 "<b>Documented corrections.</b> Each project lists what was wrong in the first version (for example error bars that were 5% of the mean, "
 "zeros treated as real values, in-sample accuracy presented as performance) and how it was fixed.",
 "<b>Security.</b> No credentials in code; environment variables and git-ignored <font name='Mono'>.env</font> files."]) + [PageBreak()]

# ---------------------------------------------------------------- 1 master
S += [SEC("1. Master's research: biomarkers and gene expression"),
      P("Statistical analysis and figures for a master's study of six experimental groups (control, two SP doses, cancer, and two cancer + SP doses; \"SP\" is the study's treatment, given at 30% and 100% dose levels). "
        "My role: data analysis and visualization. Design: 6 groups × 3 animals, 8 blood biomarkers and 4 genes.", "tag"),
      table([["Methods", "One-way ANOVA; Tukey HSD vs control and all pairs; Welch's ANOVA, Bartlett's and Levene's tests and Kruskal–Wallis as sensitivity checks; qPCR relative expression by 2^-ΔΔCq with statistics on ΔCq"],
             ["Tools", "Python, pandas, SciPy, Matplotlib, pytest, Jupyter"]], [2.4 * cm, AVAIL - 2.4 * cm]),
      img(f1 + "figures/hematological.png", maxh=10.5 * cm, caption="Hematological parameters: mean ± SD, dots = individual animals (n = 3), * p<0.05, ** p<0.01, *** p<0.001 vs control (Tukey HSD)"),
      H2("Key results")] + bullets([
 "Every biomarker shows an overall group effect (classic ANOVA p ≤ 0.014).",
 "Cancer vs control: red blood cells and hemoglobin lower, white blood cells and platelets higher (Tukey p &lt; 0.01 for all four).",
 "Cancer vs cancer + SP, tested directly: hemoglobin and platelets differ at both doses (HGB p = 0.012 / 0.003; PLT p ≤ 0.002), and RBCS at the 100% dose (p = 0.020); no significant difference for WBCS, urea, creatinine, SGPT or SGOT.",
 "SGPT and SGOT are lower than control in every other group.",
 "Genes vs Control: NFKAPP lower in Treatment (SP 100%), Cancer and Cancer + SP 100% (p &lt; 0.001); COX1 lower in Treatment (SP 100%) and Cancer + SP 100%; TNF-α higher in Treatment (SP 30%), Cancer + SP 30% and Cancer + SP 100% but unchanged in the Cancer group; CAM lower only in Treatment (SP 100%)."]) + [PageBreak(),
      img(f1 + "figures/biochemical.png", maxh=10.5 * cm, caption="Biochemical parameters: mean ± SD, dots = individual animals, same conventions"),
      H2("Gene expression (qPCR)"),
      P("Relative expression by the Livak 2^-ΔΔCq method from raw Cq values (Control as calibrator, beta-actin as reference), rebuilt in Python with Tukey tests on ΔCq. Samples A to F are the six study groups in order (Control, Treatment SP 30%, Treatment SP 100%, Cancer, Cancer + SP 30%, Cancer + SP 100%)."),
      img(f1 + "figures/bladder_genes.png", maxh=10.5 * cm, caption="Bladder gene expression: mean fold change ± SE (n = 3); * p<0.05, ** p<0.01, *** p<0.001 vs Control"),
      code(f1 + "src/qpcr_analysis.py", "def delta_delta_cq", "return d"),
      H2("Corrections to the original analysis"),
      table([["Issue in the original", "Fix"],
             ["Final figures labeled \"Mean ± SD\", but the error bars were 5% of each group mean", "Bars are the real sample SD computed from the data"],
             ["Exported Tukey table: group labels swapped but the sign of the mean difference was not (17 of 40 rows group − control, 23 control − group)", "mean_diff is always group − control (p-values were unaffected)"],
             ["CAM group D in the source workbook shows group B's Mean/SD/SE (formulas point at the wrong rows)", "Recomputed from raw Cq: 0.382 ± 0.079, not 0.474 ± 0.061; other 23 groups match exactly"],
             ["Equal-variance assumption never checked (n = 3 per group)", "Bartlett flags 5 markers but is sensitive to non-normality; the robust Levene test flags none. Welch and Kruskal–Wallis agree with ANOVA for all markers except creatinine (p ≈ 0.12 and 0.063), reported as suggestive only"]],
            [AVAIL * 0.52, AVAIL * 0.48]),
      P("Verified three ways: the original notebook's output, the original Excel ANOVA results stored with the raw data, and statsmodels Tukey HSD on the real per-animal data for all 8 markers (11 tests).", "small"), PageBreak()]

# ---------------------------------------------------------------- 2 used car
S += [SEC("2. Used-car price prediction"),
      P("Predict a used car's listing price from brand, model, age, mileage, engine, transmission, fuel, colour and accident history: 188,533 listings, regression on log(price).", "tag"),
      img(f2 + "figures/04_model_comparison.png", maxh=6.2 * cm, caption="Same train/test split (80/20, 37,707 held-out cars)"),
      table([["Model", "R² (log price)", "Median abs. error", "RMSE ($)"],
             ["Median baseline", "−0.003", "$15,298", "75,703"], ["Ridge", "0.613", "$7,360", "69,954"], ["Random forest", "0.657", "$6,568", "68,741"],
             ["HistGradientBoosting", "0.660", "$6,588", "68,673"], ["LightGBM", "0.661", "$6,592", "68,558"]], [5.5 * cm, 3.5 * cm, 4 * cm, AVAIL - 13 * cm]),
      H2("What this project shows")] + bullets([
 "<b>Honest evaluation.</b> Predicting the median for every car already gives RMSE $75.7k, so dollar RMSE barely separates models (it is dominated by a few extreme prices, up to $2.95M). I also report log-scale R², median error and RMSE without the top 1%.",
 "<b>Leak-free pipeline.</b> Imputation and encoding are fitted on the training split only. The first version scaled the whole dataset before splitting.",
 "<b>No rows dropped.</b> The engine text is parsed into horsepower, displacement and cylinders and missing fuel types are recovered from it, so the model can score every car.",
 "<b>Negative results reported.</b> Trim keywords and extra tuning changed R² by only ±0.002, so the simpler model was kept."]) + [
      img(f2 + "figures/05_predictions.png", maxh=7.4 * cm, caption="LightGBM: predicted vs actual, and median % error by price decile"),
      H2("Findings")] + bullets([
 "Age and mileage drive price (about 69% of the model's gain); cars with a reported accident sell for less.",
 "Mid-priced cars ($15k to $55k) are predicted to within about 18 to 25% (median); the cheapest (about 51%) and most expensive (about 41%) deciles are hardest.",
 "The remaining error is mostly information the listing does not contain (condition, options, location)."]) + [
      code(f2 + "src/used_car.py", "def metrics", "float(r2_score(y_usd, p_usd))}"), PageBreak()]

# ---------------------------------------------------------------- 3 movies
S += [SEC("3. Movie analysis"), P("What do budgets, genres, release timing and studios say about a film's financial and critical performance? 3,803 films from a seven-sheet TMDB-style workbook.", "tag"),
      H2("Cleaning decisions"),
      table([["Problem in the first version", "Fix"],
             ["Budget or revenue of 0 treated as real (15% and 22% of films)", "Treated as missing; values under $100k are placeholders too. 2,846 films have usable budget and revenue"],
             ["\"Return on investment\" computed as revenue − budget (that is profit)", "ROI = (revenue − budget) ÷ budget"],
             ["Genres split on spaces: \"Science Fiction\" became \"Science\" and \"Fiction\"", "Multi-word genres kept intact"],
             ["Language code xx recoded to French", "Left unchanged (only 1 film)"]], [AVAIL * 0.5, AVAIL * 0.5]),
      code(f3 + "src/movies.py", "def clean", 'd["is_english"] = d["original_language"].eq("en")', maxlines=26),
      img(f3 + "figures/02_genres.png", maxh=7.4 * cm, caption="Films per genre, median revenue and median ROI"), H2("Key findings")] + bullets([
 "76% of films with finance data were profitable; the median film earned 2.2× its budget.",
 "Animation, Adventure, Fantasy and Family have the highest median revenue ($125M to $210M). Horror, Music and Animation have the highest median ROI; Horror achieves it with small budgets and 83% profitable films. Drama is the most common genre but has ROI 0.94.",
 "On log scales revenue grows as budget<super>0.92</super> (r = 0.60): a 10% bigger budget goes with roughly 9% more revenue, so returns per dollar fall as budgets grow.",
 "Median revenue is highest for June ($129M), May, July and Nov to Dec, and lowest for September ($37M); studios schedule their biggest films in those windows.",
 "Rating is only weakly related to revenue (Spearman ρ = 0.16); longer films are rated higher (ρ = 0.44)."]) + [
      img(f3 + "figures/04_budget_revenue.png", maxh=8.8 * cm, caption="Budget vs revenue on log scales with fitted trend and break-even line"),
      P("Caveats: money is not inflation-adjusted; company totals credit every co-producer with a film's full revenue; findings are associations, not causal effects.", "small"), PageBreak()]

# ---------------------------------------------------------------- 4 titanic
S += [SEC("4. Titanic survival: rules vs honest evaluation"),
      P("A course exam solved with hand-written rules scored 83.5%. I reproduced the rules exactly and then asked how much of that would survive on passengers the rules were not tuned on.", "tag"),
      img(f4 + "figures/02_accuracy_comparison.png", maxh=7.4 * cm, caption="The hatched bar is measured on the data it was tuned on"),
      table([["Model", "Accuracy", "How measured"],
             ["Everyone dies / sex only", "61.6% / 78.7%", "all 891 passengers"], ["Hand-tuned rules (exam)", "83.5%", "in-sample (tuned and scored on the same passengers)"],
             ["Same kind of rules, re-tuned", "81.8% ± 2.4", "tuned on 70%, scored on unseen 30%, 40 random splits"],
             ["Logistic regression", "82.2% ± 2.4", "5-fold CV × 10 repeats"], ["Random forest / gradient boosting", "82.8% ± 2.4 / 2.0", "same"]], [5.2 * cm, 3.6 * cm, AVAIL - 8.8 * cm]),
      H2("Findings")] + bullets([
 "<b>The 83.5% was about 2 points optimistic.</b> Re-tuning the same style of rule on part of the data gains 1.9 points on the training portion that vanish on unseen passengers.",
 "<b>ML adds about one point over honest rules, not five.</b> The three stronger models are statistically indistinguishable, so I chose the interpretable logistic regression.",
 "Hold-out (n = 179): logistic regression 83.2% accuracy, AUC 0.87; the sampling error at this size is about ±2.8 points.",
 "Women survived at 74% vs 19% for men; first-class women 97%, third-class men 14%. The title \"Master\" (boys) multiplies the odds of survival about 6×."]) + [
      code(f4 + "src/titanic.py", "def rule_hand_tuned", "return r.astype(int)", maxlines=14),
      img(f4 + "figures/01_eda.png", maxh=8.6 * cm, caption="Who survived? Survival rate by sex, class, age, family size, title and fare"),
      img(f4 + "figures/03_final_model.png", maxh=6.6 * cm, caption="Hold-out confusion matrix, ROC curves and odds ratios (logistic regression)"), PageBreak()]

# ---------------------------------------------------------------- 5 web scraping
S += [SEC("5. Web scraping and Python-to-MySQL"),
      P("A listing scraper with an offline-testable parser, a link-extraction notebook, and a MySQL analysis notebook whose credentials live outside the code.", "tag"),
      img(f5 + "figures/price_distribution.png", maxh=6.4 * cm, caption="Price distribution and price vs size for one page of 24 Chicago listings"),
      H2("Scraper design")] + bullets([
 "<b>One record per listing card.</b> The first version gathered beds, baths, prices and square footage into separate lists, so a missing field would silently shift later values into the wrong row. The card-based parser turns missing values into NA and converts text such as \"$1,695,000\" to integers.",
 "<b>Verified.</b> On the saved page from the original notebook (24 listings) the new parser returns exactly the same bedrooms, prices and square footage as the original lists; 4 unit tests cover missing fields.",
 "<b>Polite by default.</b> Descriptive User-Agent, timeout, fixed delay. Check robots.txt and the terms of use before scraping; scraped data is not committed to the repo."]) + [
      code(f5 + "src/century21_scraper.py", "def parse_listings", "    return df", maxlines=30),
      H2("Credentials: no passwords in code"),
      P("The database helper reads <font name='Mono'>DB_HOST, DB_USER, DB_PASSWORD, DB_NAME</font> from environment variables or a git-ignored <font name='Mono'>.env</font> file and stops with a clear message if the password is missing. "
        "A small tool removes a leaked secret from existing notebooks (code, outputs and metadata) without printing it. The MySQL notebook reproduces the SQL portfolio's monthly-revenue result."),
      code(f5 + "src/db.py", "def get_engine", "pool_pre_ping=True)", maxlines=12), PageBreak()]

# ---------------------------------------------------------------- 6 fundamentals
S += [SEC("6. Python fundamentals"),
      P("Two small programs finished properly: the course versions were incomplete.", "tag"),
      table([["Program", "What it shows"],
             ["students.py", "File-backed student-records manager: add, print, search, remove, update GPA, sort; input validation and duplicate detection"],
             ["ml_prep.py", "NumPy z-score normalisation fitted on training data only, and a reproducible train / validation / test split"]], [3.4 * cm, AVAIL - 3.4 * cm]),
      P("The original menu offered remove, update and sort but implemented only 3 of 6 options, and the list manager removed items while looping over the same list (which skips elements). "
        "These versions complete the features and are covered by 7 unit tests."),
      code("06_python_fundamentals/src/students.py", "def parse", "return Student(first, last, int(term), g, reg)", maxlines=24),
      H2("Verification summary"),
      table([["Project", "Unit tests", "Independent verification"],
             ["1 Master's research", "11", "Matches the original notebook and Excel ANOVA output; matches statsmodels on the raw data; raw data = summary table to 1e-13; qPCR matches 23 of 24 workbook groups"],
             ["2 Used cars", "6", "Parsing and metrics tests; same split across all models"],
             ["3 Movies", "6", "Cleaning rules (zeros, ROI, genres) tested"],
             ["4 Titanic", "5", "Exam accuracies reproduced exactly (61.62%, 78.68%, 83.50%)"],
             ["5 Web scraping", "4", "Parser output identical to the original notebook's lists"],
             ["6 Fundamentals", "7", "Validation, CRUD and split reproducibility tested"]], [4.2 * cm, 2.2 * cm, AVAIL - 6.4 * cm])]
doc.multiBuild(S); print("wrote", OUT)
