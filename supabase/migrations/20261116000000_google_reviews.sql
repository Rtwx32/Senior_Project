-- Google Maps review texts for the A4 round (up to 10 newest reviews with text per café).
-- No reviewer data: no name, photo, profile link, review count or local-guide badge (PDPL, see
-- research_notes/.../legal_licensing.md Q4). Personal names / phones inside texts are replaced by [محذوف].
-- Kept private like google_places: row level security on and no read policy.
-- Filled by db/load_reviews.py from data/raw/reviews_t0/reviews_batch_XX.csv.
create table if not exists google_reviews (
    place_id         text not null,
    review_no        smallint not null check (review_no between 1 and 10),   -- 1 = newest
    stars            smallint not null check (stars between 1 and 5),
    review_text      text not null,
    review_age       text,                    -- as shown by Google, e.g. 'قبل 3 أشهر'
    has_owner_reply  boolean,
    batch            smallint,
    collected_on     date not null,
    primary key (place_id, review_no, collected_on)
);
create index if not exists google_reviews_place_idx on google_reviews (place_id);
alter table google_reviews enable row level security;

-- One row per café and collection day: ok / fewer_than_10 / no_reviews / not_found / closed
create table if not exists google_review_status (
    place_id      text not null,
    status        text not null check (status in ('ok', 'fewer_than_10', 'no_reviews', 'not_found', 'closed')),
    n_reviews     smallint not null,
    batch         smallint,
    collected_on  date not null,
    primary key (place_id, collected_on)
);
alter table google_review_status enable row level security;
