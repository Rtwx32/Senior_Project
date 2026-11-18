"""Step 21 - infer café types where Google does not declare them, without misleading anyone.

12_cafe_types.py knows a café's types only when Google lists its services (2,641 cafés) or the name says so; 60% of
the layer is "غير معروف". Here a model learns the four types from the cafés Google describes and predicts them for
the rest. The training labels are Google's own declared attributes, so no manual labelling is needed.

Features (all available for cafés without Google service details):
  location     the café's H3 cell features from the v3 model (distance to roads, universities, malls, offices, sea,
               POI densities, population ...)
  Google       main and secondary categories, opening hours (24 h, opening / closing hour, weekly hours), rating,
               log review count, star-distribution shares             [Google cafés only]
  brand        share of the café's OTHER branches (same normalised name) that have the type, computed inside the
               training folds only                                   [needs at least one known branch]
  name         the keyword rules of 12_cafe_types.py
Two models per type: "google" (all features, for Google cafés) and "location+name" (for open-data-only cafés).

Rules that keep the result honest
  1. Evaluation by spatial-block cross-validation (4 km blocks, as 05_model.py).
  2. The probability threshold is chosen INSIDE each training fold (inner CV) as the lowest threshold whose
     precision is >= MIN_PRECISION, then applied to the held-out fold; the precision and recall reported are those
     held-out results. A type/model whose held-out precision is below MIN_PRECISION is not inferred at all.
  3. Inferred types are stored apart from declared ones (columns inf_*, types_inferred) and shown as
     "<type> (متوقع)". Declared types are never overwritten.
  4. Inferred types are NOT used to train or test the per-type suitability models (12_cafe_types.py): those models
     use location features too, and training them on location-inferred labels would be circular.
  5. Inference is applied only to Google cafés, the population the precision was measured on. The location+name
     model is evaluated and reported for open-data-only cafés but not applied (they differ: some are stale).
Result (Nov 2026): only seating/family reaches the precision bar (0.81, recall 0.22); drive-through, quick and
study do not (AUC 0.70-0.77), so they are not inferred. Raising coverage needs Google's service details for the
remaining cafés (a detail scrape), not a model.
  Caveat: Google lists few services for many cafés, so a missing attribute is not proof the café lacks it; some
  "false positives" in the evaluation are real but undeclared, i.e. the reported precision is conservative.

Run from pilot/ after 12_cafe_types.py:  python 21_type_inference.py
Outputs: data/interim/cafes_typed.parquet (adds inf_* columns), outputs/tables_v3/type_inference.csv,
         district_type_mix.csv (declared and inferred counts)
"""
import json
import os
import re

os.environ["PIPELINE_VERSION"] = "v3"

import h3                                                     # noqa: E402
import numpy as np                                            # noqa: E402
import pandas as pd                                           # noqa: E402
from sklearn.metrics import precision_score, recall_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import GroupKFold                # noqa: E402
from xgboost import XGBClassifier                             # noqa: E402

from config import H3_RES, INTERIM, PROCESSED, RAW, SEED, TAB  # noqa: E402
from names import norm_name                                   # noqa: E402

TYPES = {"drive": "درايف ثرو", "quick": "سريع/تيك أواي", "study": "مذاكرة/عمل", "seating": "جلسات/عائلي"}
MIN_PRECISION = 0.80
TOP_CATS = 25
TIME = re.compile(r"(\d{1,2})(?::(\d\d))?\s*([صم])")
NAME = __import__("importlib").import_module("12_cafe_types").NAME


def parse_hours(oh):
    """Opening hours list -> (is_24h, median open hour, median close hour (+24 after midnight), weekly hours)."""
    if not oh:
        return [np.nan] * 4
    opens, closes, total, any24 = [], [], 0.0, 0
    for d in oh:
        h = str(d.get("hours", ""))
        if "24" in h:
            any24 = 1; opens.append(0); closes.append(24); total += 24
            continue
        t = TIME.findall(h)
        if len(t) < 2:
            continue
        conv = lambda x: (int(x[0]) % 12 + (12 if x[2] == "م" else 0)) + (int(x[1]) / 60 if x[1] else 0)  # noqa: E731
        o, c = conv(t[0]), conv(t[-1])
        if c <= o:
            c += 24
        opens.append(o); closes.append(c); total += c - o
    if not opens:
        return [any24, np.nan, np.nan, 0.0]
    return [any24, float(np.median(opens)), float(np.median(closes)), total]


def google_features():
    """Latest record per place: categories, hours, rating, reviews, star shares."""
    recs = {}
    for f in sorted((RAW / "google_t0").glob("*/*.json")):
        for x in json.load(open(f, encoding="utf-8")):
            if x.get("placeId"):
                recs[x["placeId"]] = x
    rows = []
    for pid, x in recs.items():
        dist = x.get("reviewsDistribution") or {}
        n = sum(dist.values()) or np.nan
        rows.append(dict(place_id=pid, g_cats=[c for c in (x.get("categories") or []) if isinstance(c, str)],
                         g_main=x.get("categoryName") or "",
                         **dict(zip(["h_24", "h_open", "h_close", "h_week"], parse_hours(x.get("openingHours")))),
                         g_rating=x.get("totalScore"), g_logrev=np.log1p(x.get("reviewsCount") or 0),
                         **{f"g_star{i}": dist.get(k, np.nan) / n for i, k in
                            enumerate(["oneStar", "twoStar", "threeStar", "fourStar", "fiveStar"], 1)}))
    return pd.DataFrame(rows).set_index("place_id")


def build():
    c = pd.read_parquet(INTERIM / "cafes_typed.parquet").reset_index(drop=True)
    opp = pd.read_parquet(PROCESSED / "opportunity.parquet").set_index("h3")
    loc_feats = json.load(open(PROCESSED / "feature_list.json"))["features"]
    c["h3"] = [h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(c.lat, c.lon)]
    X = c[["h3"]].join(opp[loc_feats + ["block"]], on="h3").drop(columns="h3")
    g = google_features()
    c = c.join(g, on="place_id")
    top = pd.Series([k for cats in c.g_cats.dropna() for k in cats]).value_counts().head(TOP_CATS).index
    for k in top:
        X[f"cat_{k}"] = c.g_cats.map(lambda v, k=k: float(k in v) if isinstance(v, list) else np.nan)
    for col in ["h_24", "h_open", "h_close", "h_week", "g_rating", "g_logrev"] + [f"g_star{i}" for i in range(1, 6)]:
        X[col] = c[col].astype(float)
    for k, pat in NAME.items():
        X[f"name_{k}"] = c.name.fillna("").str.contains(pat).astype(float)
    c["brand"] = c.name.map(norm_name)
    known = c.type_evidence.eq("google_details").values          # labels are Google's declared attributes
    is_google = c.place_id.notna().values
    google_cols = [x for x in X.columns if x.startswith(("cat_", "h_", "g_"))]
    return c, X, known, is_google, google_cols


def brand_share(brand, y, train_mask):
    """For every café: share of OTHER training cafés of the same brand with the type (NaN if none)."""
    b = pd.DataFrame({"brand": brand, "y": np.where(train_mask, y, np.nan)})
    s, n = b.groupby("brand").y.transform("sum"), b.groupby("brand").y.transform("count")
    own = np.where(train_mask, y, 0.0)
    cnt = n - train_mask.astype(int)
    return np.where(cnt > 0, (s - own) / cnt.replace(0, np.nan), np.nan)


def model():
    return XGBClassifier(n_estimators=300, learning_rate=0.05, max_depth=4, subsample=0.8, colsample_bytree=0.8,
                         min_child_weight=3, eval_metric="logloss", n_jobs=-1, random_state=SEED, tree_method="hist")


def threshold_for(y, p):
    """Lowest threshold with precision >= MIN_PRECISION on (y, p); None when no threshold reaches it."""
    for t in np.unique(np.round(p, 3)):
        sel = p >= t
        if sel.sum() >= 5 and y[sel].mean() >= MIN_PRECISION:
            return float(t)
    return None


def fit_predict(Xtr, ytr, Xte):
    m = model().fit(Xtr, ytr)
    return m.predict_proba(Xte)[:, 1]


def evaluate(X, y, groups, brand, cols):
    """Nested spatial CV: threshold chosen on inner folds, precision / recall measured on the outer fold."""
    pred = np.zeros(len(y), bool); prob = np.zeros(len(y)); used = []
    for tr, te in GroupKFold(5).split(X, y, groups):
        Xo = X.iloc[:, :].copy()
        Xo["brand_share"] = brand_share(brand, y, np.isin(np.arange(len(y)), tr))
        inner = np.zeros(len(tr))
        for itr, ite in GroupKFold(4).split(tr, y[tr], groups[tr]):
            Xi = X.copy()
            Xi["brand_share"] = brand_share(brand, y, np.isin(np.arange(len(y)), tr[itr]))
            inner[ite] = fit_predict(Xi.iloc[tr[itr]][cols + ["brand_share"]], y[tr[itr]],
                                     Xi.iloc[tr[ite]][cols + ["brand_share"]])
        t = threshold_for(y[tr], inner)
        prob[te] = fit_predict(Xo.iloc[tr][cols + ["brand_share"]], y[tr], Xo.iloc[te][cols + ["brand_share"]])
        if t is not None:
            pred[te] = prob[te] >= t
        used.append(t)
    return prob, pred, used


def main():
    c, X, known, is_google, google_cols = build()
    loc_cols = [x for x in X.columns if x not in google_cols and x != "block"]
    groups = X.block.astype(str).fillna("none").values
    rows = []
    for k, label in TYPES.items():
        y_all = c[f"t_{k}"].astype(float).values
        for scope, cols, apply_mask in [("google", loc_cols + google_cols, is_google & ~known),
                                        ("location+name", loc_cols, ~is_google & c.type_evidence.eq("none").values)]:
            tr_mask = known.copy()
            Xk, yk, gk = X[tr_mask].reset_index(drop=True), y_all[tr_mask], groups[tr_mask]
            bk = c.brand[tr_mask].reset_index(drop=True)
            prob, pred, used = evaluate(Xk, yk, gk, bk, cols)
            prec = precision_score(yk, pred, zero_division=0) if pred.any() else np.nan
            rec = recall_score(yk, pred, zero_division=0)
            meets = bool(pred.any() and prec >= MIN_PRECISION)
            # rule 5: the precision was measured on Google cafés; open-data-only cafés are a different population
            # (some are stale or closed), so the location+name model is reported but never applied
            ok = meets and scope == "google"
            row = dict(type=label, model=scope, train_cafes=int(tr_mask.sum()), positives=int(yk.sum()),
                       cv_auc=round(roc_auc_score(yk, prob), 3), cv_precision=round(prec, 3) if pred.any() else None,
                       cv_recall=round(rec, 3), folds_with_threshold=sum(t is not None for t in used),
                       meets_precision=meets, inferred=ok, cafes_to_infer=int(apply_mask.sum()) if ok else 0,
                       note="" if scope == "google" else "not applied: measured on Google cafés, different population")
            # final model on all labelled cafés, threshold from the pooled out-of-fold probabilities
            col = f"inf_{k}" if scope == "google" else f"inf_{k}_loc"
            c[col] = False
            if ok:
                t = threshold_for(yk, prob)
                Xf = X.copy(); Xf["brand_share"] = brand_share(c.brand, y_all, tr_mask)
                m = model().fit(Xf[tr_mask][cols + ["brand_share"]], yk)
                p = m.predict_proba(Xf[apply_mask][cols + ["brand_share"]])[:, 1]
                c.loc[apply_mask, col] = p >= t
                row.update(threshold=t, cafes_inferred=int((p >= t).sum()))
            rows.append(row)
            print(row, flush=True)
        c[f"inf_{k}"] = c[f"inf_{k}"] | c[f"inf_{k}_loc"]
        c = c.drop(columns=f"inf_{k}_loc")

    inf = pd.DataFrame({label: c[f"inf_{k}"] for k, label in TYPES.items()})
    c["types_inferred"] = inf.apply(lambda r: " + ".join(f"{t} (متوقع)" for t, v in r.items() if v), axis=1)
    keep = [x for x in c.columns if not x.startswith(("g_", "h_")) and x not in ("brand", "h3")]
    c[keep].to_parquet(INTERIM / "cafes_typed.parquet")
    res = pd.DataFrame(rows)
    res.to_csv(TAB / "type_inference.csv", index=False, encoding="utf-8-sig")

    mix = c.groupby("district").agg(cafes=("name", "size"),
                                    cafes_with_type_info=("type_evidence", lambda s: (s != "none").sum()),
                                    **{label: (f"t_{k}", "sum") for k, label in TYPES.items()},
                                    **{f"{label} (متوقع)": (f"inf_{k}", "sum") for k, label in TYPES.items()})
    mix.reset_index().to_csv(TAB / "district_type_mix.csv", index=False, encoding="utf-8-sig")
    print(res.to_string(index=False))
    print("cafés with at least one inferred type:", int(inf.any(axis=1).sum()))


if __name__ == "__main__":
    main()
