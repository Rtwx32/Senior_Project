"""Step 16 - manual labelling of 300 Jeddah reviews (aspect + sentiment), blind, with inter-annotator agreement.

Plan item 9.1: 300 Jeddah reviews, Cohen's kappa >= 0.6 -> data/interim/jeddah_reviews_labeled.csv.
The labels are the answer key for the NLP model: the model must not see them and the labellers must not see the
model's output (blind labelling), otherwise the accuracy we report would be measuring agreement with itself.

  python 16_review_labels.py make      build the two labelling workbooks and the answer key (fixed seed). The key
                                       (stars, café) is git-ignored so labellers cannot see the stars;
                                       re-running make rebuilds it and never overwrites a workbook
  python 16_review_labels.py import <review_labels_export.csv>
                                       write labels saved from the keyboard labelling page into the main workbook
                                       (main aspect + sentiment in C/D, further aspects in F "جوانب إضافية")
  python 16_review_labels.py collect   read the filled workbooks back, report kappa, write the labelled file

Sample (make):
  - source: data/existing/All_Reviews.xlsx (the team's Apify export of Jeddah cafés, Feb 2026)
  - Arabic reviews (originalLanguage = ar), 15-400 characters, duplicate texts dropped
  - stratified by stars so negative and mixed reviews are well represented (the export is 78% five-star):
    1*: 60, 2*: 45, 3*: 60, 4*: 60, 5*: 75 = 300; at most 25 reviews per café
  - only the review text goes into the workbooks: no stars (they would bias the sentiment label), no café,
    no reviewer data
Assignment (one main labeller, as the team decided on 2026-11-15):
  - labeller_01_main.xlsx: all 300 reviews, labelled by one person (the labels used for scoring the model)
  - labeller_02_agreement.xlsx: 60 of the 300 (20%, random), for a second person who labels them blind and
    independently; Cohen's kappa between the two on these 60 is the agreement figure the plan asks for.
    If nobody fills it, collect still writes the labels and says that agreement was not measured
Labels (same scheme as the Riyadh training set, Al-Dossari 2025, so the model can be scored on Jeddah):
  aspect: المشروبات / المأكولات / الخدمة / الجلسات / الاسعار  (+ "أخرى" when none fits; excluded from scoring)
  sentiment: ايجابي / سلبي / محايد
"""
import sys
from copy import copy

import numpy as np
import pandas as pd
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from config import INTERIM, ROOT, SEED

SRC = ROOT / "data" / "existing" / "All_Reviews.xlsx"
OUT_DIR = INTERIM / "review_labels"
KEY = OUT_DIR / "_key_do_not_share.csv"          # sample + assignment + stars; not for labellers
LABELLED = INTERIM / "jeddah_reviews_labeled.csv"

MAIN_FILE = "labeller_01_main.xlsx"
AGREEMENT_FILE = "labeller_02_agreement.xlsx"
N_OVERLAP = 60
STAR_QUOTA = {1: 60, 2: 45, 3: 60, 4: 60, 5: 75}
MAX_PER_CAFE = 25
ASPECTS = ["المشروبات", "المأكولات", "الخدمة", "الجلسات", "الاسعار", "أخرى"]
SENTIMENTS = ["ايجابي", "سلبي", "محايد"]

GUIDE = [
    ("طريقة التصنيف", ""),
    ("1", "اقرأ كل مراجعة، واختر من القائمة المنسدلة: الجانب الرئيسي، ثم المشاعر تجاهه."),
    ("2", "صنّف بنفسك بدون نقاش مع زملائك ولا استخدام أي أداة ذكاء اصطناعي، فهذا التصنيف هو مفتاح الإجابة اللي نقيس عليه النموذج."),
    ("3", "إذا المراجعة تتكلم عن أكثر من جانب، اختر الجانب اللي أخذ أكثر كلام أو اللي عليه الحكم الأوضح."),
    ("4", "إذا ما تقدر تحدد، اكتب سببك في عمود الملاحظة، لكن لا تترك الجانب والمشاعر فاضية."),
    ("", ""),
    ("الجانب", ""),
    ("المشروبات", "القهوة والشاي والعصائر وطعمها وجودتها. مثال: «القهوة ممتازة ومحمصة صح»"),
    ("المأكولات", "الحلى والأكل والمعجنات. مثال: «الكيكة ناشفة»"),
    ("الخدمة", "الموظفين، سرعة الطلب، التعامل، الدرايف ثرو، النظافة. مثال: «الطلب تأخر والموظف ما رد»"),
    ("الجلسات", "المكان والديكور والجو والهدوء والزحمة والمواقف والإطلالة. مثال: «جلسات مريحة وهادية للمذاكرة»"),
    ("الاسعار", "الأسعار والقيمة مقابل السعر. مثال: «غالي مقارنة بالكمية»"),
    ("أخرى", "إذا المراجعة ما تتكلم عن أي جانب من الخمسة، مثل: «ان شاء الله أزوره» أو كلام عام بدون موضوع"),
    ("", ""),
    ("المشاعر", ""),
    ("ايجابي", "رأي إيجابي في الجانب. مثال: «أحلى لاتيه جربته»"),
    ("سلبي", "رأي سلبي أو شكوى. مثال: «الأسعار مبالغ فيها»"),
    ("محايد", "وصف بدون حكم، أو إيجابي وسلبي بنفس القوة. مثال: «طلبت لاتيه وكرواسون» أو «القهوة حلوة بس غالية»"),
]


def make():
    rng = np.random.default_rng(SEED)
    r = pd.read_excel(SRC)
    r["text"] = r["text"].fillna("").astype(str).str.strip()
    r = r[(r.originalLanguage == "ar") & r.text.str.len().between(15, 400) & r.stars.isin(STAR_QUOTA)]
    r = r.drop_duplicates("text").reset_index(drop=True)
    r = r.sample(frac=1, random_state=SEED).reset_index(drop=True)

    picked, per_cafe = [], {}
    for stars, quota in STAR_QUOTA.items():
        got = 0
        for i, row in r[r.stars == stars].iterrows():
            if got == quota:
                break
            if per_cafe.get(row.title, 0) >= MAX_PER_CAFE:
                continue
            picked.append(i)
            per_cafe[row.title] = per_cafe.get(row.title, 0) + 1
            got += 1
        if got < quota:
            sys.exit(f"only {got} usable {stars}-star reviews for a quota of {quota}")
    s = r.loc[picked, ["text", "stars", "title"]].rename(columns={"title": "cafe"})
    s = s.sample(frac=1, random_state=SEED).reset_index(drop=True)
    s.insert(0, "review_id", [f"R{i + 1:03d}" for i in range(len(s))])

    s["in_agreement_set"] = False
    s.loc[rng.choice(len(s), N_OVERLAP, replace=False), "in_agreement_set"] = True

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    s.to_csv(KEY, index=False, encoding="utf-8-sig")
    for name, rows in ((MAIN_FILE, s), (AGREEMENT_FILE, s[s.in_agreement_set])):
        path = OUT_DIR / name
        if path.exists():                            # never overwrite a workbook someone may have filled
            continue
        write_sheet(path, rows.sample(frac=1, random_state=SEED + len(rows)))
    print(f"{len(s)} reviews ({N_OVERLAP} also in the agreement file); stars {s.stars.value_counts().sort_index().to_dict()};"
          f" cafés {s.cafe.nunique()}; workbooks in {OUT_DIR}")


def write_sheet(path, rows):
    wb = Workbook()
    ws = wb.active
    ws.title = "التصنيف"
    ws.sheet_view.rightToLeft = True
    head = ["رقم المراجعة", "نص المراجعة", "الجانب", "المشاعر", "ملاحظة (اختياري)"]
    ws.append(head)
    for _, x in rows.iterrows():
        ws.append([x.review_id, x.text, None, None, None])
    fill = PatternFill("solid", start_color="1F4E78")
    for c in ws[1]:
        c.font = Font(name="Arial", bold=True, color="FFFFFF")
        c.fill = fill
        c.alignment = Alignment(horizontal="center", vertical="center")
    inp = PatternFill("solid", start_color="FFF2CC")
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.font = Font(name="Arial", size=11)
            c.alignment = Alignment(wrap_text=True, vertical="top")
        for c in row[2:5]:
            c.fill = inp
    for col, w in zip("ABCDE", (12, 70, 16, 12, 30)):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A2"
    n = len(rows) + 1
    for col, opts in (("C", ASPECTS), ("D", SENTIMENTS)):
        dv = DataValidation(type="list", formula1='"' + ",".join(opts) + '"', allow_blank=False,
                            showErrorMessage=True, errorTitle="قيمة غير مسموحة", error="اختر من القائمة")
        ws.add_data_validation(dv)
        dv.add(f"{col}2:{col}{n}")

    g = wb.create_sheet("طريقة التصنيف")
    g.sheet_view.rightToLeft = True
    for a, b in GUIDE:
        g.append([a, b])
    for row in g.iter_rows():
        for c in row:
            c.font = Font(name="Arial", size=11, bold=(c.column == 1))
            c.alignment = Alignment(wrap_text=True, vertical="top")
    g.column_dimensions["A"].width = 16
    g.column_dimensions["B"].width = 95
    g["B2"].font = Font(name="Arial", size=11)
    wb.save(path)


def cohen_kappa(a, b):
    labels = sorted(set(a) | set(b))
    a, b = pd.Series(a).reset_index(drop=True), pd.Series(b).reset_index(drop=True)
    po = (a == b).mean()
    pe = sum((a == l).mean() * (b == l).mean() for l in labels)
    return (po - pe) / (1 - pe) if pe < 1 else 1.0


def read_labels(name):
    ws = load_workbook(OUT_DIR / name, data_only=True)["التصنيف"]
    lab = pd.DataFrame([dict(review_id=r[0], aspect=r[2], sentiment=r[3], note=r[4],
                             extra=r[5] if len(r) > 5 else None)
                        for r in ws.iter_rows(min_row=2, values_only=True) if r[0]])
    empty = (lab.aspect.isna() | lab.sentiment.isna()).sum()
    print(f"{name}: {len(lab) - empty} of {len(lab)} rows labelled")
    return lab.dropna(subset=["aspect", "sentiment"])


def collect():
    key = pd.read_csv(KEY)
    main = key.merge(read_labels(MAIN_FILE), on="review_id")
    second = read_labels(AGREEMENT_FILE)
    pair = main[["review_id", "aspect", "sentiment"]].merge(second[["review_id", "aspect", "sentiment"]],
                                                           on="review_id", suffixes=("_1", "_2"))
    if len(pair):
        print(f"kappa on {len(pair)} double-labelled reviews: aspect {cohen_kappa(pair.aspect_1, pair.aspect_2):.2f}, "
              f"sentiment {cohen_kappa(pair.sentiment_1, pair.sentiment_2):.2f} (target >= 0.6)")
    else:
        print("agreement NOT measured: nobody has filled the agreement file yet (the plan asks for kappa >= 0.6)")
    out = main[["review_id", "text", "aspect", "sentiment", "extra", "note", "stars", "cafe"]].rename(
        columns={"extra": "extra_aspects"})
    out.to_csv(LABELLED, index=False, encoding="utf-8-sig")
    print(f"{len(out)} labelled reviews -> {LABELLED}  ({(out.aspect == 'أخرى').sum()} marked أخرى, "
          f"{out.extra_aspects.notna().sum()} with more than one aspect)")


def import_page(csv_path, name=MAIN_FILE):
    """Write labels saved from the keyboard labelling page (review_labels_export.csv) into a workbook.
    Column C/D keep the MAIN aspect and its sentiment (the first one chosen; used for scoring the model);
    column F holds any further aspects as 'aspect:sentiment' separated by '؛'."""
    exp = pd.read_csv(csv_path, dtype=str, encoding="utf-8-sig").fillna("")
    bad = exp[(exp.aspect != "") & (~exp.aspect.isin(ASPECTS) | ~exp.sentiment.isin(SENTIMENTS))]
    if len(bad):
        sys.exit(f"unexpected labels in {csv_path}: {bad.head().to_dict('records')}")
    by_id = exp.set_index("review_id")
    path = OUT_DIR / name
    wb = load_workbook(path)
    ws = wb["التصنيف"]
    if ws.cell(1, 6).value is None:
        ws.cell(1, 6, "جوانب إضافية")
        ws.cell(1, 6).font = copy(ws.cell(1, 5).font)
        ws.cell(1, 6).fill = copy(ws.cell(1, 5).fill)
        ws.cell(1, 6).alignment = copy(ws.cell(1, 5).alignment)
        ws.column_dimensions["F"].width = 34
    n = 0
    for r in range(2, ws.max_row + 1):
        rid = ws.cell(r, 1).value
        if rid not in by_id.index or not by_id.at[rid, "aspect"]:
            continue
        x = by_id.loc[rid]
        ws.cell(r, 3, x.aspect)
        ws.cell(r, 4, x.sentiment)
        ws.cell(r, 5, x.note or None)
        ws.cell(r, 6, x.extra or None)
        n += 1
    wb.save(path)
    print(f"{n} labelled rows written to {path}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "make"
    if cmd == "import":
        import_page(sys.argv[2])
    else:
        {"make": make, "collect": collect}[cmd]()
