"""Step 1a - extract places and district polygons for Jeddah from open data (cached; safe to re-run).

Replaces the hand-copied files that 02_cafes.py, 03_grid.py, 04_features.py and 08_recommend.py read:
  data/raw/overture_places_jeddah.parquet     Overture Maps places                 CDLA-Permissive-2.0
  data/raw/overture_districts_jeddah.parquet  Overture Maps divisions (districts)   ODbL
  data/raw/fsq_places_jeddah.parquet          Foursquare OS Places (Feb 2025)      Apache-2.0
  data/raw/worldpop_sau_2025_100m.tif         WorldPop 2025 constrained, R2025A    CC BY 4.0
                                              (national file; 01_acquire.py crops it to Jeddah)
Run this before 01_acquire.py.

Foursquare OS Places is a gated dataset on Hugging Face. Accept its terms once at
https://huggingface.co/datasets/foursquare/fsq-os-places with your own account, create a read
token, and set it in the environment before running (the token is never stored by this script):
    set HF_TOKEN=hf_...            (Windows cmd)
    $env:HF_TOKEN = "hf_..."       (PowerShell)
Without HF_TOKEN the Overture files are still extracted and the Foursquare step is skipped.
"""
import os
import shutil
import time
import urllib.request

import duckdb

from config import BBOX, OVERTURE_RELEASE, RAW

B = BBOX
OV = f"s3://overturemaps-us-west-2/release/{OVERTURE_RELEASE}"
FSQ_RELEASE = "2025-02-06"
WORLDPOP = ("https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2025/SAU/v1/100m/constrained/"
            "sau_pop_2025_CN_100m_R2025A_v1.tif")
FSQ = f"hf://datasets/foursquare/fsq-os-places/release/dt={FSQ_RELEASE}/places/parquet/*.parquet"


def duck():
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;")
    con.execute("SET s3_region='us-west-2'; SET enable_progress_bar=false;")
    return con


def bbox_filter(alias="t"):
    return (f"{alias}.bbox.xmin <= {B['xmax']} AND {alias}.bbox.xmax >= {B['xmin']} AND "
            f"{alias}.bbox.ymin <= {B['ymax']} AND {alias}.bbox.ymax >= {B['ymin']}")


def overture_places():
    out = RAW / "overture_places_jeddah.parquet"
    if out.exists():
        return
    t = time.time()
    duck().execute(f"""
        COPY (
          SELECT id, names, basic_category, taxonomy, confidence, operating_status,
                 ST_X(geometry) AS lon, ST_Y(geometry) AS lat
          FROM read_parquet('{OV}/theme=places/type=place/*', hive_partitioning=1) t
          WHERE {bbox_filter()}
        ) TO '{out.as_posix()}' (FORMAT parquet)""")
    print(f"overture places saved in {time.time() - t:.0f}s")


def overture_districts():
    """Neighbourhood polygons; names.primary is Arabic for Jeddah and matches the REGA spellings."""
    out = RAW / "overture_districts_jeddah.parquet"
    if out.exists():
        return
    t = time.time()
    duck().execute(f"""
        COPY (
          SELECT id, division_id, subtype,
                 names.primary AS name, names.common['en'] AS name_en,
                 ST_Area_Spheroid(ST_FlipCoordinates(geometry)) / 1e6 AS km2,
                 ST_AsWKB(geometry) AS wkb
          FROM read_parquet('{OV}/theme=divisions/type=division_area/*', hive_partitioning=1) t
          WHERE {bbox_filter()} AND country = 'SA' AND subtype = 'neighborhood'
            AND class = 'land'
        ) TO '{out.as_posix()}' (FORMAT parquet)""")
    print(f"overture districts saved in {time.time() - t:.0f}s")


def fsq_places():
    out = RAW / "fsq_places_jeddah.parquet"
    if out.exists():
        return
    token = os.environ.get("HF_TOKEN")
    if not token:
        print("HF_TOKEN not set: skipping Foursquare OS Places (see the docstring)")
        return
    t = time.time()
    con = duck()
    con.execute("CREATE SECRET hf (TYPE huggingface, TOKEN $1)", [token])
    con.execute(f"""
        COPY (
          SELECT fsq_place_id, name, latitude, longitude, fsq_category_ids, fsq_category_labels,
                 date_created, date_refreshed, date_closed, locality, region, country
          FROM read_parquet('{FSQ}')
          WHERE latitude BETWEEN {B['ymin']} AND {B['ymax']}
            AND longitude BETWEEN {B['xmin']} AND {B['xmax']}
        ) TO '{out.as_posix()}' (FORMAT parquet)""")
    print(f"foursquare places saved in {time.time() - t:.0f}s")


def worldpop():
    out = RAW / "worldpop_sau_2025_100m.tif"
    if out.exists():
        return
    t = time.time()
    tmp = out.with_suffix(".part")
    with urllib.request.urlopen(WORLDPOP) as r, tmp.open("wb") as f:
        shutil.copyfileobj(r, f)
    tmp.rename(out)
    print(f"worldpop saved ({out.stat().st_size / 1e6:.0f} MB) in {time.time() - t:.0f}s")


if __name__ == "__main__":
    worldpop()
    overture_places()
    overture_districts()
    fsq_places()
    print("places extraction complete")
