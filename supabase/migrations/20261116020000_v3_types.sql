-- Pipeline v3 in the app database: Google-merged café layer (02b_merge_google.py), café types
-- (12_cafe_types.py), per-type district status and a small metadata table. Filled by db/load_supabase.py.
--
-- Public (anon read) like the other app tables: café names, location, district, source and type only.
-- Google ratings and review counts stay in the private google_places table (join on place_id server-side).

alter table cafes add column if not exists place_id   text;      -- Google place ID (v3), null for open-data-only cafés
alter table cafes add column if not exists cafe_type  text;      -- primary type, or 'غير محدد'
alter table cafes add column if not exists is_drive   boolean;   -- type flags; a café can have several
alter table cafes add column if not exists is_quick   boolean;
alter table cafes add column if not exists is_study   boolean;
alter table cafes add column if not exists is_seating boolean;
create index if not exists cafes_place_idx on cafes (place_id);
comment on column cafes.sources is 'v1: fsq / overture / fsq+overture; v3: open:<sources>, open+google:<sources>, google_t0, fsq_closed, google_t0_closed';

-- Per type and district (methodology eq. 18-20). status is 'وصف المعروض فقط' when the type has too few cells
-- or failed the temporal test; otherwise فرصة / متوازن / مشبّع / غير ملائم.
create table if not exists district_type_status (
    district           text not null,
    cafe_type          text not null,
    suitability        double precision,
    suitability_pct    double precision,
    cafes_of_type      integer,
    expected_of_type   double precision,
    saturation_si      double precision,
    status             text,
    primary key (district, cafe_type)
);

-- What is loaded: pipeline version, load time, headline validation numbers
create table if not exists pipeline_meta (
    key    text primary key,
    value  text
);

do $$
declare t text;
begin
  foreach t in array array['district_type_status', 'pipeline_meta']
  loop
    execute format('alter table %I enable row level security', t);
    execute format('drop policy if exists %I on %I', t || '_read', t);
    execute format('create policy %I on %I for select to anon, authenticated using (true)', t || '_read', t);
  end loop;
end $$;
grant select on district_type_status, pipeline_meta to anon, authenticated;
