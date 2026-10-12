"""Step 7e - does Google review volume add a demand dimension beyond presence?

Uses the team's Google Maps scan (May 2026; 1,249 cafés with rating + review count).
Cell popularity = mean log(1 + reviews) of the cafés in the cell (Karamshuk et al. 2013 use
check-ins the same way). Tests how well surroundings predict it (spatial CV) and how it
relates to suitability P, café density and rating.
Output: outputs/tables/popularity_google.json
"""
import json

import h3
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from sklearn.model_selection import GroupKFold
from xgboost import XGBRegressor

from config import H3_RES, PROCESSED, SEED, TAB

SCAN = r"C:/Users/Admin/Downloads/Jeddah_Super_Scan_20260505_2238.xlsx"


def main():
    s = pd.read_excel(SCAN).rename(columns={"التقييم": "rating", "عدد المراجعات": "reviews",
                                            "Latitude": "lat", "Longitude": "lon"})
    s = s.dropna(subset=["lat", "lon", "reviews"])
    s = s[s.lon.between(39.05, 39.35) & s.lat.between(21.25, 21.85)]
    s["h3"] = [h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(s.lat, s.lon)]
    d = pd.read_parquet(PROCESSED / "opportunity.parquet")
    feats = json.load(open(PROCESSED / "feature_list.json"))["features"]
    cell = s.groupby("h3").agg(log_reviews=("reviews", lambda x: np.log1p(x).mean()),
                               rating=("rating", "mean"), n=("reviews", "size")).reset_index()
    m = cell.merge(d[["h3", "block", "p_raw", "cafe_kde"] + feats], on="h3")
    X, y, g = m[feats].values.astype(float), m.log_reviews.values, m.block.values
    oof = np.zeros(len(y))
    for tr, te in GroupKFold(5).split(X, y, g):
        oof[te] = XGBRegressor(n_estimators=400, learning_rate=0.05, max_depth=5, subsample=0.8,
                               colsample_bytree=0.8, random_state=SEED).fit(X[tr], y[tr]).predict(X[te])
    res = dict(cafes=int(len(s)), cells=int(len(m)),
               spearman_surroundings_oof=spearmanr(oof, y).correlation,
               spearman_P_vs_reviews=spearmanr(m.p_raw, y).correlation,
               spearman_density_vs_reviews=spearmanr(m.cafe_kde, y).correlation,
               spearman_rating_vs_reviews=spearmanr(m.rating, y).correlation,
               spearman_rating_vs_P=spearmanr(m.rating, m.p_raw).correlation)
    json.dump(res, open(TAB / "popularity_google.json", "w"), indent=2, default=float)
    print({k: round(v, 3) if isinstance(v, float) else v for k, v in res.items()})


if __name__ == "__main__":
    main()
