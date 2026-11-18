"""Step 11 - English copies of the output tables and Excel files (safe to re-run).

Column headers and the Arabic values that have a fixed translation are converted to English:
district names (Overture's English names), saturation level, rent source, SHAP reasons
(08_recommend.py) and SP1 review issues. Café names are proper names and stay as written.
The originals are untouched; each English copy goes into an 'english' folder next to its source.

Usage:  python 11_english.py            # every outputs/tables*/*.csv and data/interim/*.xlsx
        python 11_english.py FILE ...   # only these files
"""
import importlib
import re
import sys
from pathlib import Path

import pandas as pd

from config import RAW, ROOT

ARABIC = re.compile(r"[؀-ۿ]")

HEADERS = {"الحي": "district", "درجة_الملاءمة": "suitability", "مستوى_التشبع": "saturation",
           "كافيهات_حالية": "existing_cafes", "متوقع_حسب_المحيط": "expected_cafes",
           "إيجار_سنوي_تقديري": "estimated_annual_rent_sar", "مصدر_الإيجار": "rent_source",
           "أهم_الأسباب": "top_reasons", "معروض_الأنواع": "type_supply"}

SATURATION = {"منخفض": "low", "متوازن": "balanced", "مرتفع": "high"}
RENT_SOURCE = {"REGA (الحي)": "REGA (district)", "تقدير: متوسط جدة": "estimate: Jeddah average",
               "تقدير: الأحياء المجاورة (REGA)": "estimate: neighbouring districts (REGA)"}

# one English phrase per model feature, matching the Arabic reasons in 08_recommend.py
REASONS = {
    "poi_food_and_drink_ta": "density of restaurants and food outlets around it",
    "poi_shopping_ta": "density of shops", "poi_services_and_business_ta": "business and services density (daytime demand)",
    "poi_education_ta": "near schools and universities", "poi_lodging_ta": "near hotels",
    "poi_all_ta": "overall commercial activity", "pop": "population in the cell", "pop_ta": "population within reach",
    "road_secondary_m": "commercial/secondary streets", "road_local_m": "dense local street network",
    "road_major_m": "major roads", "dist_major_road": "near a major road", "bldg_n": "building density",
    "bldg_area": "built floor area", "bldg_area_ta": "built mass around it", "built_frac": "built-up share",
    "dist_hotel": "near hotels", "dist_office": "near offices", "dist_university": "near universities",
    "dist_mall": "near malls", "dist_sea": "near the sea/corniche", "dist_hospital": "near hospitals",
    "dist_school": "near schools", "dist_beach_park": "near parks and beaches", "road_ta": "road density around it",
}

ISSUES = {"مشاكل الموظفين": "staff problems", "سوء جودة القهوة": "poor coffee quality",
          "مشاكل الإنترنت/wifi": "internet/wifi problems", "سوء جودة الحلا/الأكل": "poor dessert/food quality",
          "غلاء الأسعار": "high prices", "مشاكل الجلسات": "seating problems", "لا توجد مشاكل عامة": "no general problems",
          "تأخير في الخدمة": "slow service", "الجو العام/الخصوصية": "atmosphere/privacy",
          "تدني النظافة": "poor cleanliness", "ازدحام المكان": "crowding", "نقص المواقف": "lack of parking"}


def reason_map():
    """Arabic reason -> English, keyed through the feature names so both stay in sync with 08_recommend.py."""
    ar = importlib.import_module("08_recommend").AR
    return {ar[k]: en for k, en in REASONS.items() if k in ar}


def district_map():
    d = pd.read_parquet(RAW / "overture_districts_jeddah.parquet", columns=["name", "name_en"])
    return dict(zip(d.name.str.strip(), d.name_en))


def is_text(s):
    return pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s)


def translate_frame(df, dmap, rmap):
    df = df.rename(columns=lambda c: HEADERS.get(str(c).strip(), c)).copy()
    for col in df.columns:
        s = df[col]
        if not is_text(s) or not s.astype(str).str.contains(ARABIC).any():
            continue
        if col == "district":
            df[col] = s.map(lambda v: dmap.get(str(v).strip(), v) if pd.notna(v) else v)
        elif col == "saturation":
            df[col] = s.map(lambda v: SATURATION.get(v, v))
        elif col == "rent_source":
            df[col] = s.map(lambda v: RENT_SOURCE.get(v, v))
        elif col == "top_reasons":
            df[col] = s.map(lambda v: ", ".join(rmap.get(p.strip(), p.strip()) for p in str(v).split("،"))
                            if pd.notna(v) else v)
        elif col == "issues":
            df[col] = s.map(lambda v: " | ".join(ISSUES.get(p.strip(), p.strip()) for p in str(v).split("|"))
                            if pd.notna(v) else v)
        elif col == "nearest_5_competitors":
            df[col] = s.str.replace(r"(\d+)م\)", r"\1 m)", regex=True)
    if "district" in df and "district_en" in df:
        df = df.drop(columns="district_en")
    return df


def still_arabic(df):
    return [c for c in df.columns if ARABIC.search(str(c)) or
            (is_text(df[c]) and df[c].astype(str).str.contains(ARABIC).any())]


def convert(path, dmap, rmap):
    out = path.parent / "english" / path.name
    out.parent.mkdir(exist_ok=True)
    if path.suffix == ".csv":
        sheets = {None: translate_frame(pd.read_csv(path), dmap, rmap)}
        sheets[None].to_csv(out, index=False, encoding="utf-8-sig")
    else:
        sheets = {n: translate_frame(d, dmap, rmap) for n, d in pd.read_excel(path, sheet_name=None).items()}
        with pd.ExcelWriter(out, engine="openpyxl") as w:
            for n, d in sheets.items():
                d.to_excel(w, sheet_name=n, index=False)
                w.sheets[n].freeze_panes = "A2"
    left = {n: still_arabic(d) for n, d in sheets.items() if still_arabic(d)}
    print(f"{out.relative_to(ROOT)}" + (f"   Arabic kept (names): {left}" if left else ""))


def main():
    files = [Path(f).resolve() for f in sys.argv[1:]] or sorted(
        [*ROOT.glob("outputs/tables*/*.csv"), *ROOT.glob("data/interim/*.xlsx")])
    files = [f for f in files if not f.name.startswith("~$")]
    dmap, rmap = district_map(), reason_map()
    for f in files:
        convert(f, dmap, rmap)


if __name__ == "__main__":
    main()
