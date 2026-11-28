"""Step 23 - can the main suitability model (05_model.py, variant A, XGBoost) be made more accurate, honestly?

Two attempts, both scored on exactly the same 5 spatial-block folds as 05_model.py:
  tuned     random search over XGBoost hyper-parameters, chosen INSIDE each outer training fold by an inner
            4-fold spatial CV (nested CV), so the outer score is not inflated by the search
  ensemble  average of the rank-scores of the three models already in 05 (XGBoost, random forest, logistic);
            equal weights, nothing tuned, so no nesting is needed
Decision rule fixed before running: a candidate replaces the 05 model only if its spatial AUC gain over the
baseline has a 95% paired spatial-block bootstrap interval above zero.
Output: outputs/tables_v3/model_tuning.csv; if a candidate is adopted, data/processed_v3/xgb_params.json
(05_model.py then uses those parameters for XGBoost).

Run from pilot/:  python 23_model_tuning.py
"""
import importlib
import json
import os

os.environ.setdefault("PIPELINE_VERSION", "v3")

import numpy as np                                       # noqa: E402
import pandas as pd                                      # noqa: E402
from scipy.stats import rankdata                         # noqa: E402
from sklearn.metrics import average_precision_score, roc_auc_score  # noqa: E402
from sklearn.model_selection import GroupKFold           # noqa: E402
from xgboost import XGBClassifier                        # noqa: E402

from config import N_FOLDS, PROCESSED, SEED, TAB         # noqa: E402

m05 = importlib.import_module("05_model")
N_CONFIGS = 24
SPACE = dict(max_depth=[3, 4, 5, 6, 8], learning_rate=[0.02, 0.03, 0.05, 0.1], n_estimators=[300, 600, 1000],
             min_child_weight=[1, 2, 5, 10], subsample=[0.6, 0.8, 1.0], colsample_bytree=[0.5, 0.7, 0.8, 1.0],
             reg_lambda=[0.5, 1.0, 5.0, 10.0], gamma=[0.0, 0.5, 1.0])


def xgb(params, pos_w):
    return XGBClassifier(**params, scale_pos_weight=pos_w, eval_metric="logloss", n_jobs=-1, random_state=SEED,
                         tree_method="hist")


def oof(make, X, y, splits):
    p = np.zeros(len(y))
    for tr, te in splits:
        p[te] = make().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
    return p


def paired_gain(y, a, b, groups, n=1000):
    """AUC(a) - AUC(b) with a paired spatial-block bootstrap 95% interval."""
    rng = np.random.default_rng(SEED)
    ub = np.unique(groups)
    by = {g: np.where(groups == g)[0] for g in ub}
    vals = []
    for _ in range(n):
        t = np.concatenate([by[g] for g in rng.choice(ub, len(ub), replace=True)])
        if y[t].min() != y[t].max():
            vals.append(roc_auc_score(y[t], a[t]) - roc_auc_score(y[t], b[t]))
    return roc_auc_score(y, a) - roc_auc_score(y, b), np.percentile(vals, 2.5), np.percentile(vals, 97.5)


def main():
    d = m05.load()
    train = d[(d.candidate | (d.y == 1)) & ~m05.known_false(d)].reset_index(drop=True)
    y = train["y"].values
    feats = [c for c in d.columns if c not in m05.DROP | {"district", "x", "ym", "candidate", "block"}]
    X = train[feats].values.astype("float64")
    groups = train["block"].values
    pos_w = (y == 0).sum() / (y == 1).sum()
    outer = list(GroupKFold(N_FOLDS).split(X, y, groups))
    rng = np.random.default_rng(SEED)
    configs = [{k: v[rng.integers(len(v))] for k, v in SPACE.items()} for _ in range(N_CONFIGS)]

    base_models = m05.models(pos_w)
    p_base = oof(lambda: base_models["XGBoost"], X, y, outer)
    p_rf = oof(lambda: base_models["RandomForest"], X, y, outer)
    p_lr = oof(lambda: base_models["Logistic"], X, y, outer)
    print(f"baseline XGBoost spatial AUC {roc_auc_score(y, p_base):.4f}", flush=True)

    # nested search
    p_tuned, chosen = np.zeros(len(y)), []
    for k, (tr, te) in enumerate(outer):
        inner = list(GroupKFold(4).split(X[tr], y[tr], groups[tr]))
        scores = []
        for cfg in configs:
            pi = np.zeros(len(tr))
            for itr, ite in inner:
                pi[ite] = xgb(cfg, pos_w).fit(X[tr][itr], y[tr][itr]).predict_proba(X[tr][ite])[:, 1]
            scores.append(roc_auc_score(y[tr], pi))
        best = configs[int(np.argmax(scores))]
        chosen.append(best)
        p_tuned[te] = xgb(best, pos_w).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
        print(f"outer fold {k + 1}: best inner AUC {max(scores):.4f} with {best}", flush=True)

    rank = lambda p: rankdata(p) / len(p)                     # noqa: E731
    p_ens = (rank(p_base) + rank(p_rf) + rank(p_lr)) / 3
    p_ens2 = (rank(p_base) + rank(p_rf)) / 2
    rows = []
    for name, p in [("baseline XGBoost (05)", p_base), ("tuned XGBoost (nested CV)", p_tuned),
                    ("ensemble XGB+RF+Logistic", p_ens), ("ensemble XGB+RF", p_ens2)]:
        g, lo, hi = paired_gain(y, p, p_base, groups)
        rows.append(dict(model=name, spatial_auc=round(roc_auc_score(y, p), 4),
                         pr_auc=round(average_precision_score(y, p), 4), gain_vs_baseline=round(g, 4),
                         gain_ci_low=round(lo, 4), gain_ci_high=round(hi, 4), adopt=bool(lo > 0)))
        print(rows[-1], flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(TAB / "model_tuning.csv", index=False)

    tuned = res[res.model.str.startswith("tuned")].iloc[0]
    if tuned.adopt and tuned.spatial_auc >= res[res.adopt].spatial_auc.max():
        # final parameters: the search on all training cells with the same 5 spatial folds
        scores = [roc_auc_score(y, oof(lambda c=cfg: xgb(c, pos_w), X, y, outer)) for cfg in configs]
        best = configs[int(np.argmax(scores))]
        json.dump({k: (float(v) if isinstance(v, float) else int(v)) for k, v in best.items()},
                  open(PROCESSED / "xgb_params.json", "w"), indent=2)
        print("adopted tuned parameters ->", PROCESSED / "xgb_params.json", best)
    else:
        print("no tuned XGBoost adopted (gain not clearly above zero, or an ensemble is better)")
    print(res.to_string(index=False))


if __name__ == "__main__":
    main()
