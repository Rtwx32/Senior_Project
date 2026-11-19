"""Load everything into Supabase with one command: pipeline outputs, Google places, reviews.

usage (from the repository root):
    python db/load_all.py --dry-run      check every file, no database
    python db/load_all.py                load into the database in SUPABASE_DB_URL

Steps, in order (each is one of the existing loaders, run as-is):
  1. db/load_supabase.py       districts, rents, cafés, cells, scores, café types, pipeline_meta (public tables)
  2. db/load_google_places.py  every Apify file in data/raw/google_t0/<member>/*.json (private table google_places);
                               A1 = files whose every place came from a place-ID search, the rest A2 (same rule as
                               pilot/02b_merge_google.py); run label = file name (the first A1 file, the raw Apify
                               export of 2026-11-07, is labelled A1_part1_2026-11-07)
  3. db/load_reviews.py        real team reviews in data/raw/reviews_t0/*.csv (local only, kept out of git), then the
                               labelled synthetic demo reviews data/synthetic/reviews_synthetic.csv (is_synthetic = true),
                               which replace the synthetic rows already in the database (--replace-synthetic)

Every loader is safe to repeat: step 1 empties and refills its tables, step 2 and the real reviews skip rows
already loaded, and the synthetic reviews are replaced as a whole.
A file refused by its loader's checks stops the run, so nothing after it is loaded.
SUPABASE_DB_URL: from the environment or the private file .env (db/dburl.py); it is never printed.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from dburl import MISSING, db_url  # noqa: E402
DB = ROOT / "db"


def run(args, dry):
    cmd = [sys.executable, *map(str, args)] + (["--dry-run"] if dry else [])
    print("\n>>", " ".join(str(a.relative_to(ROOT)) if isinstance(a, Path) else a for a in args), flush=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    env.setdefault("PIPELINE_VERSION", "v3")
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


def google_files():
    for f in sorted((ROOT / "data" / "raw" / "google_t0").glob("*/*.json")):
        items = json.load(open(f, encoding="utf-8"))
        task = "A1" if items and all(x.get("inputPlaceId") for x in items) else "A2"
        label = "A1_part1_2026-11-07" if f.stem.startswith("dataset_crawler") else f.stem
        yield f, label, task


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    dry = ap.parse_args().dry_run
    if not dry and not db_url():
        sys.exit(MISSING)

    run([DB / "load_supabase.py"], dry)
    files = list(google_files())
    for f, label, task in files:
        run([DB / "load_google_places.py", f, "--run", label, "--task", task], dry)
    real = sorted((ROOT / "data" / "raw" / "reviews_t0").glob("*.csv"))
    if not real:
        print("\nno real review files in data/raw/reviews_t0 (normal on GitHub: they are kept out of git)")
    for f in real:
        run([DB / "load_reviews.py", f], dry)
    # the synthetic demo file is regenerated from time to time: replace the old synthetic rows, never mix versions
    run([DB / "load_reviews.py", ROOT / "data" / "synthetic" / "reviews_synthetic.csv", "--replace-synthetic"], dry)
    print(f"\n{'checked' if dry else 'loaded'}: pipeline tables, {len(files)} Google files, "
          f"{len(real)} real + 1 synthetic review file")


if __name__ == "__main__":
    main()
