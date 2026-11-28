"""Shared paths and constants for the Jeddah café site-suitability pilot."""
import os
from pathlib import Path

# Pipeline version, chosen with the PIPELINE_VERSION environment variable:
#   v1 (default) open café layer (Overture + Foursquare), the pilot
#   v2           open layer + SP1 Google cafés (02c_merge_sp1.py); results go to *_v2 folders
#   v3           open layer + Google t0 scan, Apify A1/A2 (02b_merge_google.py); results go to *_v3 folders
VERSION = os.environ.get("PIPELINE_VERSION", "v1")

# Analysis grid: H3 resolution 9 (~0.105 km² per cell, ~174 m edge) and trade-area decay σ (m).
# Both can be changed through the environment for the sensitivity runs (13_sensitivity.py); a
# non-default value gets its own grid file and output folders, e.g. tables_v3_res8, tables_v3_sigma750.
H3_RES = int(os.environ.get("H3_RES", 9))
TRADE_SIGMA_M = float(os.environ.get("TRADE_SIGMA_M", 1000))   # Gaussian distance-decay sigma
_GRID_TAG = "" if H3_RES == 9 else f"_res{H3_RES}"
_SUFFIX = ("" if VERSION == "v1" else f"_{VERSION}") + _GRID_TAG + (
    "" if TRADE_SIGMA_M == 1000 else f"_sigma{int(TRADE_SIGMA_M)}")

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
GRID = ROOT / "data" / "processed" / f"grid{_GRID_TAG}.parquet"   # shared by all versions
PROCESSED = ROOT / "data" / f"processed{_SUFFIX}"
FIG = ROOT / "outputs" / f"figures{_SUFFIX}"
TAB = ROOT / "outputs" / f"tables{_SUFFIX}"
MAPS = ROOT / "outputs" / f"maps{_SUFFIX}"
for p in (RAW, INTERIM, GRID.parent, PROCESSED, FIG, TAB, MAPS):
    p.mkdir(parents=True, exist_ok=True)

# Café layer the model learns from
CAFES = INTERIM / {"v1": "cafes_open.parquet", "v2": "cafes_combined.parquet",
                   "v3": "cafes_google.parquet"}[VERSION]
# v3 learns only from cafés with a Google rating (decision of 2026-11-28; RATED_ONLY=0 restores the full layer).
# 02b_merge_google.py writes the full layer to cafes_google_all.parquet either way.
RATED_ONLY = VERSION == "v3" and os.environ.get("RATED_ONLY", "1") == "1"
# Closed cafés for the closure test: Foursquare (02_cafes.py); v3 adds Google A1 closures
CLOSED = INTERIM / ("cafes_closed_google.parquet" if VERSION == "v3" else "cafes_closed.parquet")

# Jeddah bounding box (lon/lat) used for all open-data extracts
BBOX = dict(xmin=39.05, ymin=21.25, xmax=39.35, ymax=21.85)

# Metric CRS for distances/areas: UTM zone 37N
CRS_M = "EPSG:32637"
CRS_LL = "EPSG:4326"

# Overture release used for every Overture extract (pinned for reproducibility)
OVERTURE_RELEASE = "2026-09-23.1"

# Kernel bandwidth (m) for café kernel density and trade-area decay
KDE_BANDWIDTH_M = 1000
TRADE_RADIUS_M = 3 * TRADE_SIGMA_M   # truncation radius for trade-area / Huff sums (3 km at σ = 1 km)
HUFF_BETA = 2.0               # distance-decay exponent (gravity model)

# Spatial cross-validation block size (m)
CV_BLOCK_M = 4000
N_FOLDS = 5
SEED = 42
