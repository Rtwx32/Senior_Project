-- Where each review comes from, and which ones are synthetic MVP demo data (pilot/15_reviews_mvp.py).
-- Synthetic rows must never feed results in the report; filter on is_synthetic = false for any analysis.
alter table google_reviews add column if not exists source text not null default 'google'
    check (source in ('google', 'google_team', 'places_api', 'manual', 'synthetic'));
alter table google_reviews add column if not exists is_synthetic boolean not null default false;
alter table google_reviews add column if not exists aspects text;      -- synthetic only: topics used to write it
alter table google_reviews add column if not exists sentiment text;    -- synthetic only: pos / neg / mix
alter table google_reviews drop constraint if exists google_reviews_synthetic_source;
alter table google_reviews add constraint google_reviews_synthetic_source
    check (is_synthetic = (source = 'synthetic'));

alter table google_review_status add column if not exists source text not null default 'google';
alter table google_review_status add column if not exists is_synthetic boolean not null default false;

-- Real reviews only, for any analysis. security_invoker keeps the table's row level security in force
-- (a plain view would run as its owner and expose the private table to the public API).
create or replace view v_reviews_real with (security_invoker = true) as
    select * from google_reviews where not is_synthetic;
