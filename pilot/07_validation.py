"""Step 7 - external validation of the candidate opportunity scores.

A. Temporal back-test (Zhao, Zong & Wu 2023 logic, made stricter):
   rebuild every score from cafés dated before 2022 only (Foursquare date_created),
   then ask which score best ranks the cells where cafés appeared in 2022-2025.
B. Closure test: are permanently closed cafés (Foursquare date_closed) located where
   the scores say the market is weaker/saturated, compared with operating cafés?
C. Ablation of the suitability classifier (spatial CV).

All AUCs come with 95% confidence intervals from a spatial-block bootstrap.
Outputs: outputs/tables/validation_temporal.csv, validation_closure.csv, ablation.csv
"""
import importlib
import json

import h3
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from xgboost import XGBClassifier, XGBRegressor

from config import CAFES, CLOSED, H3_RES, HUFF_BETA, N_FOLDS, PROCESSED, SEED, TAB, TRADE_RADIUS_M

feat = importlib.import_module("04_features")
RNG = np.random.default_rng(SEED)


def block_boot_auc(y, s, blocks, n=500):
    """AUC with a cluster (spatial-block) bootstrap 95% CI."""
    y, s, blocks = np.asarray(y), np.asarray(s), np.asarray(blocks)
    ub = np.unique(blocks)
    idx_by = {b: np.where(blocks == b)[0] for b in ub}
    vals = []
    for _ in range(n):
        take = np.concatenate([idx_by[b] for b in RNG.choice(ub, len(ub), replace=True)])
        if y[take].min() == y[take].max():
            continue
        vals.append(roc_auc_score(y[take], s[take]))
    return roc_auc_score(y, s), np.percentile(vals, 2.5), np.percentile(vals, 97.5)


def oof(model_fn, X, y, groups):
    out = np.zeros(len(y))
    for tr, te in GroupKFold(N_FOLDS).split(X, y, groups):
        m = model_fn().fit(X[tr], y[tr])
        out[te] = m.predict_proba(X[te])[:, 1] if hasattr(m, "predict_proba") else m.predict(X[te])
    return out


def clf():
    params = dict(n_estimators=600, learning_rate=0.05, max_depth=6, subsample=0.8, colsample_bytree=0.8,
                  min_child_weight=2)
    tuned = PROCESSED / "xgb_params.json"          # same tuned parameters as 05_model.py (23_model_tuning.py)
    if tuned.exists():
        params = json.load(open(tuned))
    return XGBClassifier(**params, eval_metric="logloss", n_jobs=-1, random_state=SEED, tree_method="hist")


def reg():
    return XGBRegressor(objective="count:poisson", n_estimators=600, learning_rate=0.05, max_depth=6, subsample=0.8,
                        colsample_bytree=0.8, min_child_weight=2, n_jobs=-1, random_state=SEED, tree_method="hist")


def huff(xy, pop, cxy, beta=HUFF_BETA, R=TRADE_RADIUS_M):
    S = np.zeros(len(xy))
    for i, nb in enumerate(cKDTree(cxy).query_ball_point(xy, R)):
        if nb:
            S[i] = np.sum(np.maximum(np.hypot(*(cxy[nb] - xy[i]).T), 100.0) ** -beta)
    out = np.zeros(len(xy))
    for c, nb in enumerate(cKDTree(xy).query_ball_point(xy, R)):
        nb = np.asarray(nb)
        dd = np.maximum(np.hypot(*(xy[nb] - xy[c]).T), 100.0) ** -beta
        out[c] = np.sum(pop[nb] * dd / (dd + S[nb]))
    return out


def scores_from(d, W, Wn, y_cnt, feats, train, groups):
    """All candidate scores computed from a given café count vector."""
    X = d[feats].values.astype(float)
    yb = (y_cnt > 0).astype(int)
    p = np.zeros(len(d)); p[train] = oof(clf, X[train], yb[train], groups)
    mu = np.zeros(len(d)); mu[train] = oof(reg, X[train], y_cnt[train].astype(float), groups)
    mu *= y_cnt[train].sum() / mu[train].sum()
    kde = W @ y_cnt
    kde_n = (kde - kde.min()) / (kde.max() - kde.min())
    return pd.DataFrame({"P": p, "gap": Wn @ mu - Wn @ y_cnt,
                         "SI_inv": -((Wn @ y_cnt + 0.05) / (Wn @ mu + 0.05)),
                         "O_zhao": p - kde_n, "cafe_density": kde, "neg_cafe_density": -kde,
                         "pop_tradearea": d["pop_ta"].values})


def main():
    W, g = importlib.import_module("06_opportunity").decay_W()
    Wn = W.multiply(1.0 / np.asarray(W.sum(axis=1)).ravel()[:, None]).tocsr()
    d = pd.read_parquet(PROCESSED / "opportunity.parquet")
    assert (d.h3.values == g.h3.values).all()
    feats = json.load(open(PROCESSED / "feature_list.json"))["features"]
    blocks = d["block"].values
    train = ((d.candidate | (d.cafe_n > 0)) & ~d.get("label_unknown", pd.Series(False, index=d.index)).fillna(False).astype(bool)).values
    # cells whose only cafés are unverified are left out of training (04_features.label_unknown)
    rows = []

    # ---------- A. temporal back-test --------------------------------------------------
    y_pre = d["cafe_n_pre2022"].values.astype(float)
    S = scores_from(d, W, Wn, y_pre, feats, train, blocks[train])
    c = pd.read_parquet(CAFES)
    pre = c[c.created.notna() & (c.created < "2022-01-01")]
    xy = g[["x", "y"]].values
    S["huff"] = huff(xy, g["pop"].values, np.c_[pre.x, pre.y])
    new_any = (d["cafe_n_post2022"].values > 0).astype(int)
    cand = d.candidate.values
    for scope, m in [("all candidate cells", cand),
                     ("cells empty before 2022", cand & (y_pre == 0) & (d["cafe_n_undated"].values == 0))]:
        for k in S.columns:
            auc, lo, hi = block_boot_auc(new_any[m], S[k].values[m], blocks[m])
            rho = spearmanr(S[k].values[m], d["cafe_n_post2022"].values[m]).correlation
            rows.append(dict(test="temporal", scope=scope, score=k, auc=auc, ci_low=lo, ci_high=hi,
                             spearman_new_count=rho, positives=int(new_any[m].sum()), n=int(m.sum())))
    tdf = pd.DataFrame(rows)
    tdf.to_csv(TAB / "validation_temporal.csv", index=False)
    print(tdf.round(3).to_string(index=False))

    # ---------- B. closure test ------------------------------------------------------------
    closed = pd.read_parquet(CLOSED)
    idx = pd.Series(np.arange(len(d)), index=d.h3)

    def cell_rows(df):
        return idx.reindex([h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(df.lat, df.lon)]).values

    oc, cc = cell_rows(c), cell_rows(closed)
    oc, cc = oc[~np.isnan(oc)].astype(int), cc[~np.isnan(cc)].astype(int)
    self_w = np.asarray(Wn.diagonal())
    # out-of-fold P only (the in-sample model has seen these cells' labels -> leakage)
    p_oof = d.p_oof_cal.fillna(d.p_cal).values
    kmin, kmax = d.cafe_kde.min(), d.cafe_kde.max()
    kde_n = (d.cafe_kde.values - kmin) / (kmax - kmin)
    cur = pd.DataFrame({"P": p_oof, "gap": d.gap.values, "SI_inv": -d.SI.values,
                        "O_zhao": p_oof - kde_n, "neg_cafe_density": -d.cafe_kde.values,
                        "huff": d.huff_capture.values, "pop_tradearea": d.pop_ta.values})
    brows = []
    for k in cur.columns:
        so = cur[k].values[oc].copy()
        # remove each open café's own contribution to the observed supply terms
        if k == "gap":
            so = so + self_w[oc]
        elif k == "O_zhao":
            so = so + 1.0 / (kmax - kmin)
        elif k == "neg_cafe_density":
            so = so + 1.0
        sc = cur[k].values[cc]
        yy = np.r_[np.ones(len(so)), np.zeros(len(sc))]          # 1 = still open
        auc, lo, hi = block_boot_auc(yy, np.r_[so, sc], np.r_[blocks[oc], blocks[cc]])
        brows.append(dict(test="closure", score=k, auc_open_vs_closed=auc, ci_low=lo, ci_high=hi,
                          n_open=len(so), n_closed=len(sc)))
    bdf = pd.DataFrame(brows)
    bdf.to_csv(TAB / "validation_closure.csv", index=False)
    print("\n", bdf.round(3).to_string(index=False))

    # ---------- C. ablation of the suitability classifier ------------------------------------
    y = d["y"].values
    groups = blocks[train]
    sets = {"full": feats,
            "no_food_and_drink_POI": [f for f in feats if f != "poi_food_and_drink_ta"],
            "no_POI_at_all": [f for f in feats if not f.startswith("poi_") and f not in
                              ("dist_mall", "dist_hotel", "dist_office", "dist_university", "dist_hospital",
                               "dist_school", "dist_beach_park")],
            "population_roads_buildings_only": ["pop", "pop_ta", "built_frac", "bldg_n", "bldg_area",
                                                "bldg_area_ta", "road_major_m", "road_secondary_m",
                                                "road_local_m", "road_ta", "dist_major_road"]}
    arows = []
    for name, fs in sets.items():
        pp = oof(clf, d.loc[train, fs].values.astype(float), y[train], groups)
        auc, lo, hi = block_boot_auc(y[train], pp, groups, n=300)
        arows.append(dict(feature_set=name, n_features=len(fs), spatial_auc=auc, ci_low=lo, ci_high=hi))
    base = d.loc[train, "cafe_kde_excl"].values
    auc, lo, hi = block_boot_auc(y[train], base, groups, n=300)
    arows.append(dict(feature_set="baseline: neighbouring café density", n_features=1, spatial_auc=auc,
                      ci_low=lo, ci_high=hi))
    adf = pd.DataFrame(arows)
    adf.to_csv(TAB / "ablation.csv", index=False)
    print("\n", adf.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
