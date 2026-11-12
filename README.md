# Interpretable café site-suitability for Jeddah

Senior project (data science). The repository holds a working pilot of the methodology: open data → H3 grid →
features → XGBoost suitability model with spatial validation → opportunity/saturation scores →
district recommender with Arabic SHAP explanations, plus an Arabic review (aspect/sentiment) feasibility test.

The full methodology (Arabic) is in `methodology/`.

## Setup

```bash
py -3.11 -m venv .venv
.venv/Scripts/python -m pip install -r requirements.txt
```

The NLP step additionally needs PyTorch (CUDA build) and `transformers`.

## Run the pipeline (from `pilot/`)

| Step | Script | Output |
|---|---|---|
| 1a | `01a_places.py` | Overture places + district polygons, WorldPop 2025 national file, Foursquare OS Places (needs `HF_TOKEN`) (`data/raw/`) |
| 1 | `01_acquire.py` | Overture roads/buildings, ESA WorldCover, Copernicus DEM, WorldPop crop (`data/raw/`) |
| 2 | `02_cafes.py` | deduplicated open café layer + closed-café validation set |
| 3 | `03_grid.py` | H3 res-9 grid with built-up share, population, elevation |
| 4 | `04_features.py` | trade-area features, POI densities, distances, Huff capture, labels |
| 5 | `05_model.py` | model comparison (random vs spatial CV), Zhao-protocol replication, SHAP |
| 6 | `06_opportunity.py` | expected café counts, supply gap, saturation index, district table |
| 7 | `07_validation.py`, `07b_survival_weight.py` | temporal back-test, closure test, ablation |
| 8 | `08_recommend.py --budget 100000 --area 100 --type specialty` | top-5 districts + map |
| 9 | `09_nlp_feasibility.py` | Arabic aspect/sentiment benchmark |
| 10 | `10_figures.py` | report figures |

Foursquare OS Places is gated on Hugging Face: accept its terms with your own account, create a read
token and set `HF_TOKEN` before running `01a_places.py` (see its docstring). Without the token the
Overture and WorldPop files are still downloaded and step 2 waits for `fsq_places_jeddah.parquet`.

## Database (Supabase)

`supabase/migrations/` holds the PostgreSQL + PostGIS schema of the project database: districts, district
rents, cafés, H3 cells with model outputs, district scores and an overview view, all read-only for the app.
It can be pasted into the Supabase SQL editor, or applied by the Supabase GitHub integration.
`db/load_supabase.py` fills the tables from the pipeline outputs; set `SUPABASE_DB_URL` in your own terminal
first (see its docstring) and try `--dry-run` without it. Only open-data layers are loaded.

## Data and licences

Overture Maps (CDLA-Permissive-2.0 / ODbL for roads, buildings, divisions), Foursquare OS Places (Apache-2.0),
WorldPop 2025 (CC BY 4.0), ESA WorldCover 2021 (CC BY 4.0), Copernicus DEM GLO-30,
REGA rental indicators (Saudi Open Data licence), Al-Dossari (2025) Arabic café reviews (CC BY 4.0).
No Google Maps content is used in training or validation.
