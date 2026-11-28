"""Step 6 - opportunity scoring and district aggregation.

Primary score - supply gap (Zhao, Zong & Wu 2023 density logic; LaLonde's Index of
Retail Saturation; McDonald's "gaps" = high demand, under-served):
    μ̂(c)      = expected number of cafés in cell c given its surroundings
                (XGBoost Poisson, out-of-fold under 4 km spatial-block CV)
    Gap(c)    = Σ_c' w(c,c')·μ̂(c') − Σ_c' w(c,c')·y(c')       (trade-area expected − actual)
    SI(c)     = Σ w·y / Σ w·μ̂                                   (saturation index; <1 = under-served)
Comparison score - Zhao et al. (2025):
    O_zhao(c) = P_cal(c) − KDE_norm(c)
Theory check - Huff (1964) expected captured demand for one new café.

District outputs: absorbable cafés = Σ max(Gap,0) over candidate cells, gap density per km²,
mean SI; special-use districts (airport, port, industrial, government) are excluded.
"""
import json

import h3
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.model_selection import GroupKFold
from xgboost import XGBRegressor

from config import CV_BLOCK_M, GRID, H3_RES, N_FOLDS, PROCESSED, SEED, TAB

EXCLUDE = ("مطار", "ميناء", "صناعي", "صناعية", "حكومي", "عسكري", "المستودعات", "الخمرة")
CELL_KM2 = h3.average_hexagon_area(H3_RES, unit="km^2")


def decay_W():
    import importlib
    feat = importlib.import_module("04_features")
    g = pd.read_parquet(GRID)
    return feat.decay_matrix(g[["x", "y"]].values), g


def poisson_model():
    return XGBRegressor(objective="count:poisson", n_estimators=600, learning_rate=0.05, max_depth=6,
                        subsample=0.8, colsample_bytree=0.8, min_child_weight=2, n_jobs=-1,
                        random_state=SEED, tree_method="hist")


def oof_counts(X, y, groups):
    oof = np.zeros(len(y))
    for tr, te in GroupKFold(N_FOLDS).split(X, y, groups):
        oof[te] = poisson_model().fit(X[tr], y[tr]).predict(X[te])
    return oof


def minmax(v):
    v = np.asarray(v, float)
    return (v - np.nanmin(v)) / (np.nanmax(v) - np.nanmin(v))


def district_table(d, gap_col, si_col):
    c = d[d.candidate & ~d.district.str.contains("|".join(EXCLUDE))]
    t = c.groupby("district").agg(cells=("h3", "size"), pop_ta=("pop_ta", "mean"), cafes=("cafe_n", "sum"),
                                  expected=("mu_oof", "sum"),
                                  absorbable=(gap_col, "sum"),
                                  mean_SI=(si_col, "mean"), mean_p=("p_cal", "mean"))
    t = t[t.cells >= 10]
    t["area_km2"] = t.cells * CELL_KM2
    t["gap_per_km2"] = t.absorbable / t.area_km2
    return t.sort_values("absorbable", ascending=False)


def main():
    W, g = decay_W()
    f = pd.read_parquet(PROCESSED / "features.parquet")
    p = pd.read_parquet(PROCESSED / "predictions.parquet")
    feats = json.load(open(PROCESSED / "feature_list.json"))["features"]
    d = p.merge(f, on="h3", suffixes=("", "_f"))
    assert (d.h3.values == g.h3.values).all()

    train = ((d.candidate | (d.cafe_n > 0)) & ~d.get("label_unknown", pd.Series(False, index=d.index)).fillna(False).astype(bool)).values
    # cells whose only cafés are unverified are left out of training (04_features.label_unknown)
    X, y = d[feats].values.astype(float), d["cafe_n"].values.astype(float)
    mu = np.zeros(len(d))
    mu[train] = oof_counts(X[train], y[train], d.loc[train, "block"].values)
    mu[~train] = poisson_model().fit(X[train], y[train]).predict(X[~train])
    # Poisson deviance explained (D²) of the out-of-fold counts vs a constant-rate null model
    def pdev(yv, m):
        m = np.maximum(m, 1e-9)
        return 2 * np.sum(np.where(yv > 0, yv * np.log(yv / m), 0) - (yv - m))
    yt, mt = y[train], mu[train]
    d2 = 1 - pdev(yt, mt) / pdev(yt, np.full_like(yt, yt.mean()))
    # Rescale so the city total of expected cafés equals the observed total: the model
    # then redistributes the existing supply according to surroundings ("fair share").
    k = y[train].sum() / mu[train].sum()
    mu = mu * k
    d["mu_oof"] = mu
    Wn = W.multiply(1.0 / np.asarray(W.sum(axis=1)).ravel()[:, None]).tocsr()   # weighted averages
    d["exp_ta"], d["obs_ta"] = Wn @ mu, Wn @ y
    d["gap"] = d["exp_ta"] - d["obs_ta"]                                        # cafés per cell
    d["SI"] = (d["obs_ta"] + 0.05) / (d["exp_ta"] + 0.05)
    d["kde_norm"] = minmax(d["cafe_kde"])
    d["O_zhao"] = d["p_cal"] - d["kde_norm"]
    d["H_norm"] = minmax(d["huff_capture"])
    cnt_fit = dict(poisson_D2_oof=float(d2), spearman_cell=spearmanr(mu[train], y[train]).correlation,
                   rescale_factor=float(k), total_observed=float(y[train].sum()))
    print("count model (OOF, spatial CV):", {k: round(v, 3) for k, v in cnt_fit.items()})
    json.dump(cnt_fit, open(TAB / "count_model_fit.json", "w"), indent=2)
    d.to_parquet(PROCESSED / "opportunity.parquet")

    tab = district_table(d, "gap", "SI")
    tab.insert(0, "rank", np.arange(1, len(tab) + 1))
    tab.reset_index().to_csv(TAB / "district_ranking.csv", index=False)
    print(tab.head(15).round(2).to_string())

    # how differently do the candidate scores rank districts?
    c = d[d.candidate & ~d.district.str.contains("|".join(EXCLUDE))]
    agg = c.groupby("district").agg(gap=("gap", "sum"),
                                    O_zhao=("O_zhao", lambda s: s.nlargest(10).mean()),
                                    H=("H_norm", lambda s: s.nlargest(10).mean()),
                                    P=("p_cal", lambda s: s.nlargest(10).mean()))
    agg = agg.loc[tab.index]
    rows = [dict(score=k, spearman_vs_gap=spearmanr(agg.gap, agg[k]).correlation,
                 top10_overlap=len(set(agg.gap.nlargest(10).index) & set(agg[k].nlargest(10).index)))
            for k in ["O_zhao", "H", "P"]]
    st = pd.DataFrame(rows)
    st.to_csv(TAB / "score_agreement.csv", index=False)
    print("\nagreement with gap ranking:\n", st.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
