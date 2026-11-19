"""Load Apify Google Maps results (A1 closure status, A2 city scan) into the Supabase table google_places.

usage (from the repository root):
    python db/load_google_places.py data/raw/google_t0/superAsiim/<file>.json --run A1_part1_2026-11-07 --task A1
    python db/load_google_places.py <file>.json --run ... --task A2 --dry-run      count only, no database

SUPABASE_DB_URL is the connection string from Supabase > Connect > Session pooler, with your database password.
Set it in your own terminal; it is read from the environment only and never printed or stored.
Re-running the same file and run label is safe: rows already loaded are skipped.
Reviewer personal data is never loaded (only place-level fields are read).
"""
import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dburl import MISSING, db_url  # noqa: E402

# A place is a café when Google's MAIN category is one of these (bakeries, supermarkets and restaurants that
# merely sell coffee are excluded). When a place was scraped more than once, its most recent scrape decides.
CAFE_CATS = ("كافيه", "مقهى", "متجر القهوة", "محمصة قهوة", "مقهى للشيشة/الأرجيلة", "مقهى لشرب الشاي", "كشك لبيع القهوة",
             "مقهى إسبرسو", "مقهى مشروبات الشيكولاتة", "شاي الحليب اللؤلؤي", "مقهى فني", "مقهى تقليدي")
SYNC_CAFE = """with latest as (
                 select distinct on (place_id) place_id, coalesce(category, '') = any(%s) cafe
                 from google_places order by place_id, scraped_at desc nulls last, run_label desc)
               update google_places g set is_cafe = l.cafe from latest l
               where g.place_id = l.place_id and g.is_cafe is distinct from l.cafe"""
SQL = """insert into google_places (place_id, run_label, task, title, category, categories, is_cafe, permanently_closed,
           temporarily_closed, rating, reviews_count, address, neighborhood, scraped_at, geom)
         values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                 case when %s::float8 is null then null else ST_SetSRID(ST_MakePoint(%s, %s), 4326) end)
         on conflict (place_id, run_label) do nothing"""


def rows(items, run, task):
    seen = set()
    for p in items:
        pid = p.get("placeId")
        if not pid or pid in seen:
            continue
        seen.add(pid)
        cats = [c for c in (p.get("categories") or []) if isinstance(c, str)]
        cat = p.get("categoryName") if isinstance(p.get("categoryName"), str) else None
        loc = p.get("location") or {}
        lng, lat = loc.get("lng"), loc.get("lat")
        yield (pid, run, task, p.get("title"), cat, cats, cat in CAFE_CATS,
               p.get("permanentlyClosed"), p.get("temporarilyClosed"), p.get("totalScore"), p.get("reviewsCount"),
               p.get("address"), p.get("neighborhood"), p.get("scrapedAt"), lng, lng, lat)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--run", required=True, help="run label, e.g. A1_part1_2026-11-07")
    ap.add_argument("--task", required=True, choices=["A1", "A2"])
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    data = list(rows(json.load(open(a.file, encoding="utf-8")), a.run, a.task))
    print(f"places: {len(data)} | cafés: {sum(r[6] for r in data)} | permanently closed: {sum(bool(r[7]) for r in data)}")
    if a.dry_run:
        return
    url = db_url()          # environment or the private .env file (db/dburl.py)
    if not url:
        sys.exit(MISSING)
    import psycopg
    with psycopg.connect(url) as con, con.cursor() as cur:
        cur.executemany(SQL, data)
        cur.execute(SYNC_CAFE, (list(CAFE_CATS),))   # keep one café flag per place across all runs
        cur.execute("select count(*) from google_places where run_label = %s", (a.run,))
        print(f"rows in google_places for {a.run}: {cur.fetchone()[0]}")


if __name__ == "__main__":
    main()
