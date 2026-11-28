"""Step 25 - do competitors' Google ratings help once the target is clean? (question raised 2026-11-28)

In 05_model.py variant C (A + comp_reviews_ta, comp_rating_ta) scored like variant A (spatial AUC 0.878 vs 0.877).
The competitor features are already built from rated cafés only (04_features.py), but the TARGET y counts every
café of the v3 layer, including 2,566 open-data cafés the Google scan never found (may be closed or renamed) and
216 Google cafés with no review. Hypothesis: those unverified positives hide the value of the ratings.

Test, same protocol as 05 (spatial 4 km block CV, GroupKFold 5, tuned XGBoost from xgb_params.json):
  target "all cafés"            y = cell has any café (as in 05)
  target "rated cafés only"     y = cell has a café with a Google rating; cells whose only cafés are unrated are
                                left out (we do not know if a café is there)
For each target: A (surroundings), B (A + neighbouring café density), C (A + competitor reviews / rating),
C_rating (A + competitor rating only). Gains vs A with a paired spatial-block bootstrap 95% interval.
C counts as helping only if the interval is above 0.
The committed table was made on 2026-11-28 with the full layer, before v3 became rated-only; to repeat it run
02b and 04 with RATED_ONLY=0 first.
Run from pilot/:  python 25_competitor_ratings.py
Output: outputs/tables_v3/competitor_ratings_test.csv
"""
import importlib
import json
import os

os.environ.setdefault("PIPELINE_VERSION", "v3")

import h3                                                 # noqa: E402
import numpy as np                                        # noqa: E402
import pandas as pd                                       # noqa: E402
from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import GroupKFold            # noqa: E402

from config import H3_RES, INTERIM, N_FOLDS, TAB          # noqa: E402

m05 = importlib.import_module("05_model")
m23 = importlib.import_module("23_model_tuning")


def main():
    d = m05.load()
    c = pd.read_parquet(INTERIM / "cafes_typed.parquet")
    rated = c.rating.notna() & c.reviews.fillna(0).gt(0)
    rated_cells = {h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(c.lat[rated], c.lon[rated])}
    d["y_rated"] = d.h3.isin(rated_cells).astype(int)
    feats_A = [f for f in d.columns if f not in m05.DROP | {"district", "x", "ym", "candidate", "block", "y_rated"}]
    sets = {"A_surroundings": feats_A, "B_zhao_style": feats_A + ["cafe_kde_excl"],
            "C_competitors": feats_A + m05.COMP, "C_rating_only": feats_A + ["comp_rating_ta"]}
    tuned = m05.PROCESSED / "xgb_params.json"      # as 05_model.py: tuned parameters when 23 adopted them
    params = json.load(open(tuned)) if tuned.exists() else dict(
        n_estimators=600, learning_rate=0.05, max_depth=6, subsample=0.8, colsample_bytree=0.8,
        min_child_weight=2, reg_lambda=1.0)
    rows = []
    for target in ["all cafés", "rated cafés only"]:
        if target == "all cafés":
            t = d[d.candidate | (d.y == 1)].reset_index(drop=True)
            y = t.y.values
        else:   # drop cells whose only cafés are unrated: unknown whether a café is really there
            t = d[(d.candidate | (d.y == 1)) & ~((d.y == 1) & (d.y_rated == 0))].reset_index(drop=True)
            y = t.y_rated.values
        groups = t.block.values
        splits = list(GroupKFold(N_FOLDS).split(t, y, groups))
        pos_w = (y == 0).sum() / (y == 1).sum()
        p = {k: m23.oof(lambda: m23.xgb(params, pos_w), t[f].values.astype("float64"), y, splits)
             for k, f in sets.items()}
        for k in sets:
            gain, lo, hi = m23.paired_gain(y, p[k], p["A_surroundings"], groups) if k != "A_surroundings" else (0, 0, 0)
            rows.append(dict(target=target, variant=k, cells=len(y), positives=int(y.sum()),
                             spatial_auc=roc_auc_score(y, p[k]), pr_auc=average_precision_score(y, p[k]),
                             gain_vs_A=gain, gain_ci_low=lo, gain_ci_high=hi, helps=bool(lo > 0)))
            print(rows[-1], flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(TAB / "competitor_ratings_test.csv", index=False, encoding="utf-8-sig")
    print(res.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
