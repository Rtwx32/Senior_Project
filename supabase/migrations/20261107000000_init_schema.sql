-- Supabase / PostgreSQL schema for the Jeddah café site-suitability project.
-- Supabase migration (supabase/migrations). Also runs as is in the Supabase SQL editor. Safe to re-run:
-- tables are dropped and rebuilt empty, then filled by db/load_supabase.py from the pipeline outputs.
--
-- Only open-data layers are loaded (Overture, Foursquare OS Places, WorldPop, REGA). Google Maps /
-- Apify data and review texts are deliberately left out of this database.

create extension if not exists postgis;

drop view if exists v_district_overview;
drop table if exists district_scores, cells, cafes, rent_quarterly, district_rent, districts cascade;

-- Jeddah districts (Overture divisions, from OSM, ODbL) -----------------------------------------
create table districts (
    district_id  serial primary key,
    name         text not null unique,          -- Arabic name, matches REGA spellings
    name_en      text,
    km2          double precision,
    geom         geometry(MultiPolygon, 4326) not null
);
create index districts_geom_idx on districts using gist (geom);

-- Shop rent per district (REGA detailed indicator, commercial / shop) ---------------------------
create table district_rent (
    name                  text primary key,     -- district name, '__CITY__' = Jeddah fallback
    rent_sar_m2_year      integer not null,     -- mean of quarters with >= 5 contracts
    contracts_12m         integer,
    quarters_used         integer,
    period                text,
    source                text
);

create table rent_quarterly (
    name          text not null,                -- REGA district name (some have no polygon)
    quarter       text not null,                -- e.g. 'Q1-2026'
    avg_rent      double precision,             -- SAR / m² / year
    contracts     integer not null,
    primary key (name, quarter)
);

-- Cafés (open layer: Overture + Foursquare, deduplicated by 02_cafes.py) ------------------------
create table cafes (
    cafe_id      serial primary key,
    name         text,
    status       text not null check (status in ('open', 'closed')),
    sources      text,                          -- 'fsq', 'overture' or 'fsq+overture'
    created      date,                          -- Foursquare date_created (not the opening date)
    district     text,
    geom         geometry(Point, 4326) not null
);
create index cafes_geom_idx on cafes using gist (geom);
create index cafes_district_idx on cafes (district);

-- H3 resolution-9 cells with model outputs (03_grid.py ... 06_opportunity.py) -------------------
create table cells (
    h3                 text primary key,
    district           text,
    candidate          boolean,                 -- built-up share >= 10 %
    built_frac         double precision,
    population         double precision,
    cafes              integer,
    suitability_raw    double precision,        -- XGBoost score, used for ranking
    suitability        double precision,        -- isotonic-calibrated probability, shown to users
    expected_cafes     double precision,        -- Poisson count model, rescaled to the city total
    saturation_si      double precision,        -- observed / expected in the trade area
    geom               geometry(Point, 4326) not null
);
create index cells_geom_idx on cells using gist (geom);
create index cells_district_idx on cells (district);

-- District table used by the recommender (08_recommend.py district_table) -----------------------
create table district_scores (
    name               text primary key,
    cells              integer,
    suitability        double precision,        -- mean raw score of the best 20 % built-up cells
    suitability_pct    double precision,        -- percentile rank among districts (0–1)
    cafes              integer,
    expected_cafes     double precision,
    saturation_si      double precision,
    saturation         text check (saturation in ('منخفض', 'متوازن', 'مرتفع')),
    lat                double precision,
    lon                double precision
);

-- One view for the app: score + rent (district rent, else the city average) --------------------
create view v_district_overview as
select s.*,
       coalesce(r.rent_sar_m2_year, c.rent_sar_m2_year)            as rent_sar_m2_year,
       case when r.name is null then 'تقدير: متوسط جدة' else 'REGA (الحي)' end as rent_source
from district_scores s
left join district_rent r on r.name = s.name
cross join (select rent_sar_m2_year from district_rent where name = '__CITY__') c;

-- Row level security: everyone (the app's anon key) may read, nobody may write through the API.
-- Writes happen only through db/load_supabase.py with the database password.
do $$
declare t text;
begin
  foreach t in array array['districts', 'district_rent', 'rent_quarterly', 'cafes', 'cells', 'district_scores']
  loop
    execute format('alter table %I enable row level security', t);
    execute format('create policy %I on %I for select to anon, authenticated using (true)', t || '_read', t);
  end loop;
end $$;
alter view v_district_overview set (security_invoker = true);

-- Explicit read-only grants, so the schema works when "Automatically expose new tables" is off.
grant usage on schema public to anon, authenticated;
grant select on districts, district_rent, rent_quarterly, cafes, cells, district_scores, v_district_overview
    to anon, authenticated;
