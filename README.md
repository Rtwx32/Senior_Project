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
| 1c | `01c_osm_cafe_tags.py` | OpenStreetMap café tags (drive-through, takeaway, outdoor seating; ODbL) used as declared café types (`data/raw/osm_cafes_jeddah.csv`) |
| 2 | `02_cafes.py` | deduplicated open café layer + closed-café validation set |
| 2b | `02b_merge_google.py` | v3 layer: open layer + Google t0 scan (Apify A1/A2 in `data/raw/google_t0/`), Google closures added to the closure set, scan-coverage table |
| 3 | `03_grid.py` | H3 res-9 grid with built-up share, population, elevation |
| 4 | `04_features.py` | trade-area features, POI densities, distances, Huff capture, labels |
| 5 | `05_model.py` | model comparison (random vs spatial CV), Zhao-protocol replication, SHAP |
| 6 | `06_opportunity.py` | expected café counts, supply gap, saturation index, district table |
| 7 | `07_validation.py`, `07b_survival_weight.py` | temporal back-test, closure test, ablation |
| 8 | `08_recommend.py --budget 100000 --area 100 --type specialty` | top-5 districts + map |
| 9 | `09_nlp_feasibility.py` | Arabic aspect/sentiment benchmark |
| 10 | `10_figures.py` | report figures |
| 11 | `11_english.py` | English copies of the output tables |
| 12 | `12_cafe_types.py` | v3: café types (drive-through, quick, study, seating), supply per district, per-type models and temporal test (H6), 300-café manual-labelling sheet |
| 13 | `13_sensitivity.py` | v3: reruns 03–06 at H3 resolution 8 and σ = 0.75 / 1.5 km; spatial AUC and top-10 district stability |
| 14 | `14_completeness.py` | v3: coverage against the May 2026 survey, open data vs Google, Starbucks, capped A2 searches |
| 15 | `15_reviews_mvp.py` | MVP demo review layer: the team's real reviews where cafés match, **synthetic** reviews (labelled `is_synthetic`, `source = synthetic`) for all other cafés — demo only, never for report results |
| 16 | `16_review_labels.py make` / `collect` | blind manual labelling of 300 Jeddah reviews (aspect + sentiment): `labeller_01_main.xlsx` (all 300, one labeller) and `labeller_02_agreement.xlsx` (60 of them for a second labeller, Cohen's κ) in `data/interim/review_labels/`; `collect` reports κ and writes `data/interim/jeddah_reviews_labeled.csv` |
| 17 | `17_a4_cafe_list.py` | A4 review-collection list from the v3 layer (`pilot/inputs/a4_reviews/`) |
| 18 | `18_type_accuracy.py` | type classifier vs the team's manual labels (those labels proved unusable; see the type doc) |
| 19 | `19_nlp_jeddah.py` | review NLP: Riyadh -> Jeddah transfer, Riyadh + Jeddah 5-fold CV, district complaint/praise summary |
| 20 | `20_nlp_improve.py` | NLP accuracy experiments (star weak labels, class weights, domain-adaptive pretraining, self-training, ensembles); keeps the best model per task |
| 21 | `21_type_inference.py` | infers café types for Google cafés without declared services, only where held-out precision >= 0.80; shown as "(متوقع)", never used to train type models |
| 22 | `22_detail_scrape_list.py` | Apify input (A1 settings) for the 1,833 Google cafés without service details, so their types become declared rather than inferred |
| 23 | `23_model_tuning.py` | nested spatial-CV hyper-parameter search for the main XGBoost (and model ensembles); writes `data/processed_v3/xgb_params.json` only if the paired-bootstrap gain CI is above 0, then 05/07/13 use it |
| 24 | `24_nlp_ensemble.py` | seed and multi-model ensembles for the review models; replaces a model only if its Jeddah CV macro-F1 is higher (none did) |
| 25 | `25_competitor_ratings.py` | do competitors' Google ratings help when the target counts only rated cafés? (no: gain +0.003, CI includes 0); run on the full layer before the rated-only switch |
| 26 | `26_rescore_demo_reviews.py` | scores the regenerated synthetic demo reviews with the saved review models (demo summary only) |
| 27 | `27_review_topics.py` | review topics per clause (v2): the 5 classic aspects (drinks, food, service, prices, seating & space) plus noise & music, waiting, cleanliness, work & study, families, view & decor, shisha & smoking, AC, parking, crowding. Dialect keywords find the topic; a cue word or the saved MARBERT gives the tone. Rules fixed on development checks (`review_topics_check_dev*.csv`), measured on fresh hand-checked samples never used to write them (`test2`, `test3`: 268 clauses): topic precision 0.981, tone 0.962 (`review_topics_precision.csv`). `db/build_web_layer.py` turns it into at most 3 likes (>= 8 mentions, >= 65 % positive) and 3 complaints (>= 4 negative, >= 35 %) per district, each backed by quotes with an explicit cue, matching stars and no names |

Pipeline versions are chosen with the `PIPELINE_VERSION` environment variable (see `pilot/config.py`):
`v1` open data only (default), `v2` open + SP1 cafés (`02c_merge_sp1.py`), `v3` open + Google t0 scan
(`02b_merge_google.py`). Steps 04 onwards read the matching café layer and write to `*_v2` / `*_v3` folders.

Foursquare OS Places is gated on Hugging Face: accept its terms with your own account, create a read
token and set `HF_TOKEN` before running `01a_places.py` (see its docstring). Without the token the
Overture and WorldPop files are still downloaded and step 2 waits for `fsq_places_jeddah.parquet`.

## Database (Supabase)

`supabase/migrations/` holds the PostgreSQL + PostGIS schema of the project database: districts, district
rents, cafés, H3 cells with model outputs, district scores and an overview view, all read-only for the app.
It can be pasted into the Supabase SQL editor, or applied by the Supabase GitHub integration.
Run the migrations in file-name order:

| Migration | Adds |
|---|---|
| `20261107000000_init_schema.sql` | districts, rents, cafés, cells, district scores (public read). Re-running it empties these tables |
| `20261108140535_google_places.sql` | `google_places`: raw Apify A1/A2 places (private) |
| `20261116000000_google_reviews.sql` | `google_reviews`, `google_review_status` (private) |
| `20261116010000_reviews_source.sql` | review `source` / `is_synthetic`, view `v_reviews_real` |
| `20261116020000_v3_types.sql` | café `place_id` and type columns, `district_type_status`, `pipeline_meta` (public read) |

Set `SUPABASE_DB_URL` in your own terminal first (see the loaders' docstrings); every loader has `--dry-run`.

| Loader | Fills |
|---|---|
| `db/load_supabase.py` | districts, rents, cafés, cells, scores, type status, metadata; pipeline **v3** by default (`PIPELINE_VERSION=v1` for the pilot) |
| `db/load_google_places.py` | `google_places`, one Apify file per run |
| `db/load_reviews.py` | `google_reviews`: real files from `data/raw/reviews_t0/`, synthetic demo file `data/synthetic/reviews_synthetic.csv` |

**Everything at once:** `python db/load_all.py` (add `--dry-run` to check only) runs the three loaders below for every file.

**From GitHub:** `.github/workflows/supabase-load.yml` applies pending migrations and runs `db/load_all.py`
on every push to `main` that changes the loaded data (or by hand: Actions > *Load data into Supabase* > Run workflow).
It needs the repository secret `SUPABASE_DB_URL` (session pooler URI); without it the job only does a dry run.
Real review texts are not loaded from GitHub (kept out of git); the synthetic demo reviews and Google files are.

Since 2026-11-28 the v3 café layer itself is rated-only (`config.RATED_ONLY`): 4,258 open and 147 closed cafés,
each with a Google rating and reviews. The model learns from that layer; cells whose only cafés were unverified
are left out of training (`label_unknown`). The full layer is kept in `data/interim/cafes_google_all.parquet`.

Google ratings, review counts and review texts stay in the private tables; the public tables hold names,
locations, districts, sources and types only.

## Website (web/) and live model API (api/)

Public site: **https://jeddah-cafes.netlify.app** (React + Vite, Arabic/English, light/dark). It reads the database live
through the Supabase anon key (read-only tables) and falls back to the snapshot in `web/public/data/` when Supabase is
unreachable. Pages: home (scroll story), *ابدأ التحليل* (budget → area → type → region, then top-5 districts, exact spots
with Google Maps links, SHAP reasons, nearby rated cafés, review praise/complaints, compare, PDF), *خريطة جدة*
(click any point for its score and reasons) and *النموذج* (metrics, honest limits, review analyser).

| Piece | What it does |
|---|---|
| `supabase/migrations/20261129000000_web_layer.sql` | public tables `web_cells`, `web_districts`, `web_review_aspects`, `web_review_quotes`, `web_cafes` |
| `supabase/migrations/20261129010000_review_topics.sql` | `web_review_topics` (detailed topics per district) and `web_topic_info` (names + test precision) |
| `db/build_web_layer.py` | computes them from the saved v3 models (SHAP per cell, per-type scores, review aspects, quotes), loads Supabase, then exports the same rows to `web/public/data/*.json` (+ the TF-IDF review models as `nlp_tfidf.json`) |
| `pilot/12_cafe_types.py` | now also saves the per-cell out-of-fold type scores (`data/processed_v3/type_cell_predictions.parquet`) |
| `api/main.py` | FastAPI: `/analyze` (fine-tuned MARBERT), `/explain` and `/point` (live XGBoost + SHAP). The site uses it when it runs on localhost or `VITE_API_URL` is set; otherwise the TF-IDF model runs in the browser |

```bash
python db/build_web_layer.py                          # after any pipeline change
.venv/Scripts/python -m uvicorn api.main:app --port 8000
cd web && npm install && npm run dev                  # web/.env.local: VITE_SUPABASE_URL, VITE_SUPABASE_ANON_KEY
npm run build                                         # dist/ is what Netlify serves
```

Review quotes are real team reviews only (no reviewer data; quotes naming a person are dropped). Districts without
enough real reviews show a summary of the synthetic demo reviews, always labelled «بيانات تجريبية».

## Data and licences

Overture Maps (CDLA-Permissive-2.0 / ODbL for roads, buildings, divisions), Foursquare OS Places (Apache-2.0),
WorldPop 2025 (CC BY 4.0), ESA WorldCover 2021 (CC BY 4.0), Copernicus DEM GLO-30,
REGA rental indicators (Saudi Open Data licence), Al-Dossari (2025) Arabic café reviews (CC BY 4.0).
Pipeline v1 uses no Google Maps content; v2 and v3 add Google Maps cafés collected by the team (SP1, Apify t0 scan).
