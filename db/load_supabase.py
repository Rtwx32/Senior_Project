"""Load the pipeline outputs into the Supabase (PostgreSQL + PostGIS) database built by
supabase/migrations/20261107000000_init_schema.sql.

usage (from the repository root, after running the pipeline up to 06_opportunity.py, and 12_cafe_types.py for v3):
    python db/load_supabase.py --dry-run      check the data and print row counts, no database needed
    python db/load_supabase.py                load into the database in SUPABASE_DB_URL

Pipeline version: v3 by default (open data + Google t0 scan, café types; needs migration
20261116020000_v3_types.sql). Set PIPELINE_VERSION=v1 to load the open-data-only pilot instead.
The version and headline validation numbers are written to the table pipeline_meta.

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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dburl import MISSING, db_url  # noqa: E402

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import wkb
from shapely.geometry import MultiPolygon

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pilot"))
os.environ.setdefault("PIPELINE_VERSION", "v3")
from config import CAFES, CLOSED, CRS_LL, GRID, INTERIM, PROCESSED, RAW, TAB, VERSION  # noqa: E402
TYPE_FLAGS = {"t_drive": "is_drive", "t_quick": "is_quick", "t_study": "is_study", "t_seating": "is_seating"}

INPUTS = ROOT / "pilot" / "inputs"
RATED_ONLY = True          # cafes table = cafés with a Google rating only (see cafes())
DROPPED = {}               # cafés left out because they have no rating, by status
QUARTERS = ["Q4-2025", "Q1-2026", "Q2-2026", "Q3-2026"]


def none_if_nan(v):
    if v is None or v is pd.NaT or v is pd.NA:
        return None
    if isinstance(v, np.generic):          # numpy scalars (e.g. bool_) -> Python, which psycopg can adapt
        v = v.item()
    return None if isinstance(v, float) and np.isnan(v) else v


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


def google_ratings():
    """Latest Google rating / review count per place_id (A1 + A2 scans)."""
    g = INTERIM / "google_t0_places.parquet"
    if not g.exists():
        return pd.DataFrame(columns=["rating", "reviews"])
    return pd.read_parquet(g, columns=["place_id", "rating", "reviews"]).drop_duplicates("place_id").set_index("place_id")


def cafes(dist):
    """Cafés shown in the app: only those with a Google rating (at least one review).

    Decision of 2026-11-28: cafés without a rating are left out. They are the open-data cafés that the Google scan
    never found (may be closed or renamed) and Google cafés with no review yet. Since the same day the v3 café layer
    itself is rated-only (config.RATED_ONLY), so this filter only guards against an older layer."""
    ratings = google_ratings()
    typed = INTERIM / "cafes_typed.parquet"
    open_file = typed if VERSION == "v3" and typed.exists() else CAFES
    if VERSION == "v3" and not typed.exists():
        print("warning: cafes_typed.parquet missing (run pilot/12_cafe_types.py); loading cafés without types")
    parts = []
    for path, status in [(open_file, "open"), (CLOSED, "closed")]:
        c = pd.read_parquet(path)
        src = c["source_layer"] if "source_layer" in c else c.get("sources")
        part = pd.DataFrame({"name": c["name"], "status": status, "sources": src,
                             "created": pd.to_datetime(c.get("created")).dt.date, "lon": c.lon, "lat": c.lat,
                             "place_id": c.get("place_id"), "cafe_type": c.get("type"),
                             "cafe_types": c.get("types"),
                             "cafe_types_inferred": c.get("types_inferred")})
        for k, col in TYPE_FLAGS.items():
            part[col] = c[k].astype(bool) if k in c else None
        if RATED_ONLY:
            r = ratings.reindex(part.place_id)
            rated = (r.rating.notna() & r.reviews.fillna(0).gt(0)).values
            DROPPED[status] = int((~rated).sum())
            part = part[rated]
        parts.append(part)
    c = pd.concat(parts, ignore_index=True)
    c["created"] = c.created.astype(object).where(c.created.notna(), None)
    g = gpd.GeoDataFrame(c, geometry=gpd.points_from_xy(c.lon, c.lat), crs=CRS_LL)
    j = gpd.sjoin(g, dist[["name", "geometry"]].rename(columns={"name": "district"}), how="left", predicate="within")
    return j[~j.index.duplicated()].drop(columns="index_right")


def cells_and_scores():
    grid = pd.read_parquet(GRID)[["h3", "lat", "lon", "built_frac", "pop"]]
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


def type_status():
    p = TAB / "district_type_status.csv"
    if VERSION != "v3" or not p.exists():
        return pd.DataFrame(columns=["district", "type", "suitability", "suitability_pct", "cafes_of_type",
                                     "expected_of_type", "SI", "status"])
    t = pd.read_csv(p, encoding="utf-8-sig")
    t["cafes_of_type"] = t.cafes_of_type.round().astype(int)
    return t


def meta(cafe):
    m = {"pipeline_version": VERSION, "loaded_at": pd.Timestamp.now(tz="UTC").isoformat(timespec="seconds"),
         "cafes_open": int((cafe.status == "open").sum()), "cafes_closed": int((cafe.status == "closed").sum())}
    if RATED_ONLY:
        m["cafes_without_rating_not_shown"] = f"open {DROPPED.get('open', 0)}, closed {DROPPED.get('closed', 0)}"
    mc = TAB / "model_comparison.csv"
    if mc.exists():
        r = pd.read_csv(mc)
        r = r[(r.variant == "A_surroundings") & (r.model == "XGBoost") & (r.cv == "spatial_4km")]
        if len(r):
            m["spatial_auc_xgboost"] = round(float(r.roc_auc.iloc[0]), 3)
    vt = TAB / "validation_temporal.csv"
    if vt.exists():
        r = pd.read_csv(vt)
        r = r[(r.scope == "all candidate cells") & (r.score == "P")]
        if len(r):
            m["temporal_auc_suitability"] = round(float(r.auc.iloc[0]), 3)
    m["note"] = (f"Only the suitability score passed external validation; gap / saturation scores did not "
                 f"({TAB.relative_to(ROOT).as_posix()}/validation_*.csv).")
    if VERSION == "v3":
        m["note"] += " Review texts in google_reviews are synthetic demo data where is_synthetic = true."
    if RATED_ONLY:
        m["note"] += (" Since 2026-11-28 the café layer, the model and cells.cafes use only cafés with a Google rating; "
                      "cells whose only cafés were unverified were left out of training.")
    return pd.DataFrame({"key": list(m), "value": [str(v) for v in m.values()]})


def rows(df, cols):
    return [tuple(none_if_nan(v) for v in r) for r in df[cols].itertuples(index=False, name=None)]


def load(url, dist, rent, quarterly, cafe, cells, scores, tstat, meta_df):
    import psycopg
    with psycopg.connect(url) as con, con.cursor() as cur:
        cur.execute("truncate district_scores, cells, cafes, rent_quarterly, district_rent, districts, "
                    "district_type_status, pipeline_meta restart identity")
        cur.executemany("insert into districts (name, name_en, km2, geom) values (%s, %s, %s, ST_GeomFromWKB(%s, 4326))",
                        [(r.name, none_if_nan(r.name_en), none_if_nan(r.km2), r.geometry.wkb) for r in dist.itertuples()])
        cur.executemany("insert into district_rent values (%s, %s, %s, %s, %s, %s)",
                        rows(rent, ["name", "rent_sar_m2_year", "contracts_12m", "quarters_used", "period", "source"]))
        cur.executemany("insert into rent_quarterly values (%s, %s, %s, %s)",
                        rows(quarterly, ["name", "quarter", "avg_rent", "contracts"]))
        cur.executemany("insert into cafes (name, status, sources, created, district, place_id, cafe_type, cafe_types, "
                        "cafe_types_inferred, is_drive, is_quick, is_study, is_seating, geom) "
                        "values (%s, %s, %s, %s, %s, %s, %s, %s, %s, "
                        "%s, %s, %s, %s, ST_SetSRID(ST_MakePoint(%s, %s), 4326))",
                        rows(cafe, ["name", "status", "sources", "created", "district", "place_id", "cafe_type", "cafe_types",
                                    "cafe_types_inferred", "is_drive", "is_quick", "is_study", "is_seating", "lon", "lat"]))
        cur.executemany("insert into cells values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, "
                        "ST_SetSRID(ST_MakePoint(%s, %s), 4326))",
                        rows(cells, ["h3", "district", "candidate", "built_frac", "population", "cafes",
                                     "suitability_raw", "suitability", "expected_cafes", "saturation_si", "lon", "lat"]))
        cur.executemany("insert into district_scores values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
                        rows(scores, list(scores.columns)))
        cur.executemany("insert into district_type_status values (%s, %s, %s, %s, %s, %s, %s, %s)",
                        rows(tstat, ["district", "type", "suitability", "suitability_pct", "cafes_of_type",
                                     "expected_of_type", "SI", "status"]))
        cur.executemany("insert into pipeline_meta values (%s, %s)", rows(meta_df, ["key", "value"]))
        con.commit()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="prepare and count rows without connecting")
    a = ap.parse_args()
    dist = districts()
    rent, quarterly = rents()
    cafe = cafes(dist)
    cells, scores = cells_and_scores()
    tstat, meta_df = type_status(), meta(cafe)
    counts = {"pipeline version": VERSION, "districts": len(dist), "district_rent": len(rent),
              "rent_quarterly": len(quarterly),
              "cafes (open / closed)": f"{(cafe.status == 'open').sum()} / {(cafe.status == 'closed').sum()}",
              "left out, no rating": DROPPED,
              "cafes without a district": int(cafe.district.isna().sum()),
              "cafes with a Google place_id": int(cafe.place_id.notna().sum()),
              "cafes by types (top 6)": cafe.cafe_types.value_counts().head(6).to_dict() if cafe.cafe_types.notna().any() else "-",
              "cells": len(cells), "district_scores": len(scores), "district_type_status": len(tstat),
              "pipeline_meta": dict(zip(meta_df.key, meta_df.value))}
    for k, v in counts.items():
        print(f"{k:28s} {v}")
    if a.dry_run:
        print("dry run: nothing was written")
        return
    url = db_url()          # environment or the private .env file (db/dburl.py)
    if not url:
        sys.exit(MISSING)
    load(url, dist, rent, quarterly, cafe, cells, scores, tstat, meta_df)
    print("loaded into Supabase")


if __name__ == "__main__":
    main()
