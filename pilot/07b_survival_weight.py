"""Step 7b - estimate the saturation weight w in  O = z(P) − w·z(log KDE)  from Jeddah closures.

Logistic model on café locations:  logit Pr(closed) = α + β_P·z(P) + β_K·z(log(1+KDE))
with cluster-robust (spatial block) standard errors. If β_P < 0 and β_K > 0, the
Zhao (2025) form is supported and the data-driven weight is  ŵ = β_K / (−β_P).
Also: paired spatial-block bootstrap of AUC(model) − AUC(café-density baseline).
"""
import importlib
import json

import h3
import numpy as np
import pandas as pd
import statsmodels.api as sm
from sklearn.metrics import roc_auc_score

from config import CAFES, CLOSED, H3_RES, PROCESSED, SEED, TAB

val = importlib.import_module("07_validation")


def main():
    d = pd.read_parquet(PROCESSED / "opportunity.parquet")
    idx = pd.Series(np.arange(len(d)), index=d.h3)
    c = pd.read_parquet(CAFES)
    cl = pd.read_parquet(CLOSED)

    def rows(df):
        r = idx.reindex([h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(df.lat, df.lon)]).values
        return r[~np.isnan(r)].astype(int)

    ro, rc = rows(c), rows(cl)
    P = d.p_oof_cal.fillna(d.p_cal).values
    logK = np.log1p(d.cafe_kde.values)
    # an open café's own presence is part of KDE; remove it so open and closed are comparable
    K_open = np.log1p(np.maximum(d.cafe_kde.values[ro] - 1.0, 0))
    X = pd.DataFrame({"P": np.r_[P[ro], P[rc]], "logK": np.r_[K_open, logK[rc]]})
    mu, sd = X.mean(), X.std()
    Z = (X - mu) / sd
    yv = np.r_[np.zeros(len(ro)), np.ones(len(rc))]                       # 1 = closed
    groups = np.r_[d.block.values[ro], d.block.values[rc]]
    m = sm.Logit(yv, sm.add_constant(Z)).fit(disp=0, cov_type="cluster",
                                             cov_kwds={"groups": pd.factorize(groups)[0]})
    print(m.summary2().tables[1].round(3))
    bP, bK = m.params["P"], m.params["logK"]
    w_hat = bK / (-bP) if bP < 0 else np.nan
    # bootstrap ŵ by spatial blocks
    rng = np.random.default_rng(SEED)
    ub = np.unique(groups); by = {b: np.where(groups == b)[0] for b in ub}
    ws = []
    for _ in range(500):
        t = np.concatenate([by[b] for b in rng.choice(ub, len(ub), replace=True)])
        try:
            mm = sm.Logit(yv[t], sm.add_constant(Z.iloc[t])).fit(disp=0)
            if mm.params["P"] < 0:
                ws.append(mm.params["logK"] / -mm.params["P"])
        except Exception:
            pass
    res = dict(beta_P=bP, beta_logK=bK, p_P=m.pvalues["P"], p_logK=m.pvalues["logK"], w_hat=w_hat,
               w_ci=[float(np.percentile(ws, 2.5)), float(np.percentile(ws, 97.5))],
               n_open=int(len(ro)), n_closed=int(len(rc)), z_mean=mu.to_dict(), z_sd=sd.to_dict())
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in res.items()})

    # paired bootstrap: suitability model vs neighbouring-café-density baseline (spatial CV OOF)
    train = ((d.candidate | (d.cafe_n > 0)) & ~d.get("label_unknown", pd.Series(False, index=d.index)).fillna(False).astype(bool)).values
    # cells whose only cafés are unverified are left out of training (04_features.label_unknown)
    yy, pm, pb, gb = d.y.values[train], d.p_oof.values[train], d.cafe_kde_excl.values[train], d.block.values[train]
    ub2 = np.unique(gb); by2 = {b: np.where(gb == b)[0] for b in ub2}
    diffs = []
    for _ in range(500):
        t = np.concatenate([by2[b] for b in rng.choice(ub2, len(ub2), replace=True)])
        diffs.append(roc_auc_score(yy[t], pm[t]) - roc_auc_score(yy[t], pb[t]))
    res["auc_gain_vs_density_baseline"] = [float(roc_auc_score(yy, pm) - roc_auc_score(yy, pb)),
                                           float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))]
    print("AUC gain of model over café-density baseline (95% CI):", np.round(res["auc_gain_vs_density_baseline"], 3))
    json.dump(res, open(TAB / "survival_weight.json", "w"), indent=2, default=float)


if __name__ == "__main__":
    main()
