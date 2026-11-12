-- Google Maps places collected through Apify (A1 closure status, A2 city scan).
-- Kept private: row level security on and no read policy, so the app's anon key cannot read it.
-- Filled by db/load_google_places.py.
create table if not exists google_places (
    place_id            text not null,
    run_label           text not null,            -- e.g. 'A1_part1_2026-11-07'
    task                text not null check (task in ('A1', 'A2')),
    title               text,
    category            text,
    categories          text[],
    is_cafe             boolean not null,         -- café / coffee / tea / roastery category
    permanently_closed  boolean,
    temporarily_closed  boolean,
    rating              double precision,
    reviews_count       integer,
    address             text,
    neighborhood        text,
    scraped_at          timestamptz,
    geom                geometry(Point, 4326),
    primary key (place_id, run_label)
);
create index if not exists google_places_geom_idx on google_places using gist (geom);
alter table google_places enable row level security;
