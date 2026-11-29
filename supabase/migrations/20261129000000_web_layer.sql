-- Web layer for the public site (web/): what the interface reads, already computed by the models.
-- Filled by db/build_web_layer.py, which also writes the same rows to web/public/data/*.json (the site's offline copy).
--
-- Team decision (2026-11-29): the site shows each café's Google rating, a per-district summary of what reviews praise
-- and complain about, and a few short real review quotes. Never reviewer names, photos or profiles.
-- Synthetic demo reviews only ever appear as a summary flagged is_synthetic = true, never as quotes.

-- One row per candidate H3 cell: general and per-type suitability, and the three strongest SHAP reasons.
create table if not exists web_cells (
    h3            text primary key,
    district      text,
    lat           double precision not null,
    lon           double precision not null,
    suitability   double precision,   -- calibrated probability (XGBoost + isotonic), 0..1
    rank_pct      double precision,   -- percentile of the raw score among candidate cells, 0..1
    p_drive       double precision,   -- out-of-fold type models (12_cafe_types.py), 0..1
    p_study       double precision,
    p_seating     double precision,
    cafes         integer,            -- rated cafés in the cell
    pop           double precision,   -- WorldPop 2025 residents in the cell
    reasons_pos   text,               -- 'feature:shap|feature:shap|feature:shap'  (pushes the score up)
    reasons_neg   text                -- same, pushes the score down
);
create index if not exists web_cells_district_idx on web_cells (district);

-- One row per district: reasons (mean SHAP over its best 20 % cells) and per-type suitability percentiles.
create table if not exists web_districts (
    name            text primary key,
    reasons_pos     text,
    reasons_neg     text,
    pct_drive       double precision,
    pct_study       double precision,
    pct_seating     double precision,
    n_drive         integer,           -- cafés of each type (a café can have several types)
    n_study         integer,
    n_seating       integer,
    n_quick         integer,
    n_typed         integer,           -- cafés whose type is known
    rating_mean     double precision,  -- mean Google rating of its rated open cafés
    rating_n        integer
);

-- Review analysis per district and aspect (saved NLP models, 19/20_nlp_*.py).
create table if not exists web_review_aspects (
    district      text not null,
    aspect        text not null,      -- المشروبات / المأكولات / الخدمة / الجلسات / الاسعار
    is_synthetic  boolean not null,
    n             integer not null,
    positive      integer not null,
    negative      integer not null,
    neutral       integer not null,
    primary key (district, aspect, is_synthetic)
);

-- A few short real quotes per district (no reviewer data).
create table if not exists web_review_quotes (
    id          serial primary key,
    district    text not null,
    cafe        text,
    stars       smallint,
    aspect      text,
    sentiment   text,
    text        text not null
);
create index if not exists web_review_quotes_district_idx on web_review_quotes (district);

-- Public café list for the map: names, places, types and the Google rating (team decision above).
create table if not exists web_cafes (
    cafe_id        integer primary key,
    name           text,
    district       text,
    lat            double precision not null,
    lon            double precision not null,
    place_id       text,
    types          text,              -- 'drive,study,seating,quick'
    rating         double precision,
    reviews_count  integer
);
create index if not exists web_cafes_district_idx on web_cafes (district);

do $$
declare t text;
begin
  foreach t in array array['web_cells', 'web_districts', 'web_review_aspects', 'web_review_quotes', 'web_cafes']
  loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists %I on %I', t || '_read', t);
    execute format('create policy %I on %I for select to anon, authenticated using (true)', t || '_read', t);
  end loop;
end $$;
grant select on web_cells, web_districts, web_review_aspects, web_review_quotes, web_cafes to anon, authenticated;
