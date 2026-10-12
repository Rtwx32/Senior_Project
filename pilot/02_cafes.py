"""Step 2 - build the café layer from open data (Overture + Foursquare OS Places).

Outputs
  data/interim/cafes_open.parquet    deduplicated operating cafés (positives + supply KDE)
  data/interim/cafes_closed.parquet  Foursquare cafés with date_closed (validation only)
  outputs/tables/cafe_layer_summary.csv
"""
import re

import geopandas as gpd
import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from scipy.spatial import cKDTree

from config import CRS_LL, CRS_M, INTERIM, RAW, TAB

OV_CATS = {"coffee_shop", "cafe", "tea_room", "coffee_roastery"}
FSQ_CATS = ("Café", "Coffee Shop", "Tea Room", "Cafe, Coffee, and Tea House", "Coffee Roaster")
FRESH_SINCE = pd.Timestamp("2024-01-01")
NOT_CAFE = re.compile(r"(مطعم|restaurant|بوفيه|بقالة|سوبر ?ماركت|supermarket|hotel|فندق|حلويات|bakery|مخبز)", re.I)


def norm_name(s):
    s = str(s or "").lower()
    s = re.sub(r"[إأآا]", "ا", s)
    s = s.replace("ة", "ه").replace("ى", "ي")
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\b(cafe|café|coffee|كافيه|كافي|كوفي|قهوة|قهوه|مقهى|مقهي|roastery|محمصة|محمصه)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def overture_cafes():
    ov = pd.read_parquet(RAW / "overture_places_jeddah.parquet")
    prim = ov["taxonomy"].apply(lambda t: t.get("primary") if isinstance(t, dict) else None)
    is_cafe = ov["basic_category"].isin(OV_CATS) | prim.isin(OV_CATS)
    d = ov[is_cafe & (ov["confidence"] >= 0.5)].copy()
    d["name"] = d["names"].apply(lambda n: n.get("primary") if isinstance(n, dict) else None)
    d["status"] = np.where(d["operating_status"].eq("permanently_closed"), "closed", "open")
    d["source"] = "overture"
    d["created"] = pd.NaT
    return d[["id", "name", "lon", "lat", "status", "source", "created", "confidence"]]


def fsq_cafes():
    f = pd.read_parquet(RAW / "fsq_places_jeddah.parquet")
    labels = f["fsq_category_labels"].apply(lambda xs: list(xs) if xs is not None else [])
    is_cafe = labels.apply(lambda xs: any(x.split(" > ")[-1] in FSQ_CATS for x in xs))
    d = f[is_cafe].copy()
    d = d.rename(columns={"fsq_place_id": "id", "longitude": "lon", "latitude": "lat"})
    d["date_closed"] = pd.to_datetime(d["date_closed"], errors="coerce")
    d["date_refreshed"] = pd.to_datetime(d["date_refreshed"], errors="coerce")
    d["created"] = pd.to_datetime(d["date_created"], errors="coerce")
    d["status"] = np.select(
        [d["date_closed"].notna(), d["date_refreshed"] >= FRESH_SINCE], ["closed", "open"], "stale")
    d["source"] = "fsq"
    d["confidence"] = np.nan
    return d[["id", "name", "lon", "lat", "status", "source", "created", "confidence", "date_closed"]]


def dedupe(df, r_same=12.0, r_name=40.0, min_ratio=70):
    """Greedy spatial-name clustering: points within r_same metres are merged;
    points within r_name metres are merged when their normalised names match."""
    g = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs=CRS_LL).to_crs(CRS_M)
    xy = np.c_[g.geometry.x, g.geometry.y]
    names = df["name"].map(norm_name).values
    parent = np.arange(len(df))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    tree = cKDTree(xy)
    for i, j in tree.query_pairs(r_name):
        d = np.hypot(*(xy[i] - xy[j]))
        same = d <= r_same or (names[i] and names[j] and fuzz.token_set_ratio(names[i], names[j]) >= min_ratio)
        if same:
            parent[find(i)] = find(j)
    df = df.copy()
    df["cluster"] = [find(i) for i in range(len(df))]
    df["x"], df["y"] = xy[:, 0], xy[:, 1]
    agg = (df.sort_values("source")  # prefer 'fsq' row for dates, then overture
             .groupby("cluster")
             .agg(name=("name", "first"), x=("x", "mean"), y=("y", "mean"),
                  lon=("lon", "mean"), lat=("lat", "mean"),
                  sources=("source", lambda s: "+".join(sorted(set(s)))),
                  created=("created", "min"), n_records=("id", "size")))
    return agg.reset_index(drop=True)


def main():
    ov, fs = overture_cafes(), fsq_cafes()
    rows = []
    for nm, d in [("overture", ov), ("fsq", fs)]:
        rows += [{"source": nm, "status": k, "n": v} for k, v in d["status"].value_counts().items()]

    open_raw = pd.concat([ov[ov.status == "open"], fs[fs.status == "open"]], ignore_index=True)
    open_raw = open_raw[~open_raw["name"].fillna("").str.contains(NOT_CAFE)]
    cafes = dedupe(open_raw)
    cafes.to_parquet(INTERIM / "cafes_open.parquet")

    closed = pd.concat([fs[fs.status == "closed"], ov[ov.status == "closed"]], ignore_index=True)
    closed = dedupe(closed)
    # drop "closed" points that coincide with a still-open café (relocations/duplicates)
    t = cKDTree(np.c_[cafes.x, cafes.y])
    dist, _ = t.query(np.c_[closed.x, closed.y])
    closed = closed[dist > 25].reset_index(drop=True)
    closed.to_parquet(INTERIM / "cafes_closed.parquet")

    rows += [{"source": "merged", "status": "open (deduplicated)", "n": len(cafes)},
             {"source": "merged", "status": "closed (validation set)", "n": len(closed)}]
    summ = pd.DataFrame(rows)
    summ.to_csv(TAB / "cafe_layer_summary.csv", index=False)
    print(summ.to_string(index=False))
    print("\nsource mix of merged open cafés:\n", cafes["sources"].value_counts().to_string())
    print("created year (FSQ) of open cafés:\n", cafes["created"].dt.year.value_counts().sort_index().to_string())


if __name__ == "__main__":
    main()
