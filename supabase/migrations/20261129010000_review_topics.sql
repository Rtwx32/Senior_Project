-- Detailed review topics (pilot/27_review_topics.py): noise, parking, cleanliness, waiting, work & study, music,
-- air conditioning, space, families, view & decor, shisha & smoking, crowding. Keywords find the topic in a clause,
-- the saved MARBERT sentiment model (or a polar cue) gives its direction. Filled by db/build_web_layer.py.

create table if not exists web_review_topics (
    district      text not null,
    topic         text not null,      -- key, e.g. 'noise'; names in web_topic_info
    is_synthetic  boolean not null,   -- true = from the synthetic demo reviews (display only)
    n             integer not null,   -- reviews mentioning the topic
    positive      integer not null,
    negative      integer not null,
    neutral       integer not null,
    primary key (district, topic, is_synthetic)
);

-- Topic names and how well the method did on the hand-checked test sample.
create table if not exists web_topic_info (
    topic              text primary key,
    name_ar            text not null,
    name_en            text not null,
    checked            integer,          -- clauses in the test sample
    topic_precision    double precision, -- share of checked mentions that really are about the topic
    polarity_accuracy  double precision, -- share with the right direction
    shown_in_app       boolean not null default true,
    note               text
);

do $$
declare t text;
begin
  foreach t in array array['web_review_topics', 'web_topic_info']
  loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists %I on %I', t || '_read', t);
    execute format('create policy %I on %I for select to anon, authenticated using (true)', t || '_read', t);
  end loop;
end $$;
grant select on web_review_topics, web_topic_info to anon, authenticated;

-- v2 (2026-11-29): what the site shows per district, already decided by the rules in db/build_web_layer.py
-- (likes: >= 8 mentions and >= 60 % positive; complaints: >= 4 negative mentions and >= 30 % negative), and the quotes
-- now point at the claim they support.
create table if not exists web_review_insights (
    district      text not null,
    kind          text not null check (kind in ('like', 'complaint')),
    rank          smallint not null,
    topic         text not null,
    n             integer not null,
    positive      integer not null,
    negative      integer not null,
    is_synthetic  boolean not null,
    primary key (district, kind, topic, is_synthetic)
);
alter table web_review_quotes add column if not exists topic text;
alter table web_review_quotes add column if not exists kind text;
alter table web_review_insights enable row level security;
drop policy if exists web_review_insights_read on web_review_insights;
create policy web_review_insights_read on web_review_insights for select to anon, authenticated using (true);
grant select on web_review_insights to anon, authenticated;
