"""Step 2c - clean the Senior Project 1 café table and merge it into the open café layer.

The SP1 table (672 Google Maps cafés with rating, reviews, competitors, rent, traffic, population,
review issues and a 'success' score) is used here as:
  - extra positives: SP1 cafés with no open-layer café within MATCH_M are added to the layer
  - extra attributes: rating / review count / issues joined to the matched open-layer cafés
  - district features: rent, shop area, traffic, speed from SP1 aggregated per district polygon
The SP1 'success' columns are kept for reference only: success = rating × log(1 + reviews)
exactly (R² = 1.0), so it is not a modelling target.

Input
  data/raw/sp1_cafes_final.xls                  SP1 final table (copied by hand)
  pilot/inputs/sp1_manual_matches.csv           team decisions on flagged pairs (same café yes/no)
  data/raw/overture_districts_jeddah.parquet    from 01a_places.py
  data/interim/cafes_open.parquet               from 02_cafes.py; falls back to the Overture-only
                                                layer (cafes_overture_open_dedup.csv) when FSQ is missing
Outputs
  data/interim/sp1_clean.parquet                cleaned SP1 rows with district and match info
  data/interim/cafes_combined.parquet           open layer + unmatched SP1 cafés
  data/interim/district_features_sp1.csv        per-district rent / traffic / review aggregates
  outputs/tables/sp1_merge_summary.csv
"""
import re
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from rapidfuzz import fuzz
from scipy.spatial import cKDTree
from shapely import wkb

from config import BBOX, CRS_LL, CRS_M, INTERIM, RAW, TAB

MATCH_M = 50          # same café if within 50 m and names agree, or within SAME_M regardless of name
SAME_M = 15
MIN_RATIO = 60
MANUAL = Path(__file__).parent / "inputs" / "sp1_manual_matches.csv"
ZERO_IS_MISSING = ["rent", "shop_area", "traffic", "speed_kmh"]
COLS = {"Cafe Name": "name", "Rating": "rating", "Review Count": "reviews", "Category": "category",
        "Neighborhood": "neighborhood_sp1", "Latitude": "lat", "Longitude": "lon",
        "Number of Competitors (1 km)": "competitors_1km", "Competitors": "competitors",
        "Distance within 1 km": "nearest_competitor_m", "cafe_issues": "issues",
        "avg_rental_price": "rent", "avg_shop_area": "shop_area",
        "avg_traffic_congestion": "traffic", "avg_speed_kmh": "speed_kmh",
        "district_population": "population_sp1", "success": "success_sp1",
        "success score": "success_score_sp1"}


def norm_name(s):
    s = str(s or "").lower()
    s = re.sub(r"[إأآا]", "ا", s)
    s = s.replace("ة", "ه").replace("ى", "ي")
    s = re.sub(r"[^\w\s]", " ", s)
    s = re.sub(r"\b(cafe|café|coffee|كافيه|كافي|كافية|كوفي|قهوة|قهوه|مقهى|مقهي|roastery|محمصة|محمصه)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


AR2LAT = str.maketrans({"ب": "b", "ت": "t", "ث": "s", "ج": "j", "ح": "h", "خ": "k", "د": "d", "ذ": "z", "ر": "r",
                        "ز": "z", "س": "s", "ش": "s", "ص": "s", "ض": "d", "ط": "t", "ظ": "z", "ع": "", "غ": "g",
                        "ف": "f", "ق": "k", "ك": "k", "ل": "l", "م": "m", "ن": "n", "ه": "h", "ة": "h", "و": "",
                        "ي": "", "ى": "", "ا": "", "أ": "", "إ": "", "آ": "", "ء": "", "ئ": "", "ؤ": ""})
LAT2SKEL = str.maketrans({"c": "k", "q": "k", "x": "ks", "p": "b", "v": "f", "a": "", "e": "", "i": "",
                          "o": "", "u": "", "y": "", "w": ""})


def skeleton(s):
    """Consonant skeleton shared by Arabic and Latin spellings: 'بيسك' and 'Basic' both give 'bsk'."""
    s = norm_name(s)
    s = re.sub(r"[ً-ْ]", "", s).translate(AR2LAT).translate(LAT2SKEL)
    s = re.sub(r"(.)\1+", r"\1", s)          # 'starbucks' / 'ستاربكس' collapse doubled letters
    return re.sub(r"[^a-z0-9 ]", "", s).strip()


def name_score(a, b):
    n1, n2 = norm_name(a), norm_name(b)
    s1, s2 = skeleton(a), skeleton(b)
    direct = fuzz.token_set_ratio(n1, n2) if n1 and n2 else 0
    skel = fuzz.token_set_ratio(s1, s2) if len(s1) >= 2 and len(s2) >= 2 else 0
    return max(direct, skel)


def load_sp1():
    d = pd.read_excel(RAW / "sp1_cafes_final.xls", engine="xlrd")
    d.columns = [c.strip() for c in d.columns]
    d = d.rename(columns=COLS)
    log = {"sp1 rows": len(d)}
    inside = d.lat.between(BBOX["ymin"], BBOX["ymax"]) & d.lon.between(BBOX["xmin"], BBOX["xmax"])
    d = d[inside]
    log["outside Jeddah bbox (dropped)"] = int((~inside).sum())
    dup = d.duplicated(["lat", "lon"])
    d = d[~dup].reset_index(drop=True)
    log["duplicate coordinates (dropped)"] = int(dup.sum())
    for c in ZERO_IS_MISSING:
        log[f"{c}: zero recoded to missing"] = int((d[c] == 0).sum())
        d[c] = d[c].replace(0, np.nan)
    # no competitors within 1 km is coded 0 m distance in SP1; that is missing, not zero
    d.loc[d.competitors_1km == 0, "nearest_competitor_m"] = np.nan
    d["sp1_id"] = np.arange(len(d))
    return d, log


def attach_districts(g):
    dist = pd.read_parquet(RAW / "overture_districts_jeddah.parquet")
    dist = gpd.GeoDataFrame(dist[["name", "name_en"]].rename(columns={"name": "district", "name_en": "district_en"}),
                            geometry=dist["wkb"].apply(lambda b: wkb.loads(bytes(b))), crs=CRS_LL)
    j = gpd.sjoin(g, dist, how="left", predicate="within").drop(columns="index_right")
    return j[~j.index.duplicated()]


def open_layer():
    p = INTERIM / "cafes_open.parquet"
    if p.exists():
        o = pd.read_parquet(p)
        print(f"open layer: cafes_open.parquet ({len(o):,})")
    else:
        o = pd.read_csv(INTERIM / "cafes_overture_open_dedup.csv")
        print(f"open layer: Overture only, Foursquare missing ({len(o):,})")
    return o[["name", "lon", "lat", "sources"]].reset_index(drop=True)


def match(sp, op):
    """Best-named open-layer café within MATCH_M; accepted only when names agree (Arabic or Latin).
    Distance alone is not enough: malls hold several cafés within a few metres."""
    tree = cKDTree(np.c_[op.x, op.y])
    best_i, best_r, best_d = [], [], []
    for (x, y), nm in zip(np.c_[sp.x, sp.y], sp.name):
        cand = tree.query_ball_point((x, y), MATCH_M)
        scores = [(name_score(nm, op.name.iat[i]), -np.hypot(op.x.iat[i] - x, op.y.iat[i] - y), i) for i in cand]
        r, negd, i = max(scores) if scores else (0, np.nan, -1)
        best_i.append(i), best_r.append(r), best_d.append(-negd)
    sp = sp.copy()
    sp["open_idx"], sp["name_ratio"], sp["match_m"] = best_i, best_r, best_d
    sp["matched"] = (sp.open_idx >= 0) & (sp.name_ratio >= MIN_RATIO)
    # a different-named open café this close is most likely a translated name; flag for manual review
    sp["review_flag"] = ~sp.matched & (sp.match_m <= SAME_M)
    return apply_manual(sp, op)


def apply_manual(sp, op):
    """Team decisions on flagged pairs (pilot/inputs/sp1_manual_matches.csv), keyed on the SP1 café
    (name + coordinates), because open-layer names change when Foursquare and Overture records merge.
    yes = the SP1 café already exists in the open layer, whatever its name there.
    no  = different cafés; holds only while the nearest candidate is still the café that was judged."""
    if not MANUAL.exists():
        return sp
    m = pd.read_csv(MANUAL)
    key = lambda n, la, lo: (str(n).strip(), round(float(la), 5), round(float(lo), 5))
    decided = {key(n, la, lo): (s, str(o).strip()) for n, la, lo, s, o in
               zip(m.sp1_name, m.lat, m.lon, m.same_cafe, m.open_name)}
    open_name = [str(op.name.iat[i]).strip() if i >= 0 else None for i in sp.open_idx]
    dec = []
    for n, la, lo, cand, i in zip(sp.name, sp.lat, sp.lon, open_name, sp.open_idx):
        s, judged = decided.get(key(n, la, lo), (None, None))
        dec.append("yes" if s == "yes" and i >= 0 else "no" if s == "no" and cand == judged else None)
    dec = pd.Series(dec, index=sp.index)
    sp.loc[dec.eq("yes"), "matched"] = True
    sp["manual"] = dec
    sp.loc[dec.notna(), "review_flag"] = False
    return sp


def to_metric(df):
    g = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.lon, df.lat), crs=CRS_LL)
    m = g.to_crs(CRS_M)
    g["x"], g["y"] = m.geometry.x, m.geometry.y
    return g


def district_features(sp):
    agg = sp.groupby("district").agg(
        sp1_cafes=("sp1_id", "size"), rent_median=("rent", "median"), shop_area_median=("shop_area", "median"),
        traffic_median=("traffic", "median"), speed_kmh_median=("speed_kmh", "median"),
        rating_mean=("rating", "mean"), reviews_median=("reviews", "median"),
        issues_share=("issues", lambda s: s.notna().mean()))
    agg["rent_per_m2"] = agg.rent_median / agg.shop_area_median
    for k in ["staff", "coffee", "price", "wifi", "food", "delay"]:
        pat = {"staff": "الموظفين", "coffee": "القهوة", "price": "الأسعار", "wifi": "wifi",
               "food": "الحلا", "delay": "تأخير"}[k]
        agg[f"issue_{k}_share"] = sp.groupby("district")["issues"].apply(
            lambda s: s.dropna().str.contains(pat, case=False).mean() if s.notna().any() else np.nan)
    return agg.reset_index()


def main():
    sp, log = load_sp1()
    sp = attach_districts(to_metric(sp))
    log["no district polygon"] = int(sp.district.isna().sum())

    op = to_metric(open_layer())
    sp = match(sp, op)
    log["matched to open layer (<= 50 m)"] = int(sp.matched.sum())
    log["new cafés added from SP1"] = int((~sp.matched).sum())
    log["manual decisions applied (yes / no)"] = f"{int(sp.manual.eq('yes').sum())} / {int(sp.manual.eq('no').sum())}"
    log["still flagged for manual check (<= 15 m)"] = int(sp.review_flag.sum())

    # SP1 attributes onto matched open cafés; unmatched SP1 cafés become new rows
    op["source_layer"] = "open:" + op.sources.astype(str)
    hit = sp[sp.matched].sort_values("match_m").drop_duplicates("open_idx")
    for c in ["rating", "reviews", "issues", "category"]:
        op[c] = op.index.map(hit.set_index("open_idx")[c])
    new = sp[~sp.matched][["name", "lon", "lat", "x", "y", "rating", "reviews", "issues", "category"]].copy()
    new["source_layer"] = "sp1_google"
    comb = pd.concat([op.drop(columns=["geometry", "sources"]), new], ignore_index=True)
    comb = attach_districts(gpd.GeoDataFrame(comb, geometry=gpd.points_from_xy(comb.lon, comb.lat), crs=CRS_LL))
    log["combined layer cafés"] = len(comb)
    log["combined: with rating/reviews"] = int(comb.rating.notna().sum())

    pd.DataFrame(sp.drop(columns="geometry")).to_parquet(INTERIM / "sp1_clean.parquet")
    pd.DataFrame(comb.drop(columns="geometry")).to_parquet(INTERIM / "cafes_combined.parquet")
    feats = district_features(sp)
    feats.to_csv(INTERIM / "district_features_sp1.csv", index=False, encoding="utf-8-sig")
    log["districts with SP1 rent"] = int(feats.rent_median.notna().sum())
    log["districts with SP1 traffic"] = int(feats.traffic_median.notna().sum())

    summ = pd.DataFrame(list(log.items()), columns=["step", "n"])
    summ.to_csv(TAB / "sp1_merge_summary.csv", index=False)
    print(summ.to_string(index=False))
    print("\nname similarity of accepted matches:", sp.loc[sp.matched, "name_ratio"].describe().round(0).to_dict())


if __name__ == "__main__":
    main()
