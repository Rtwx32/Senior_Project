"""Step 18 - accuracy of the automatic café-type classifier (12_cafe_types.py) against the team's manual labels
(plan step 9a.3; criterion: accuracy >= 85%, otherwise improve the rules before going on).

Manual labels: pilot/inputs/cafe_type_labels.xlsx, sheet 'التصنيف' (293 cafés, labelled from their Google Maps
pages; see methodology/دليل تصنيف أنواع الكافيهات.md). Its 'تصنيف ثانٍ' sheet was filled at random and is not
used, so agreement between labellers (kappa) is not measured here.
The labelled cafés are matched to the v3 layer by name and location (50 m, as in 02b).

Reported
  accuracy            primary type, all matched cafés (unknown counts as a class)
  coverage            share of cafés the classifier gives a type at all
  precision           when the classifier names a type, how often the manual label agrees
  flag recall         per manual type: share whose type is among the classifier's flags
  confusion matrix    manual (rows) x automatic (columns)
Run from pilot/ after 12_cafe_types.py:  python 18_type_accuracy.py
Outputs: outputs/tables_v3/type_classifier_accuracy.csv, type_confusion.csv
"""
import importlib
import os

os.environ["PIPELINE_VERSION"] = "v3"

import pandas as pd                    # noqa: E402

from config import INTERIM, ROOT, TAB  # noqa: E402

m02b = importlib.import_module("02b_merge_google")
sp1 = importlib.import_module("02c_merge_sp1")

LABELS = ROOT / "pilot" / "inputs" / "cafe_type_labels.xlsx"
CODE = {"drive": "درايف ثرو", "quick": "سريع/تيك أواي", "study": "مذاكرة/عمل", "social": "جلسات/عائلي",
        "unknown": "غير محدد"}
FLAG = {"درايف ثرو": "t_drive", "سريع/تيك أواي": "t_quick", "مذاكرة/عمل": "t_study", "جلسات/عائلي": "t_seating"}


def manual():
    m = pd.read_excel(LABELS, sheet_name="التصنيف")
    m["manual"] = m["type"].astype(str).str.split("=").str[0].str.strip().map(CODE)
    return m.dropna(subset=["manual", "lat", "lon"]).reset_index(drop=True)


def main():
    m = manual()
    typed = pd.read_parquet(INTERIM / "cafes_typed.parquet").reset_index(drop=True)
    hit = m02b.best_match(sp1.to_metric(m), sp1.to_metric(typed))
    m = m[hit.dst_idx.values >= 0].copy()
    auto = typed.iloc[hit.dst_idx.values[hit.dst_idx.values >= 0]].reset_index(drop=True)
    m = m.reset_index(drop=True).join(auto[["type", "type_evidence"] + list(FLAG.values())].rename(columns={"type": "auto"}))
    n_lab = len(manual())
    rows = [dict(metric="manual labels", value=n_lab),
            dict(metric="matched to the v3 layer (50 m + name)", value=len(m))]
    acc = (m.manual == m.auto).mean()
    rows.append(dict(metric="accuracy, primary type (criterion >= 0.85)", value=round(acc, 3)))
    typed_rows = m[m.auto != "غير محدد"]
    rows.append(dict(metric="coverage: share given a type by the classifier", value=round(len(typed_rows) / len(m), 3)))
    rows.append(dict(metric="precision: manual agrees when classifier names a type",
                     value=round((typed_rows.manual == typed_rows.auto).mean(), 3) if len(typed_rows) else None))
    known = m[m.manual != "غير محدد"]
    rows.append(dict(metric="accuracy on cafés the labeller could type", value=round((known.manual == known.auto).mean(), 3)))
    for t, f in FLAG.items():
        g = m[m.manual == t]
        rows.append(dict(metric=f"flag recall: {t} (n={len(g)})", value=round(g[f].mean(), 3) if len(g) else None))
    ev = m.groupby("type_evidence").apply(lambda g: (g.manual == g.auto).mean(), include_groups=False)
    for k, v in ev.items():
        rows.append(dict(metric=f"accuracy where evidence = {k} (n={int((m.type_evidence == k).sum())})", value=round(v, 3)))
    res = pd.DataFrame(rows)
    res.to_csv(TAB / "type_classifier_accuracy.csv", index=False, encoding="utf-8-sig")
    conf = pd.crosstab(m.manual, m.auto, rownames=["manual"], colnames=["automatic"])
    conf.to_csv(TAB / "type_confusion.csv", encoding="utf-8-sig")
    print(res.to_string(index=False))
    print("\n", conf.to_string())


if __name__ == "__main__":
    main()
