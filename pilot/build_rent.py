"""Build inputs/district_rent.csv from the REGA shop-rent export (safe to re-run).

Input  inputs/rega_shop_rent_raw.csv: one row per REGA district, read by hand from
       rei.rega.gov.sa > المؤشر التفصيلي (مكة المكرمة / جدة / تجاري / محل, 2025-10 to 2026-09; needs a Nafath login).
       Each quarter's avg is sum(rent SAR/m2/yr) / contracts for that quarter.
Output inputs/district_rent.csv, the table 08_recommend.py reads.

Districts on the map without a REGA value (too few contracts, or not in REGA) get a neighbour estimate: the
median REGA value of the districts whose polygons touch theirs (within 50 m); with fewer than 2 such
neighbours, the 3 nearest districts with a value whose centroids are within 5 km; at least 2 districts are
required, otherwise the city mean stays. Their source is
SRC_EST, so the recommender and the app show them as estimates. Districts with neither stay on the city mean.
Decision (Nov 2026): shop rents come from REGA only; the Aqar listing scrape (A5) and step 5.2 were dropped.
"""
import csv

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import wkb

from config import CRS_LL, CRS_M, RAW, ROOT

INP = ROOT / "pilot" / "inputs"
raw, ranking = INP / "rega_shop_rent_raw.csv", ROOT / "outputs" / "tables" / "district_ranking.csv"
QS = ["Q4-2025", "Q1-2026", "Q2-2026", "Q3-2026"]
MIN_Q_DEALS, MIN_QUARTERS = 5, 3          # a quarter counts only with >=5 contracts; need >=3 such quarters
ALIAS = {"البغددية الشرقية": "البغدادية الشرقية"}   # REGA spelling -> project spelling
SRC = "REGA rei.rega.gov.sa detailed indicator (تجاري/محل)"
PERIOD = "Q4-2025 to Q3-2026"

rows = list(csv.DictReader(raw.open(encoding="utf-8-sig")))
for r in rows:
    r["district"] = ALIAS.get(r["district"], r["district"])

city_s = {q: 0.0 for q in QS}; city_d = {q: 0 for q in QS}
out, thin = [], []
for r in rows:
    good = []
    for q in QS:
        d = int(r[f"{q}_deals"] or 0)
        if d:
            a = float(r[f"{q}_avg"]); city_s[q] += a * d; city_d[q] += d
        if d >= MIN_Q_DEALS:
            good.append(float(r[f"{q}_avg"]))
    if len(good) >= MIN_QUARTERS:
        out.append([r["district"], round(sum(good) / len(good)), SRC, PERIOD,
                    f"mean of {len(good)} quarters; {r['deals_12m']} contracts"])
    elif int(r["deals_12m"] or 0) > 0:
        thin.append((r["district"], int(r["deals_12m"])))

city = round(sum(city_s[q] / city_d[q] for q in QS) / len(QS))


def neighbour_estimates(values, thin_deals):
    """Median REGA rent of touching districts (or the 3 nearest within 5 km) for map districts without a value."""
    d = pd.read_parquet(RAW / "overture_districts_jeddah.parquet")
    g = gpd.GeoDataFrame({"name": d["name"].str.strip()}, geometry=d["wkb"].apply(lambda b: wkb.loads(bytes(b))),
                         crs=CRS_LL).to_crs(CRS_M).drop_duplicates("name").reset_index(drop=True)
    has = g.name.isin(values)
    cent = g.geometry.centroid
    est = []
    for i, r in g[~has].iterrows():
        touch = g[has & g.geometry.intersects(r.geometry.buffer(50))]
        how = "touching"
        if len(touch) < 2:
            dist = cent[has].distance(cent[i])
            touch = g.loc[dist[dist <= 5000].nsmallest(3).index]
            how = "nearest within 5 km"
        if len(touch) < 2:                 # one district is too thin a basis; keep the city mean
            continue
        vals = [values[n] for n in touch.name]
        note = (f"median of {len(vals)} {how} districts: " + "، ".join(touch.name)
                + (f"; own REGA contracts too few ({thin_deals[r['name']]})" if r["name"] in thin_deals else ""))
        est.append([r["name"], int(round(float(np.median(vals)))), SRC_EST, PERIOD, note])
    return est


SRC_EST = "REGA neighbour estimate (تقدير من الأحياء المجاورة)"
est = neighbour_estimates({o[0]: o[1] for o in out}, dict(thin))
out += est
out.append(["__CITY__", city, SRC + " Jeddah city", PERIOD,
            "deal-weighted city mean per quarter, averaged over 4 quarters; fallback for districts without enough contracts"])

with (INP / "district_rent.csv").open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["district", "shop_rent_sar_m2_year", "source", "period", "note"]); w.writerows(out)

proj = [x["district"] for x in csv.DictReader(ranking.open(encoding="utf-8-sig"))]
have = {o[0] for o in out}
rega = {r["district"] for r in rows}
print(f"REGA districts: {len(rows)} | with value: {len(out)-1-len(est)} | thin (excluded): {len(thin)} | no contracts: {sum(1 for r in rows if not int(r['deals_12m'] or 0))}")
print(f"neighbour estimates for map districts without a value: {len(est)}")
print(f"city fallback: {city} SAR/m2/yr; city contracts: {sum(city_d.values())}")
print(f"project districts: {len(proj)} | covered: {sum(p in have for p in proj)}")
print("project districts without value:", [(p, 'not in REGA' if p not in rega else 'thin') for p in proj if p not in have])
