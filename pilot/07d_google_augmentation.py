"""Step 7d - what does adding the team's Google Maps café layer change?

Compares three café layers as positives (same features, same spatial-block CV):
  open      : Overture + Foursquare (pilot default)
  google    : the team's Google union (2,352 cafés)
  combined  : open + Google cafés farther than 50 m from any open-data café
Reports spatial AUC, positive cells, district-ranking agreement, and the
temporal back-test with the combined layer (Google cafés carry no dates, so they
count as "existing before 2022" only when the open layer says so).
"""
import importlib
import json

import h3
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from config import H3_RES, INTERIM, PROCESSED, TAB

val = importlib.import_module("07_validation")
rec = importlib.import_module("08_recommend")


def cell_counts(d, lat, lon):
    s = pd.Series(1, index=[h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(lat, lon)])
    return d.h3.map(s.groupby(level=0).sum()).fillna(0).values


def main():
    d = pd.read_parquet(PROCESSED / "opportunity.parquet")
    g = pd.read_parquet(PROCESSED / "grid.parquet")[["h3", "lat", "lon"]]
    d = d.merge(g, on="h3", how="left")
    feats = json.load(open(PROCESSED / "feature_list.json"))["features"]
    o = pd.read_parquet(INTERIM / "cafes_open.parquet")
    gg = pd.read_parquet(INTERIM / "cafes_google_union.parquet")

    # proper metric distance
    import geopandas as gpd
    pg = gpd.GeoSeries(gpd.points_from_xy(gg.lon, gg.lat), crs=4326).to_crs(32637)
    dist, _ = cKDTree(np.c_[o.x, o.y]).query(np.c_[pg.x, pg.y])
    extra = gg[dist > 50]

    layers = {
        "open": cell_counts(d, o.lat, o.lon),
        "google": cell_counts(d, gg.lat, gg.lon),
        "combined": cell_counts(d, o.lat, o.lon) + cell_counts(d, extra.lat, extra.lon),
    }
    train_base = d.candidate.values
    rows, ranks = [], {}
    for name, cnt in layers.items():
        y = (cnt > 0).astype(int)
        train = train_base | (y == 1)
        groups = d.block.values[train]
        p = val.oof(val.clf, d.loc[train, feats].values.astype(float), y[train], groups)
        auc, lo, hi = val.block_boot_auc(y[train], p, groups, n=300)
        d2 = d.copy(); d2["p_raw"] = 0.0; d2.loc[train, "p_raw"] = p
        ranks[name] = rec.district_table(d2)["suitability"]
        rows.append(dict(layer=name, cafes=int(cnt.sum()), positive_cells=int(y.sum()),
                         spatial_auc=auc, ci_low=lo, ci_high=hi))
        print(rows[-1], flush=True)
    res = pd.DataFrame(rows)
    base = ranks["open"]
    for name in ("google", "combined"):
        common = base.index.intersection(ranks[name].index)
        res.loc[res.layer == name, "district_rank_spearman_vs_open"] = spearmanr(base[common], ranks[name][common]).correlation
        res.loc[res.layer == name, "top10_overlap_vs_open"] = len(set(base.nlargest(10).index) & set(ranks[name].nlargest(10).index))
    res.to_csv(TAB / "google_augmentation.csv", index=False)
    print(res.round(3).to_string(index=False))

    # temporal test with the combined layer as the "future" (which cells gained cafés 2022-25)
    pre = d["cafe_n_pre2022"].values
    post = ((layers["combined"] - pre) > 0).astype(int)   # any café not known before 2022
    y_pre = pre.astype(float)
    W, gr = importlib.import_module("06_opportunity").decay_W()
    Wn = W.multiply(1.0 / np.asarray(W.sum(axis=1)).ravel()[:, None]).tocsr()
    S = val.scores_from(d, W, Wn, y_pre, feats, train_base | (y_pre > 0), d.block.values[train_base | (y_pre > 0)])
    m = train_base & (y_pre == 0) & (d["cafe_n_undated"].values == 0)
    trows = []
    for k in ["P", "cafe_density", "pop_tradearea", "O_zhao", "gap"]:
        auc, lo, hi = val.block_boot_auc(post[m], S[k].values[m], d.block.values[m], n=300)
        trows.append(dict(score=k, auc=auc, ci_low=lo, ci_high=hi, positives=int(post[m].sum()), n=int(m.sum())))
    tdf = pd.DataFrame(trows)
    tdf.to_csv(TAB / "validation_temporal_combined.csv", index=False)
    print("\ntemporal (combined layer as future):\n", tdf.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
