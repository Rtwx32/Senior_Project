"""Shared paths and constants for the Jeddah café site-suitability pilot."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
FIG = ROOT / "outputs" / "figures"
TAB = ROOT / "outputs" / "tables"
MAPS = ROOT / "outputs" / "maps"
for p in (RAW, INTERIM, PROCESSED, FIG, TAB, MAPS):
    p.mkdir(parents=True, exist_ok=True)

# Jeddah bounding box (lon/lat) used for all open-data extracts
BBOX = dict(xmin=39.05, ymin=21.25, xmax=39.35, ymax=21.85)

# Metric CRS for distances/areas: UTM zone 37N
CRS_M = "EPSG:32637"
CRS_LL = "EPSG:4326"

# Analysis grid: H3 resolution 9 (~0.105 km² per cell, ~174 m edge)
H3_RES = 9

# Overture release used for every Overture extract (pinned for reproducibility)
OVERTURE_RELEASE = "2026-09-23.1"

# Kernel bandwidth (m) for café kernel density and trade-area decay
KDE_BANDWIDTH_M = 1000
TRADE_SIGMA_M = 1000          # Gaussian distance-decay sigma for trade-area features
TRADE_RADIUS_M = 3000         # truncation radius for trade-area / Huff sums
HUFF_BETA = 2.0               # distance-decay exponent (gravity model)

# Spatial cross-validation block size (m)
CV_BLOCK_M = 4000
N_FOLDS = 5
SEED = 42
