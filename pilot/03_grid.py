"""Step 3 - build the H3 analysis grid over Jeddah's districts and attach
raster-derived layers (built-up share, population, elevation).

Output: data/processed/grid.parquet  (one row per H3 res-9 cell)
"""
import geopandas as gpd
import h3
import numpy as np
import pandas as pd
import rasterio
from shapely import wkb
from shapely.geometry import Polygon

from config import CRS_LL, CRS_M, H3_RES, PROCESSED, RAW


def districts():
    d = pd.read_parquet(RAW / "overture_districts_jeddah.parquet")
    g = gpd.GeoDataFrame(d[["name", "km2"]], geometry=d["wkb"].apply(lambda b: wkb.loads(bytes(b))), crs=CRS_LL)
    return g.rename(columns={"name": "district"})


def cells_for(geom):
    polys = geom.geoms if geom.geom_type == "MultiPolygon" else [geom]
    out = set()
    for p in polys:
        shape = h3.LatLngPoly([(y, x) for x, y in p.exterior.coords],
                              *[[(y, x) for x, y in r.coords] for r in p.interiors])
        out |= set(h3.h3shape_to_cells(shape, H3_RES))
    return out


def raster_to_cells(path, agg, block=1, nodata_to_zero=True):
    """Aggregate raster pixels to H3 cells by pixel-centre assignment.
    block>1 first averages block x block pixels (for 10 m land cover)."""
    with rasterio.open(path) as src:
        a = src.read(1).astype("float64")
        nod = src.nodata
        tr = src.transform
    if nod is not None:
        a[a == nod] = 0.0 if nodata_to_zero else np.nan
    if block > 1:
        h, w = (a.shape[0] // block) * block, (a.shape[1] // block) * block
        a = a[:h, :w].reshape(h // block, block, w // block, block).mean(axis=(1, 3))
        tr = tr * tr.scale(block, block)
    rows, cols = np.indices(a.shape)
    xs, ys = rasterio.transform.xy(tr, rows.ravel(), cols.ravel())
    vals = a.ravel()
    keep = ~np.isnan(vals)
    cells = [h3.latlng_to_cell(y, x, H3_RES) for x, y in zip(np.asarray(xs)[keep], np.asarray(ys)[keep])]
    s = pd.Series(vals[keep], index=cells)
    return s.groupby(level=0).agg(agg)


def main():
    dist = districts()
    rows = []
    for _, r in dist.iterrows():
        for c in cells_for(r.geometry):
            rows.append((c, r.district))
    grid = pd.DataFrame(rows, columns=["h3", "district"]).drop_duplicates("h3")
    lat_lon = np.array([h3.cell_to_latlng(c) for c in grid.h3])
    grid["lat"], grid["lon"] = lat_lon[:, 0], lat_lon[:, 1]
    pts = gpd.GeoSeries(gpd.points_from_xy(grid.lon, grid.lat), crs=CRS_LL).to_crs(CRS_M)
    grid["x"], grid["y"] = pts.x.values, pts.y.values

    # ESA WorldCover: class 50 = built-up, 80 = permanent water
    with rasterio.open(RAW / "worldcover_2021_jeddah.tif") as src:
        lc = src.read(1)
        prof = src.profile
    for cls, name in [(50, "built_frac"), (80, "water_frac")]:
        tmp = RAW / f"_wc_{name}.tif"
        p2 = prof.copy(); p2.update(dtype="float32", nodata=None)
        with rasterio.open(tmp, "w", **p2) as dst:
            dst.write((lc == cls).astype("float32"), 1)
        s = raster_to_cells(tmp, "mean", block=5)
        grid[name] = grid.h3.map(s).fillna(0.0)
        tmp.unlink()

    grid["pop"] = grid.h3.map(raster_to_cells(RAW / "worldpop_2025_jeddah.tif", "sum")).fillna(0.0)
    grid["elev_m"] = grid.h3.map(raster_to_cells(RAW / "cop_dem30_jeddah.tif", "mean", block=3,
                                                  nodata_to_zero=False))
    grid["candidate"] = grid["built_frac"] >= 0.10
    grid.to_parquet(PROCESSED / "grid.parquet")

    area_km2 = len(grid) * h3.average_hexagon_area(H3_RES, unit="km^2")
    print(f"cells={len(grid):,}  area≈{area_km2:,.0f} km²  districts={grid.district.nunique()}")
    print(f"candidate (built-up ≥10%) cells={grid.candidate.sum():,}  "
          f"(≈{grid.candidate.sum() * h3.average_hexagon_area(H3_RES, unit='km^2'):,.0f} km²)")
    print(f"population in grid={grid['pop'].sum():,.0f}  (census 2022 Jeddah city ≈ 3.71M)")


if __name__ == "__main__":
    main()
