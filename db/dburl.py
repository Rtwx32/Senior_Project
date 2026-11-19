"""Where the loaders find the database connection string (SUPABASE_DB_URL).

Order: the environment variable SUPABASE_DB_URL, then the private file .env at the repository root
(one line:  SUPABASE_DB_URL=postgresql://...). .env is in .gitignore, so it never goes to GitHub;
see .env.example. The value is never printed.

    python db/dburl.py      check that the connection works (prints the table row counts, not the link)
"""
import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


def db_url():
    url = os.environ.get("SUPABASE_DB_URL")
    if url:
        return url.strip()
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            key, sep, value = line.strip().partition("=")
            if sep and key.strip() == "SUPABASE_DB_URL":
                return value.strip().strip('"').strip("'") or None
    return None


MISSING = ("SUPABASE_DB_URL is not set: put it in the file .env at the repository root "
           "(see .env.example) or set it in your terminal")


def check():
    import psycopg
    url = db_url()
    if not url:
        raise SystemExit(MISSING)
    source = "environment" if os.environ.get("SUPABASE_DB_URL") else ".env"
    tables = ["districts", "district_rent", "cafes", "cells", "district_scores", "district_type_status",
              "pipeline_meta", "google_places", "google_reviews", "google_review_status"]
    with psycopg.connect(url, connect_timeout=15) as con, con.cursor() as cur:
        print(f"connected (link read from {source})")
        for t in tables:
            cur.execute(f"select count(*) from {t}")
            print(f"  {t:22s} {cur.fetchone()[0]:>7,}")


if __name__ == "__main__":
    check()
