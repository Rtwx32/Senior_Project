"""Step 4 - feature engineering on the H3 grid.

Every feature describes the surroundings of a cell, never the cafés inside it
(except the explicitly-labelled supply variables used by the Zhao-style variant).

Trade-area features use a Gaussian distance-decay kernel (σ = 1 km, truncated
at 3 km) on cell centroids, following the trade-area/decay logic of Huff (1964)
and McDonald's site-selection practice (Schuepfer & Wilkins, 2024).
Output: data/processed/features.parquet
"""
import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import shapely
from scipy import sparse
from scipy.spatial import cKDTree
from shapely import wkb

from config import (CAFES, CRS_LL, CRS_M, GRID, H3_RES, HUFF_BETA, INTERIM, PROCESSED, RATED_ONLY, RAW,
                    TRADE_RADIUS_M, TRADE_SIGMA_M)

POI_GROUPS = ["food_and_drink", "shopping", "services_and_business", "travel_and_transportation",
              "health_care", "education", "lodging", "cultural_and_historic", "lifestyle_services",
              "sports_and_recreation", "community_and_government", "arts_and_entertainment"]
CAFE_CATS = {"coffee_shop", "cafe", "tea_room", "coffee_roastery"}
MAJOR = {"motorway", "trunk", "primary"}
SECONDARY = {"secondary", "tertiary"}
LOCAL = {"residential", "unclassified", "living_street", "service", "unknown"}


def to_xy(lon, lat):
    p = gpd.GeoSeries(gpd.points_from_xy(lon, lat), crs=CRS_LL).to_crs(CRS_M)
    return np.c_[p.x.values, p.y.values]


def cells_of(lat, lon):
    return np.array([h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(lat, lon)])


def decay_matrix(xy, sigma=TRADE_SIGMA_M, radius=TRADE_RADIUS_M, keep_diag=True):
    tree = cKDTree(xy)
    pairs = tree.query_pairs(radius, output_type="ndarray")
    d = np.hypot(*(xy[pairs[:, 0]] - xy[pairs[:, 1]]).T)
    w = np.exp(-(d ** 2) / (2 * sigma ** 2))
    n = len(xy)
    rows = np.r_[pairs[:, 0], pairs[:, 1]]
    cols = np.r_[pairs[:, 1], pairs[:, 0]]
    vals = np.r_[w, w]
    if keep_diag:
        rows, cols, vals = np.r_[rows, np.arange(n)], np.r_[cols, np.arange(n)], np.r_[vals, np.ones(n)]
    return sparse.csr_matrix((vals, (rows, cols)), shape=(n, n))


def count_per_cell(grid_idx, cells):
    s = pd.Series(1, index=cells).groupby(level=0).sum()
    return grid_idx.map(s).fillna(0).values


def nearest_dist(xy_grid, xy_pts):
    if len(xy_pts) == 0:
        return np.full(len(xy_grid), np.nan)
    return cKDTree(xy_pts).query(xy_grid)[0]


def main():
    g = pd.read_parquet(GRID)
    idx = pd.Index(g.h3)
    xy = g[["x", "y"]].values
    W = decay_matrix(xy)
    W0 = decay_matrix(xy, keep_diag=False)
    F = pd.DataFrame({"h3": g.h3})

    # --- population & built form -------------------------------------------------
    F["pop"] = g["pop"].values
    F["pop_ta"] = W @ g["pop"].values
    F["built_frac"] = g["built_frac"].values
    F["water_ta"] = W @ g["water_frac"].values
    F["elev_m"] = g["elev_m"].fillna(g["elev_m"].median()).values

    b = pd.read_parquet(RAW / "overture_buildings_jeddah.parquet", columns=["lon", "lat", "area_m2"])
    bc = cells_of(b.lat.values, b.lon.values)
    F["bldg_n"] = count_per_cell(idx, bc)
    F["bldg_area"] = idx.map(pd.Series(b.area_m2.values, index=bc).groupby(level=0).sum()).fillna(0).values
    F["bldg_area_ta"] = W @ F["bldg_area"].values

    # --- roads ----------------------------------------------------------------------
    r = pd.read_parquet(RAW / "overture_roads_jeddah.parquet")
    geoms = gpd.GeoSeries(r.wkb.apply(lambda x: wkb.loads(bytes(x))), crs=CRS_LL).to_crs(CRS_M)
    dens = shapely.segmentize(geoms.values, 25.0)           # vertices every <=25 m
    for grp, classes in [("major", MAJOR), ("secondary", SECONDARY), ("local", LOCAL)]:
        sel = r["class"].fillna("unknown").isin(classes).values
        coords = shapely.get_coordinates(dens[sel])
        if len(coords) == 0:
            F[f"road_{grp}_m"] = 0.0
            continue
        ll = gpd.GeoSeries(gpd.points_from_xy(coords[:, 0], coords[:, 1]), crs=CRS_M).to_crs(CRS_LL)
        rc = cells_of(ll.y.values, ll.x.values)
        F[f"road_{grp}_m"] = count_per_cell(idx, rc) * 25.0
        if grp == "major":
            F["dist_major_road"] = nearest_dist(xy, coords)
    F["road_ta"] = W @ (F["road_major_m"] + F["road_secondary_m"] + F["road_local_m"]).values

    # --- POIs (Overture, cafés excluded) ----------------------------------------------
    ov = pd.read_parquet(RAW / "overture_places_jeddah.parquet")
    ov = ov[ov.confidence >= 0.5]
    prim = ov["taxonomy"].apply(lambda t: t.get("primary") if isinstance(t, dict) else None)
    l1 = ov["taxonomy"].apply(lambda t: list(t.get("hierarchy"))[0]
                              if isinstance(t, dict) and t.get("hierarchy") is not None and len(t.get("hierarchy")) else None)
    is_cafe = ov["basic_category"].isin(CAFE_CATS) | prim.isin(CAFE_CATS)
    ov = ov.assign(l1=l1, prim=prim)[~is_cafe]
    pc = cells_of(ov.lat.values, ov.lon.values)
    for grp in POI_GROUPS:
        m = (ov.l1 == grp).values
        F[f"poi_{grp}_ta"] = W @ count_per_cell(idx, pc[m])
    F["poi_all_ta"] = W @ count_per_cell(idx, pc)
    pxy = to_xy(ov.lon.values, ov.lat.values)
    for name, cats in [("mall", {"shopping_mall"}), ("university", {"college_university"}),
                       ("hospital", {"hospital"}), ("hotel", {"hotel"}), ("school", {"school"}),
                       ("office", {"corporate_or_business_office"}), ("beach_park", {"beach", "park"})]:
        m = (ov.basic_category.isin(cats) | ov.prim.isin(cats)).values
        F[f"dist_{name}"] = nearest_dist(xy, pxy[m])
    rail = (ov.basic_category.isin({"train_station"}) | ov.prim.isin({"train_station"})).values
    F["dist_rail"] = nearest_dist(xy, pxy[rail])
    sea = g["water_frac"].values > 0.5
    F["dist_sea"] = nearest_dist(xy, xy[sea])

    # --- café supply & labels ------------------------------------------------------------
    c = pd.read_parquet(CAFES)
    cc = cells_of(c.lat.values, c.lon.values)
    F["cafe_n"] = count_per_cell(idx, cc)
    F["y"] = (F["cafe_n"] > 0).astype(int)
    # cafés of the full layer that are not in the rated layer (open-data only, or 0 Google reviews): a cell whose
    # only cafés are such is neither a sure positive nor a sure negative, so it is left out of training
    # (label_unknown); it is still scored. Never a model input (05_model.DROP).
    full = INTERIM / "cafes_google_all.parquet"
    if RATED_ONLY and full.exists():
        a = pd.read_parquet(full)
        a = a[~a.reviews.notna()]
        F["cafe_n_unverified"] = count_per_cell(idx, cells_of(a.lat.values, a.lon.values))
    else:
        F["cafe_n_unverified"] = 0
    F["label_unknown"] = (F["cafe_n"] == 0) & (F["cafe_n_unverified"] > 0)
    F["cafe_kde_excl"] = W0 @ F["cafe_n"].values               # neighbours only (Zhao-style variant)
    F["cafe_kde"] = W @ F["cafe_n"].values                      # supply term for the opportunity score

    # competitor demand and quality from cafés with Google reviews/ratings (v2 layer only). Neighbours
    # only (W0), like cafe_kde_excl: these are café-derived, so they stay out of the main model
    # and are tested as their own variant in 05_model.py.
    if "reviews" in c:
        has = c["reviews"].notna().values
        per_cell = lambda v: idx.map(pd.Series(v, index=cc[has]).groupby(level=0).sum()).fillna(0).values
        n_rated = W0 @ per_cell(np.ones(has.sum()))
        F["comp_reviews_ta"] = W0 @ per_cell(np.log1p(c.loc[has, "reviews"].values))
        rating = (W0 @ per_cell(c.loc[has, "rating"].values)) / np.maximum(n_rated, 1e-9)
        F["comp_rating_ta"] = np.where(n_rated > 0.05, rating, c.loc[has, "rating"].mean())
    early = c["created"].notna() & (c["created"] < "2022-01-01")
    late = c["created"].notna() & (c["created"] >= "2022-01-01")
    F["cafe_n_pre2022"] = count_per_cell(idx, cc[early.values])
    F["cafe_n_post2022"] = count_per_cell(idx, cc[late.values])
    F["cafe_n_undated"] = count_per_cell(idx, cc[c["created"].isna().values])

    # Huff (1964) expected captured demand for one hypothetical new café in each cell,
    # equal attractiveness, distance-decay exponent beta, origins = populated cells.
    beta, R = HUFF_BETA, TRADE_RADIUS_M
    cxy = to_xy(c.lon.values, c.lat.values)
    tree_o, tree_c = cKDTree(xy), cKDTree(cxy)
    S = np.zeros(len(xy))                                        # Σ_k d_ik^-β over existing cafés
    for i, nb in enumerate(tree_c.query_ball_point(xy, R)):
        if nb:
            d = np.maximum(np.hypot(*(cxy[nb] - xy[i]).T), 100.0)
            S[i] = np.sum(d ** -beta)
    pairs = tree_o.query_ball_point(xy, R)
    pop = g["pop"].values
    huff = np.zeros(len(xy))
    for cidx, nb in enumerate(pairs):
        nb = np.asarray(nb)
        d = np.maximum(np.hypot(*(xy[nb] - xy[cidx]).T), 100.0) ** -beta
        huff[cidx] = np.sum(pop[nb] * d / (d + S[nb]))
    F["huff_capture"] = huff

    F.to_parquet(PROCESSED / "features.parquet")
    print(F.describe().T[["mean", "50%", "max"]].round(2).to_string())
    print(f"\npositives (cells with ≥1 café): {F.y.sum():,} of {len(F):,}")


if __name__ == "__main__":
    main()
