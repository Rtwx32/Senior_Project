"""Step 7c - sensitivity of the suitability model to the café source.

Positives rebuilt from Overture-confirmed cafés only (sources 'overture' or 'fsq+overture'),
which removes Foursquare-only records that may be stale. Compares spatial-CV AUC and the
district suitability ranking with the main model (all open cafés).
"""
import importlib
import json

import h3
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score

from config import H3_RES, INTERIM, PROCESSED, TAB

val = importlib.import_module("07_validation")
rec = importlib.import_module("08_recommend")


def main():
    d = pd.read_parquet(PROCESSED / "opportunity.parquet")
    g = pd.read_parquet(PROCESSED / "grid.parquet")[["h3", "lat", "lon"]]
    d = d.merge(g, on="h3", how="left")
    feats = json.load(open(PROCESSED / "feature_list.json"))["features"]
    c = pd.read_parquet(INTERIM / "cafes_open.parquet")
    conf = c[c.sources.str.contains("overture")]
    cells = pd.Series(1, index=[h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(conf.lat, conf.lon)])
    y_alt = d.h3.map(cells.groupby(level=0).sum()).fillna(0).gt(0).astype(int).values

    train = (d.candidate | (d.y == 1)).values
    groups = d.block.values[train]
    p_alt = val.oof(val.clf, d.loc[train, feats].values.astype(float), y_alt[train], groups)
    auc_alt = roc_auc_score(y_alt[train], p_alt)
    # cross-check: main-model OOF scores against the stricter labels, and vice versa
    auc_main_on_alt = roc_auc_score(y_alt[train], d.p_oof.values[train])

    d2 = d.copy()
    d2.loc[train, "p_raw"] = p_alt
    t_main = rec.district_table(d)["suitability"]
    t_alt = rec.district_table(d2)["suitability"]
    common = t_main.index.intersection(t_alt.index)
    rho = spearmanr(t_main[common], t_alt[common]).correlation
    top_main, top_alt = set(t_main.nlargest(10).index), set(t_alt.nlargest(10).index)
    res = dict(confirmed_cafes=int(len(conf)), positive_cells_alt=int(y_alt[train].sum()),
               positive_cells_main=int(d.y.values[train].sum()), spatial_auc_alt=auc_alt,
               main_model_auc_on_alt_labels=auc_main_on_alt, district_rank_spearman=rho,
               top10_overlap=len(top_main & top_alt))
    json.dump(res, open(TAB / "sensitivity_sources.json", "w"), indent=2, default=float)
    print({k: round(v, 3) if isinstance(v, float) else v for k, v in res.items()})


if __name__ == "__main__":
    main()
