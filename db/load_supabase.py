"""Load the pipeline outputs into the Supabase (PostgreSQL + PostGIS) database built by
supabase/migrations/20261107000000_init_schema.sql.

usage (from the repository root, after running the pipeline up to 06_opportunity.py):
    python db/load_supabase.py --dry-run      check the data and print row counts, no database needed
    python db/load_supabase.py                load into the database in SUPABASE_DB_URL

SUPABASE_DB_URL is the connection string from Supabase > Project Settings > Database > Connection string
(URI, "Session pooler"), with your database password filled in. Set it in your own terminal; it is
read from the environment only and never printed or stored:
    $env:SUPABASE_DB_URL = "postgresql://postgres.xxxx:PASSWORD@aws-0-....pooler.supabase.com:5432/postgres"

Every run empties the tables and loads them again, so it is safe to repeat after re-running the pipeline.
"""
import argparse
import importlib
import os
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import wkb
from shapely.geometry import MultiPolygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pilot"))
from config import CRS_LL, INTERIM, PROCESSED, RAW  # noqa: E402

INPUTS = ROOT / "pilot" / "inputs"
QUARTERS = ["Q4-2025", "Q1-2026", "Q2-2026", "Q3-2026"]


def none_if_nan(v):
    return None if v is None or (isinstance(v, float) and np.isnan(v)) else v


def districts():
    d = pd.read_parquet(RAW / "overture_districts_jeddah.parquet")
    geom = d["wkb"].apply(lambda b: wkb.loads(bytes(b)))
    geom = geom.apply(lambda g: g if g.geom_type == "MultiPolygon" else MultiPolygon([g]))
    g = gpd.GeoDataFrame({"name": d["name"], "name_en": d.get("name_en"), "km2": d.get("km2")},
                         geometry=geom, crs=CRS_LL)
    return g.drop_duplicates("name")


def rents():
    r = pd.read_csv(INPUTS / "district_rent.csv")
    note = r["note"].fillna("")
    rent = pd.DataFrame({"name": r["district"], "rent_sar_m2_year": r["shop_rent_sar_m2_year"].astype(int),
                         "contracts_12m": note.str.extract(r"(\d+) contracts")[0].astype(float),
                         "quarters_used": note.str.extract(r"mean of (\d+) quarters")[0].astype(float),
                         "period": r["period"], "source": r["source"]})
    raw = pd.read_csv(INPUTS / "rega_shop_rent_raw.csv", encoding="utf-8-sig")
    q = [dict(name=row["district"], quarter=qn, avg_rent=none_if_nan(row[f"{qn}_avg"]),
              contracts=int(np.nan_to_num(row[f"{qn}_deals"])))
         for _, row in raw.iterrows() for qn in QUARTERS]
    quarterly = pd.DataFrame(q)
    return rent, quarterly[quarterly.contracts > 0]


def cafes(dist):
    parts = []
    for fname, status in [("cafes_open.parquet", "open"), ("cafes_closed.parquet", "closed")]:
        c = pd.read_parquet(INTERIM / fname)
        parts.append(pd.DataFrame({"name": c["name"], "status": status, "sources": c.get("sources"),
                                   "created": pd.to_datetime(c.get("created")).dt.date, "lon": c.lon, "lat": c.lat}))
    c = pd.concat(parts, ignore_index=True)
    g = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c.lon, c.lat), crs=CRS_LL)
    j = gpd.sjoin(g, dist[["name", "geometry"]].rename(columns={"name": "district"}), how="left", predicate="within")
    return j[~j.index.duplicated()].drop(columns="index_right")


def cells_and_scores():
    grid = pd.read_parquet(PROCESSED / "grid.parquet")[["h3", "lat", "lon", "built_frac", "pop"]]
    opp = pd.read_parquet(PROCESSED / "opportunity.parquet")
    d = opp.merge(grid, on="h3", how="left", suffixes=("", "_g"))
    cells = pd.DataFrame({"h3": d.h3, "district": d.district, "candidate": d.candidate.astype(bool),
                          "built_frac": d.built_frac, "population": d["pop"], "cafes": d.cafe_n.astype(int),
                          "suitability_raw": d.p_raw, "suitability": d.p_cal, "expected_cafes": d.mu_oof,
                          "saturation_si": d.SI, "lon": d.lon, "lat": d.lat})
    rec = importlib.import_module("08_recommend")
    t = rec.district_table(d)
    scores = pd.DataFrame({"name": t.index, "cells": t.cells.astype(int), "suitability": t.suitability,
                           "suitability_pct": t.suitability.rank(pct=True), "cafes": t.cafes.astype(int),
                           "expected_cafes": t.expected, "saturation_si": t.saturation_SI,
                           "saturation": t.saturation.astype(str), "lat": t.lat, "lon": t.lon})
    return cells, scores.reset_index(drop=True)


def rows(df, cols):
    return [tuple(none_if_nan(v) for v in r) for r in df[cols].itertuples(index=False, name=None)]


def load(url, dist, rent, quarterly, cafe, cells, scores):
    import psycopg
    with psycopg.connect(url) as con, con.cursor() as cur:
        cur.execute("truncate district_scores, cells, cafes, rent_quarterly, district_rent, districts restart identity")
        cur.executemany("insert into districts (name, name_en, km2, geom) values (%s, %s, %s, ST_GeomFromWKB(%s, 4326))",
                        [(r.name, none_if_nan(r.name_en), none_if_nan(r.km2), r.geometry.wkb) for r in dist.itertuples()])
        cur.executemany("insert into district_rent values (%s, %s, %s, %s, %s, %s)",
                        rows(rent, ["name", "rent_sar_m2_year", "contracts_12m", "quarters_used", "period", "source"]))
        cur.executemany("insert into rent_quarterly values (%s, %s, %s, %s)",
                        rows(quarterly, ["name", "quarter", "avg_rent", "contracts"]))
        cur.executemany("insert into cafes (name, status, sources, created, district, geom) "
                        "values (%s, %s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))",
                        rows(cafe, ["name", "status", "sources", "created", "district", "lon", "lat"]))
        cur.executemany("insert into cells values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
                        "ST_SetSRID(ST_MakePoint(%s, %s), 4326))",
                        rows(cells, ["h3", "district", "candidate", "built_frac", "population", "cafes",
                                     "suitability_raw", "suitability", "expected_cafes", "saturation_si", "lon", "lat"]))
        cur.executemany("insert into district_scores values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                        rows(scores, list(scores.columns)))
        con.commit()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="prepare and count rows without connecting")
    a = ap.parse_args()
    dist = districts()
    rent, quarterly = rents()
    cafe = cafes(dist)
    cells, scores = cells_and_scores()
    counts = {"districts": len(dist), "district_rent": len(rent), "rent_quarterly": len(quarterly),
              "cafes (open / closed)": f"{(cafe.status == 'open').sum()} / {(cafe.status == 'closed').sum()}",
              "cafes without a district": int(cafe.district.isna().sum()),
              "cells": len(cells), "district_scores": len(scores)}
    for k, v in counts.items():
        print(f"{k:28s} {v}")
    if a.dry_run:
        print("dry run: nothing was written")
        return
    url = os.environ.get("SUPABASE_DB_URL")
    if not url:
        sys.exit("SUPABASE_DB_URL is not set (see the docstring)")
    load(url, dist, rent, quarterly, cafe, cells, scores)
    print("loaded into Supabase")


if __name__ == "__main__":
    main()
