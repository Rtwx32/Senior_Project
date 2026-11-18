"""Step 12 - sample cafés for the manual café-type labelling (step 9أ.3) and write the labelling sheet.

The sample is drawn from the combined café layer and is proportional to the number of cafés in each
district (systematic sampling over the layer sorted by district). It is split into batches of
BATCH_SIZE cafés, one batch per labeller. OVERLAP cafés from the sample get a second, blind label from
another batch for Cohen's κ, and CALIBRATION cafés outside the sample are labelled by everyone first.
Labelling rules: methodology/دليل تصنيف أنواع الكافيهات.md

Input
  data/interim/cafes_combined.parquet      from 02c_merge_sp1.py; cafe_id is the row number here,
                                           so re-sample if the layer is rebuilt
Output
  data/interim/cafe_type_labelling.xlsx    sheets: instructions, calibration, main labels, second labels

The filled-in sheet is kept in pilot/inputs/cafe_type_labels.xlsx (re-running this script overwrites
the copy in data/interim). Its 'التصنيف' sheet holds the labels: 293 cafés, the 7 sampled places that
are not cafés were removed. The 'تصنيف ثانٍ' sheet was filled at random and is not a label set.
"""
from urllib.parse import quote

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from config import INTERIM

N_SAMPLE = 300
BATCH_SIZE = 15
OVERLAP = 50
CALIBRATION = 10
SEED = 42

TYPES = ["drive", "quick", "study", "social", "unknown"]
LABEL_COLS = ["type", "secondary_type", "confidence", "evidence", "labeler"]
OUT = INTERIM / "cafe_type_labelling.xlsx"

README = [
    ["دليل التصنيف", "methodology/دليل تصنيف أنواع الكافيهات.md"],
    ["", ""],
    ["الخطوة 1", "صنّف ورقة «معايرة» أولًا (كل الأعضاء، 10 كافيهات)، ثم ناقشوا الاختلافات قبل البدء"],
    ["الخطوة 2", "كل عضو يأخذ دفعة (batch) من ورقة «التصنيف» ويكتب اسمه في labeler"],
    ["الخطوة 3", "ورقة «تصنيف ثانٍ» فيها 50 كافيه من العيّنة لعضو آخر؛ لا تنظر لتصنيف زميلك"],
    ["", ""],
    ["type", "drive = درايف ثرو | quick = سريع/تيك أواي | study = مذاكرة/عمل | social = جلسات/عائلي | unknown = غير محدد"],
    ["secondary_type", "اختياري: نوع ثانٍ واضح"],
    ["confidence", "1 = تخمين | 2 = مرجّح | 3 = واضح جدًّا"],
    ["evidence", "الدليل باختصار، مثل: خيار درايف + 6 مراجعات عن السيارة"],
    ["maps_link", "يفتح بحث Google Maps باسم الكافيه عند إحداثياته؛ تأكد أنه المكان الصحيح"],
]


def maps_link(name, lat, lon):
    return f"https://www.google.com/maps/search/{quote(str(name))}/@{lat:.6f},{lon:.6f},18z"


def systematic(df, n, rng):
    """Every k-th café of the layer sorted by district: proportional allocation across districts."""
    order = df.assign(_r=rng.random(len(df))).sort_values(["district", "_r"])
    step = len(order) / n
    pos = (rng.random() * step + step * np.arange(n)).astype(int)
    return order.iloc[pos].drop(columns="_r")


def sheet_rows(df):
    out = df.reset_index(names="cafe_id")[["cafe_id", "name", "district", "category", "rating", "reviews", "lat", "lon"]]
    out["maps_link"] = [maps_link(*r) for r in out[["name", "lat", "lon"]].itertuples(index=False)]
    for c in LABEL_COLS:
        out[c] = ""
    return out


def style(path):
    wb = load_workbook(path)
    header = PatternFill("solid", fgColor="DDEBF7")
    for ws in wb.worksheets[1:]:
        cols = {c.value: c.column_letter for c in ws[1]}
        last = ws.max_row
        for c in ws[1]:
            c.font, c.fill = Font(bold=True), header
        for cell in ws[cols["maps_link"]][1:]:
            cell.hyperlink, cell.value, cell.font = cell.value, "فتح", Font(color="0563C1", underline="single")
        for col, values in (("type", TYPES), ("secondary_type", TYPES), ("confidence", ["1", "2", "3"])):
            dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{cols[col]}2:{cols[col]}{last}")
        widths = {"name": 30, "district": 18, "category": 16, "evidence": 40, "maps_link": 8}
        for name, letter in cols.items():
            ws.column_dimensions[letter].width = widths.get(name, 12)
        ws.freeze_panes = "C2"
        ws.sheet_view.rightToLeft = True
    wb.worksheets[0].column_dimensions["A"].width = 16
    wb.worksheets[0].column_dimensions["B"].width = 100
    wb.worksheets[0].sheet_view.rightToLeft = True
    wb.save(path)


def main():
    rng = np.random.default_rng(SEED)
    cafes = pd.read_parquet(INTERIM / "cafes_combined.parquet")
    cafes["district"] = cafes["district"].fillna("بدون حي")

    sample = systematic(cafes, N_SAMPLE, rng).sample(frac=1, random_state=SEED)
    main_sheet = sheet_rows(sample)
    main_sheet.insert(1, "batch", np.arange(len(main_sheet)) // BATCH_SIZE + 1)

    # second labels: evenly spaced rows of the (already shuffled) sample, so every batch gives and takes
    # 2-3 cafés, handed to the batch half-way round, so no one labels the same café twice
    n_batches = main_sheet["batch"].max()
    second = main_sheet.iloc[np.linspace(0, len(main_sheet), OVERLAP, endpoint=False).astype(int)].copy()
    second["batch"] = (second["batch"] + n_batches // 2 - 1) % n_batches + 1
    second = second.sort_values("batch")

    calib = sheet_rows(cafes.drop(sample.index).sample(CALIBRATION, random_state=SEED))

    with pd.ExcelWriter(OUT) as xw:
        pd.DataFrame(README, columns=["البند", "الشرح"]).to_excel(xw, sheet_name="اقرأ أولًا", index=False)
        calib.to_excel(xw, sheet_name="معايرة", index=False)
        main_sheet.to_excel(xw, sheet_name="التصنيف", index=False)
        second.to_excel(xw, sheet_name="تصنيف ثانٍ", index=False)
    style(OUT)

    print(f"sample {len(main_sheet)} cafés in {n_batches} batches of {BATCH_SIZE}, "
          f"{len(second)} second labels, {len(calib)} calibration -> {OUT}")
    share = pd.concat([cafes.district.value_counts(normalize=True).rename("layer"),
                       sample.district.value_counts(normalize=True).rename("sample")], axis=1).fillna(0)
    print("largest districts, share in layer vs sample:")
    print(share.sort_values("layer", ascending=False).head(8).round(3).to_string())


if __name__ == "__main__":
    main()
