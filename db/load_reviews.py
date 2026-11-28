"""Check an A4 review file (from db/fetch_reviews_places_api.py, or collected by hand from
pilot/inputs/a4_reviews/PROMPT.md) and load it
into the Supabase tables google_reviews and google_review_status
(supabase/migrations/20261116000000_google_reviews.sql).

usage (from the repository root):
    python db/load_reviews.py data/raw/reviews_t0/reviews_batch_01.csv --dry-run     check only, no database
    python db/load_reviews.py data/raw/reviews_t0/reviews_batch_01.csv               check and load

SUPABASE_DB_URL is the connection string from Supabase > Connect > Session pooler, with your database password.
Set it in your own terminal; it is read from the environment only and never printed or stored.

The file is refused (nothing loaded) when it has a column with reviewer data, a place_id that is not in
pilot/inputs/a4_reviews/all_cafes.csv or the v3 closure set, stars outside 1-5, more than 10 reviews or a repeated review_no for one
café, an unknown status, or a review row without text. Phone numbers and e-mail addresses left inside review
texts are replaced by [محذوف] before loading. Re-loading the same file is safe: existing rows are kept.
--replace-synthetic (only for a file that is entirely synthetic): first deletes every synthetic row
(is_synthetic = true) from google_reviews and google_review_status, in the same transaction, so a regenerated
demo file replaces the old one instead of mixing with it. Real reviews are never touched.
"""
import argparse
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dburl import MISSING, db_url  # noqa: E402

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CAFES = ROOT / "pilot" / "inputs" / "a4_reviews" / "all_cafes.csv"
CLOSED_CAFES = ROOT / "data" / "interim" / "cafes_closed_google.parquet"   # closed cafés may have reviews too
COLS = ["place_id", "review_no", "stars", "review_text", "review_age", "has_owner_reply", "status", "collected_on"]
STATUS = {"ok", "fewer_than_10", "no_reviews", "not_found", "closed"}
# optional columns (20261116010000_reviews_source.sql) and their value when a file does not have them
OPTIONAL = {"source": "google", "is_synthetic": "false", "aspects": "", "sentiment": ""}
SOURCES = {"google", "google_team", "places_api", "manual", "synthetic"}
PERSONAL_COL = re.compile(r"author|reviewer|user|profile|photo|avatar|guide|اسم|مراجع|صورة", re.I)
PHONE = re.compile(r"(?:\+?966|0)?5\d(?:[\s-]?\d){7}")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def check(path):
    d = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    d.columns = [c.strip() for c in d.columns]
    errors = []
    personal = [c for c in d.columns if c not in COLS and PERSONAL_COL.search(c)]
    if personal:
        errors.append(f"columns with reviewer data: {personal}")
    missing = [c for c in COLS if c not in d.columns]
    if missing:
        errors.append(f"missing columns: {missing}")
        return d, errors, {}
    for c, default in OPTIONAL.items():
        if c not in d:
            d[c] = default
    d = d[COLS + list(OPTIONAL)].apply(lambda s: s.str.strip())
    d["is_synthetic"] = d.is_synthetic.str.lower().isin(["true", "1", "yes"])
    bad_src = sorted(set(d.source) - SOURCES)
    if bad_src:
        errors.append(f"unknown source values: {bad_src}")
    if (d.is_synthetic != d.source.eq("synthetic")).any():
        errors.append("is_synthetic must be true exactly when source is 'synthetic'")
    cafes = pd.read_csv(CAFES, dtype={"place_id": str}, encoding="utf-8-sig").set_index("place_id")
    closed_ids = set(pd.read_parquet(CLOSED_CAFES, columns=["place_id"]).place_id.dropna()) if CLOSED_CAFES.exists() else set()
    unknown = sorted(set(d.place_id) - set(cafes.index) - closed_ids)
    if unknown:
        errors.append(f"{len(unknown)} place_id not in all_cafes.csv, e.g. {unknown[:3]}")
    bad_status = sorted(set(d.status) - STATUS)
    if bad_status:
        errors.append(f"unknown status values: {bad_status}")

    rev = d[d.review_no != ""].copy()
    rev["review_no"] = pd.to_numeric(rev.review_no, errors="coerce")
    rev["stars"] = pd.to_numeric(rev.stars, errors="coerce")
    if rev.review_no.isna().any() or not rev.review_no.between(1, 10).all():
        errors.append("review_no must be 1-10 on review rows")
    if rev.stars.isna().any() or not rev.stars.between(1, 5).all():
        errors.append(f"{int((rev.stars.isna() | ~rev.stars.between(1, 5)).sum())} rows with stars outside 1-5")
    if (rev.review_text == "").any():
        errors.append(f"{int((rev.review_text == '').sum())} review rows without text")
    dup = rev.duplicated(["place_id", "review_no"])
    if dup.any():
        errors.append(f"{int(dup.sum())} repeated (place_id, review_no)")
    per = rev.groupby("place_id").size()
    if (per > 10).any():
        errors.append(f"{int((per > 10).sum())} cafés with more than 10 reviews")
    dates = pd.to_datetime(d.collected_on, format="%Y-%m-%d", errors="coerce")
    if dates.isna().any():
        errors.append(f"{int(dates.isna().sum())} rows with collected_on not in YYYY-MM-DD")

    n_pii = int(rev.review_text.str.contains(PHONE).sum() + rev.review_text.str.contains(EMAIL).sum())
    rev["review_text"] = rev.review_text.str.replace(PHONE, "[محذوف]", regex=True).str.replace(EMAIL, "[محذوف]", regex=True)
    rev["has_owner_reply"] = rev.has_owner_reply.str.lower().map({"yes": True, "no": False})
    rev["collected_on"] = pd.to_datetime(rev.collected_on, errors="coerce").dt.date
    rev["batch"] = rev.place_id.map(cafes.batch).astype("Int64")

    st = d.groupby("place_id").agg(status=("status", "first"), collected_on=("collected_on", "first"),
                                   source=("source", "first"), is_synthetic=("is_synthetic", "first"))
    st["n_reviews"] = per.reindex(st.index).fillna(0).astype(int)
    st["batch"] = st.index.map(cafes.batch).astype("Int64")
    st["collected_on"] = pd.to_datetime(st.collected_on, errors="coerce").dt.date
    mism = st[(st.status == "ok") & (st.n_reviews < 5)]          # API files hold 5, manual files 10
    summary = {"rows": len(d), "cafés": len(st), "reviews": len(rev),
               "status": st.status.value_counts().to_dict(),
               "status 'ok' with fewer than 5 reviews (warning)": len(mism),
               "phones / e-mails masked": n_pii,
               "source": d.source.value_counts().to_dict(),
               "SYNTHETIC reviews (demo only, never for results)": int(rev.is_synthetic.sum()),
               "batch cafés not in this file": None}
    batches = st.batch.dropna().unique()
    if len(batches) == 1:
        expected = set(cafes.index[cafes.batch == int(batches[0])])
        summary["batch cafés not in this file"] = len(expected - set(st.index))
    return (rev, st.reset_index()), errors, summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--replace-synthetic", action="store_true",
                    help="delete all synthetic rows first (file must be entirely synthetic)")
    a = ap.parse_args()
    data, errors, summary = check(a.file)
    if a.replace_synthetic and data and len(data) == 2 and not data[1].is_synthetic.all():
        errors.append("--replace-synthetic needs a file whose rows are all synthetic")
    for k, v in summary.items():
        print(f"{k}: {v}")
    if errors:
        print("\nREFUSED, nothing loaded:")
        for e in errors:
            print("  -", e)
        sys.exit(1)
    print("\nchecks passed")
    if a.dry_run:
        return
    url = db_url()          # environment or the private .env file (db/dburl.py)
    if not url:
        sys.exit(MISSING)
    rev, st = data
    import psycopg
    to_none = lambda v: None if pd.isna(v) else v  # noqa: E731
    with psycopg.connect(url) as con, con.cursor() as cur:
        if a.replace_synthetic:
            cur.execute("delete from google_reviews where is_synthetic")
            print(f"deleted {cur.rowcount} old synthetic reviews")
            cur.execute("delete from google_review_status where is_synthetic")
        cur.executemany(
            """insert into google_reviews (place_id, review_no, stars, review_text, review_age, has_owner_reply,
                                           batch, collected_on, source, is_synthetic, aspects, sentiment)
               values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) on conflict do nothing""",
            [(r.place_id, int(r.review_no), int(r.stars), r.review_text, r.review_age or None,
              to_none(r.has_owner_reply), to_none(r.batch), r.collected_on, r.source, bool(r.is_synthetic),
              r.aspects or None, r.sentiment or None) for r in rev.itertuples()])
        cur.executemany(
            """insert into google_review_status (place_id, status, n_reviews, batch, collected_on, source, is_synthetic)
               values (%s, %s, %s, %s, %s, %s, %s)
               on conflict (place_id, collected_on) do update set status = excluded.status,
                                                                  n_reviews = excluded.n_reviews""",
            [(r.place_id, r.status, int(r.n_reviews), to_none(r.batch), r.collected_on, r.source,
              bool(r.is_synthetic)) for r in st.itertuples()])
        cur.execute("select count(*), count(distinct place_id) from google_reviews")
        n, k = cur.fetchone()
        print(f"google_reviews now holds {n} reviews for {k} cafés")


if __name__ == "__main__":
    main()
