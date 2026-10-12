"""Step 1 - acquire open data layers for Jeddah (cached; safe to re-run).

Sources (all openly licensed):
  - Overture Maps transportation segments (roads)       ODbL
  - Overture Maps buildings (footprint centroids/areas) ODbL
  - ESA WorldCover 2021 10 m land cover                 CC BY 4.0
  - Copernicus DEM GLO-30                               Copernicus licence
Places (Overture, Foursquare OS Places) and district polygons were extracted
earlier with DuckDB and are copied into data/raw by hand.
"""
import time

import duckdb
import numpy as np
import rasterio
from rasterio.windows import from_bounds

from config import BBOX, OVERTURE_RELEASE, RAW

B = BBOX
OV = f"s3://overturemaps-us-west-2/release/{OVERTURE_RELEASE}"


def duck():
    con = duckdb.connect()
    con.execute("INSTALL httpfs; LOAD httpfs; INSTALL spatial; LOAD spatial;")
    con.execute("SET s3_region='us-west-2'; SET enable_progress_bar=false;")
    return con


def bbox_filter(alias="t"):
    return (f"{alias}.bbox.xmin <= {B['xmax']} AND {alias}.bbox.xmax >= {B['xmin']} AND "
            f"{alias}.bbox.ymin <= {B['ymax']} AND {alias}.bbox.ymax >= {B['ymin']}")


def roads():
    out = RAW / "overture_roads_jeddah.parquet"
    if out.exists():
        return
    t = time.time()
    duck().execute(f"""
        COPY (
          SELECT id, class, subtype,
                 ST_AsWKB(geometry) AS wkb,
                 ST_Length_Spheroid(ST_FlipCoordinates(geometry)) AS length_m
          FROM read_parquet('{OV}/theme=transportation/type=segment/*', hive_partitioning=1) t
          WHERE {bbox_filter()} AND subtype = 'road'
        ) TO '{out.as_posix()}' (FORMAT parquet)""")
    print(f"roads saved in {time.time() - t:.0f}s")


def buildings():
    out = RAW / "overture_buildings_jeddah.parquet"
    if out.exists():
        return
    t = time.time()
    duck().execute(f"""
        COPY (
          SELECT id,
                 ST_X(ST_Centroid(geometry)) AS lon, ST_Y(ST_Centroid(geometry)) AS lat,
                 ST_Area_Spheroid(ST_FlipCoordinates(geometry)) AS area_m2,
                 height, num_floors, class
          FROM read_parquet('{OV}/theme=buildings/type=building/*', hive_partitioning=1) t
          WHERE {bbox_filter()}
        ) TO '{out.as_posix()}' (FORMAT parquet)""")
    print(f"buildings saved in {time.time() - t:.0f}s")


def raster_window(url, out, pad=0.02):
    if out.exists():
        return
    t = time.time()
    with rasterio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", CPL_VSIL_CURL_ALLOWED_EXTENSIONS=".tif"):
        with rasterio.open(f"/vsicurl/{url}") as src:
            win = from_bounds(B["xmin"] - pad, B["ymin"] - pad, B["xmax"] + pad, B["ymax"] + pad, src.transform)
            win = win.round_offsets().round_lengths()
            arr = src.read(1, window=win)
            prof = src.profile.copy()
            prof.update(height=arr.shape[0], width=arr.shape[1],
                        transform=src.window_transform(win), compress="deflate", tiled=True,
                        blockxsize=256, blockysize=256)
            prof.pop("blockxsize", None) if arr.shape[1] < 256 else None
    with rasterio.open(out, "w", **prof) as dst:
        dst.write(arr, 1)
    print(f"{out.name}: {arr.shape} unique={np.unique(arr)[:12]} in {time.time() - t:.0f}s")


def crop_local(src_path, out, pad=0.02):
    """Crop a large local raster (e.g. the national WorldPop file) to the Jeddah bbox."""
    if out.exists() or not src_path.exists():
        return
    with rasterio.open(src_path) as src:
        win = from_bounds(B["xmin"] - pad, B["ymin"] - pad, B["xmax"] + pad, B["ymax"] + pad, src.transform)
        win = win.round_offsets().round_lengths()
        arr = src.read(1, window=win)
        prof = src.profile.copy()
        prof.update(height=arr.shape[0], width=arr.shape[1], transform=src.window_transform(win),
                    compress="deflate", tiled=False)
    with rasterio.open(out, "w", **prof) as dst:
        dst.write(arr, 1)
    print(f"{out.name}: {arr.shape}")


if __name__ == "__main__":
    crop_local(RAW / "worldpop_sau_2025_100m.tif", RAW / "worldpop_2025_jeddah.tif")
    roads()
    buildings()
    raster_window("https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
                  "ESA_WorldCover_10m_2021_v200_N21E039_Map.tif", RAW / "worldcover_2021_jeddah.tif")
    raster_window("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N21_00_E039_00_DEM/"
                  "Copernicus_DSM_COG_10_N21_00_E039_00_DEM.tif", RAW / "cop_dem30_jeddah.tif")
    print("acquisition complete")
