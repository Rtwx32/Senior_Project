"""Step 5 - suitability models + honest evaluation.

Target: y = 1 if an H3 cell contains at least one operating café.
Variant A (recommended): surroundings only (demand/context), no café-derived inputs.
Variant B (Zhao-style):  A + neighbouring café density (cafe_kde_excl).

Evaluation: random 5-fold CV vs spatial block CV (4 km blocks, GroupKFold) and a
replication of Zhao et al. (2025)'s protocol (1:1 random negatives, 70/30 random split).
Outputs: outputs/tables/model_comparison.csv, data/processed/predictions.parquet,
         outputs/figures/shap_summary.png, outputs/tables/shap_importance.csv
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold, StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from xgboost import XGBClassifier

from config import CV_BLOCK_M, FIG, GRID, N_FOLDS, PROCESSED, SEED, TAB

COMP = ["comp_reviews_ta", "comp_rating_ta"]      # competitor reviews/rating (v2 layer only)
DROP = {"h3", "y", "cafe_n", "cafe_kde", "cafe_kde_excl", "cafe_n_pre2022", "cafe_n_post2022",
        "cafe_n_undated", "huff_capture", "cafe_n_unverified", "label_unknown", *COMP}


def load():
    g = pd.read_parquet(GRID)
    f = pd.read_parquet(PROCESSED / "features.parquet")
    d = g[["h3", "district", "x", "y", "candidate"]].merge(f, on="h3", suffixes=("_m", ""))
    d = d.rename(columns={"y_m": "ym"}) if "y_m" in d else d
    d["block"] = (np.floor(d["x"] / CV_BLOCK_M).astype(int).astype(str) + "_" +
                  np.floor(d["ym"] / CV_BLOCK_M).astype(int).astype(str))
    return d


def known_false(d):
    """Cells left out of training: their only cafés are unverified (04_features.label_unknown)."""
    return d["label_unknown"].fillna(False).astype(bool) if "label_unknown" in d else pd.Series(False, index=d.index)


def models(pos_weight):
    logit = make_pipeline(FunctionTransformer(lambda X: np.sign(X) * np.log1p(np.abs(X))),
                          StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced"))
    rf = RandomForestClassifier(n_estimators=500, min_samples_leaf=2, n_jobs=-1,
                                class_weight="balanced_subsample", random_state=SEED)
    params = dict(n_estimators=600, learning_rate=0.05, max_depth=6, subsample=0.8,
                  colsample_bytree=0.8, min_child_weight=2, reg_lambda=1.0)
    tuned = PROCESSED / "xgb_params.json"          # written by 23_model_tuning.py only when tuning clearly helps
    if tuned.exists():
        params = json.load(open(tuned))
    xgb = XGBClassifier(**params, scale_pos_weight=pos_weight, eval_metric="logloss", n_jobs=-1,
                        random_state=SEED, tree_method="hist")
    return {"Logistic": logit, "RandomForest": rf, "XGBoost": xgb}


def cv_oof(model, X, y, splits):
    oof = np.zeros(len(y))
    for tr, te in splits:
        m = model.fit(X[tr], y[tr])
        oof[te] = m.predict_proba(X[te])[:, 1]
    return oof


def metrics(y, p):
    is_prob = p.min() >= 0 and p.max() <= 1
    return dict(roc_auc=roc_auc_score(y, p), pr_auc=average_precision_score(y, p),
                brier=brier_score_loss(y, p) if is_prob else np.nan, base_rate=y.mean())


def main():
    d = load()
    train = d[(d.candidate | (d.y == 1)) & ~known_false(d)].reset_index(drop=True)
    y = train["y"].values
    feats_A = [c for c in d.columns if c not in DROP | {"district", "x", "ym", "candidate", "block"}]
    feats_B = feats_A + ["cafe_kde_excl"]
    variants = [("A_surroundings", feats_A), ("B_zhao_style", feats_B)]
    if all(c in d for c in COMP):                  # C: A + competitor reviews/rating around the cell
        variants.append(("C_competitors", feats_A + COMP))
    pos_w = (y == 0).sum() / (y == 1).sum()
    print(f"training cells={len(train):,} positives={y.sum():,} ({y.mean():.1%}); features A={len(feats_A)}")

    rand = list(StratifiedKFold(N_FOLDS, shuffle=True, random_state=SEED).split(train, y))
    spat = list(GroupKFold(N_FOLDS).split(train, y, groups=train["block"]))
    rows, oofs = [], {}
    for vname, feats in variants:
        X = train[feats].values.astype("float64")
        for mname, model in models(pos_w).items():
            for cvname, splits in [("random", rand), ("spatial_4km", spat)]:
                p = cv_oof(model, X, y, splits)
                oofs[(vname, mname, cvname)] = p
                rows.append(dict(variant=vname, model=mname, cv=cvname, **metrics(y, p)))
                print(rows[-1])
    # naive baselines (no learning)
    for bname, col in [("baseline_pop_tradearea", "pop_ta"), ("baseline_poi_density", "poi_all_ta"),
                       ("baseline_cafe_density", "cafe_kde_excl")]:
        rows.append(dict(variant="baseline", model=bname, cv="none", **metrics(y, train[col].values)))
    res = pd.DataFrame(rows)
    res.to_csv(TAB / "model_comparison.csv", index=False)
    print(res.round(3).to_string(index=False))

    # --- Zhao et al. (2025) protocol replication: 1:1 random negatives, 70/30 random split, RF
    rng = np.random.default_rng(SEED)
    pos, neg = train[train.y == 1], train[train.y == 0]
    n_bal = min(len(pos), len(neg))          # coarse grids (res 8) can have more positive than negative cells
    if n_bal < len(pos):
        pos = pos.sample(n_bal, random_state=SEED)
    neg = neg.sample(n_bal, random_state=SEED)
    bal = pd.concat([pos, neg])
    zres = {}
    for vname, feats in [("A_surroundings", feats_A), ("B_zhao_style", feats_B)]:
        Xtr, Xte, ytr, yte = train_test_split(bal[feats].values, bal.y.values, test_size=0.3,
                                              random_state=SEED, stratify=bal.y.values)
        rf = models(1.0)["RandomForest"].fit(Xtr, ytr)
        pr = rf.predict_proba(Xte)[:, 1]
        zres[vname] = dict(accuracy=accuracy_score(yte, pr > 0.5), roc_auc=roc_auc_score(yte, pr),
                           train_accuracy=accuracy_score(ytr, rf.predict(Xtr)))
    json.dump(zres, open(TAB / "zhao_protocol_replication.json", "w"), indent=2)
    print("Zhao-protocol replication:", zres)

    # --- final model (variant A, XGBoost) on all training cells; predict every cell
    best = models(pos_w)["XGBoost"].fit(train[feats_A].values, y)
    oof_A = oofs[("A_surroundings", "XGBoost", "spatial_4km")]
    iso = IsotonicRegression(out_of_bounds="clip").fit(oof_A, y)
    d["p_raw"] = best.predict_proba(d[feats_A].values)[:, 1]
    d["p_cal"] = iso.predict(d["p_raw"].values)
    oof_map = pd.Series(oof_A, index=train.h3)
    d["p_oof"] = d.h3.map(oof_map)
    d["p_oof_cal"] = np.where(d.p_oof.notna(), iso.predict(d.p_oof.fillna(0).values), np.nan)
    d[["h3", "district", "x", "ym", "candidate", "y", "p_raw", "p_cal", "p_oof", "p_oof_cal", "block"]] \
        .rename(columns={"ym": "y_m"}).to_parquet(PROCESSED / "predictions.parquet")

    # --- SHAP (TreeSHAP; Lundberg et al. 2020)
    sample = train.sample(min(4000, len(train)), random_state=SEED)
    expl = shap.TreeExplainer(best)
    sv = expl.shap_values(sample[feats_A].values)
    imp = pd.DataFrame({"feature": feats_A, "mean_abs_shap": np.abs(sv).mean(0)}) \
        .sort_values("mean_abs_shap", ascending=False)
    imp.to_csv(TAB / "shap_importance.csv", index=False)
    print(imp.head(15).to_string(index=False))
    plt.figure()
    shap.summary_plot(sv, sample[feats_A], show=False, max_display=15)
    plt.tight_layout(); plt.savefig(FIG / "shap_summary.png", dpi=150); plt.close()
    best.save_model(PROCESSED / "xgb_variantA.json")
    json.dump({"features": feats_A}, open(PROCESSED / "feature_list.json", "w"))


if __name__ == "__main__":
    main()
