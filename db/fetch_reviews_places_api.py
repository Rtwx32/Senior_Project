"""A4 through the official Google Places API (New): up to 5 reviews per café, written in the format that
db/load_reviews.py checks and loads. The same request also returns Google's declared service attributes
(dine-in, takeout, outdoor seating, good for groups / children, reservable, drive-through hours), written to
data/raw/places_api_attributes.csv and read by pilot/12_cafe_types.py as declared café types.

usage (from the repository root, in your own terminal):
    $env:GOOGLE_MAPS_API_KEY = "<your key>"          PowerShell  (bash: export GOOGLE_MAPS_API_KEY=...)
    python db/fetch_reviews_places_api.py --limit 20       try 20 cafés first
    python db/fetch_reviews_places_api.py                  all cafés in pilot/inputs/a4_reviews/all_cafes.csv
    python db/fetch_reviews_places_api.py --missing-only --limit 1000
                                                           the cafés without service details, within the free
                                                           monthly cap (run again next month for the rest)
    python db/load_reviews.py data/raw/reviews_t0/reviews_places_api.csv --dry-run

The key is read from the environment only and never printed or stored. It needs the "Places API (New)" enabled
in Google Cloud. Each café is one Place Details request with the reviews field, billed under the
"Place Details Enterprise + Atmosphere" SKU; check the price and the free monthly cap on your billing page
before the full run.

What is kept per review: original text, stars, Google's relative time ("قبل شهر"). Author name, photo and
profile link come back from the API and are dropped here, before anything is written (PDPL; see
research_notes/.../legal_licensing.md Q4). The API gives at most 5 reviews, in Google's "relevance" order,
and does not return owner replies (has_owner_reply is left empty).

Resumable: cafés already in the output file are skipped, so the command can be run again after a stop.
Note: the Google Maps Platform terms restrict storing Places content such as reviews (legal_licensing.md Q1);
the project's use of Google data is the supervisor decision of plan step 0.1.
"""
import argparse
import csv
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAFES = ROOT / "pilot" / "inputs" / "a4_reviews" / "all_cafes.csv"
MISSING = ROOT / "pilot" / "inputs" / "a1_details" / "details_place_ids.csv"   # cafés without Google service details
OUT = ROOT / "data" / "raw" / "reviews_t0" / "reviews_places_api.csv"
COLS = ["place_id", "review_no", "stars", "review_text", "review_age", "has_owner_reply", "status", "collected_on"]
URL = "https://places.googleapis.com/v1/places/{}?languageCode=ar"
FIELDS = ("id,businessStatus,reviews.rating,reviews.originalText,reviews.text,reviews.relativePublishTimeDescription,"
          "dineIn,takeout,delivery,curbsidePickup,outdoorSeating,goodForGroups,goodForChildren,reservable,"
          "regularSecondaryOpeningHours")
ATTR_OUT = ROOT / "data" / "raw" / "places_api_attributes.csv"
ATTR = {"dineIn": "dine_in", "takeout": "takeout", "delivery": "delivery", "curbsidePickup": "curbside",
        "outdoorSeating": "outdoor_seating", "goodForGroups": "good_for_groups", "goodForChildren": "good_for_children",
        "reservable": "reservable"}
ATTR_COLS = ["place_id"] + list(ATTR.values()) + ["drive_through_hours", "collected_on"]
PHONE = re.compile(r"(?:\+?966|0)?5\d(?:[\s-]?\d){7}")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")


def fetch(place_id, key):
    req = urllib.request.Request(URL.format(place_id), headers={"X-Goog-Api-Key": key, "X-Goog-FieldMask": FIELDS})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return 200, json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503) and attempt < 3:
                time.sleep(2 ** attempt * 5)
                continue
            return e.code, json.loads(e.read() or b"{}")
        except urllib.error.URLError:
            if attempt < 3:
                time.sleep(2 ** attempt * 5)
                continue
            raise


def to_rows(place_id, code, body, today):
    """API response -> output rows. Only place-level and review-text fields are read."""
    if code == 404 or (code == 400 and "NOT_FOUND" in json.dumps(body)):
        return [dict(place_id=place_id, status="not_found", collected_on=today)]
    if body.get("businessStatus") == "CLOSED_PERMANENTLY":
        return [dict(place_id=place_id, status="closed", collected_on=today)]
    rows = []
    for r in body.get("reviews") or []:
        text = (r.get("originalText") or r.get("text") or {}).get("text", "")
        text = EMAIL.sub("[محذوف]", PHONE.sub("[محذوف]", " ".join(text.split())))
        if text and r.get("rating"):
            rows.append(dict(place_id=place_id, review_no=len(rows) + 1, stars=int(r["rating"]), review_text=text,
                             review_age=r.get("relativePublishTimeDescription", ""), collected_on=today))
    if not rows:
        return [dict(place_id=place_id, status="no_reviews", collected_on=today)]
    for row in rows:
        row["status"] = "ok" if len(rows) >= 5 else "fewer_than_10"
    return rows


def to_attrs(place_id, code, body, today):
    """Google's declared service attributes (place-level, no personal data); empty when Google does not say."""
    if code != 200:
        return None
    row = {"place_id": place_id, "collected_on": today}
    for k, col in ATTR.items():
        row[col] = "" if body.get(k) is None else str(bool(body[k])).lower()
    sec = [h.get("secondaryHoursType") for h in body.get("regularSecondaryOpeningHours") or []]
    row["drive_through_hours"] = "true" if "DRIVE_THROUGH" in sec else ""
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, help="only the first N cafés not yet fetched")
    ap.add_argument("--pause", type=float, default=0.1, help="seconds between requests")
    ap.add_argument("--missing-only", action="store_true",
                    help="only the cafés without Google service details (pilot/22_detail_scrape_list.py)")
    a = ap.parse_args()
    key = os.environ.get("GOOGLE_MAPS_API_KEY")
    if not key:
        sys.exit("GOOGLE_MAPS_API_KEY is not set (see the docstring)")
    with open(MISSING if a.missing_only else CAFES, encoding="utf-8-sig") as f:
        ids = [r["place_id"] for r in csv.DictReader(f)]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if OUT.exists():
        with open(OUT, encoding="utf-8-sig") as f:
            done = {r["place_id"] for r in csv.DictReader(f)}
    todo = [p for p in ids if p not in done][: a.limit]
    print(f"cafés: {len(ids)} | already fetched: {len(done)} | this run: {len(todo)}", flush=True)
    new = not OUT.exists()
    today = dt.date.today().isoformat()
    n_rev, errors = 0, 0
    new_attr = not ATTR_OUT.exists()
    with open(OUT, "a", encoding="utf-8-sig" if new else "utf-8", newline="") as f, \
            open(ATTR_OUT, "a", encoding="utf-8-sig" if new_attr else "utf-8", newline="") as fa:
        w = csv.DictWriter(f, COLS, quoting=csv.QUOTE_NONNUMERIC)
        wa = csv.DictWriter(fa, ATTR_COLS)
        if new:
            w.writeheader()
        if new_attr:
            wa.writeheader()
        for i, pid in enumerate(todo, 1):
            code, body = fetch(pid, key)
            if code in (401, 403):
                sys.exit(f"stopped: the API refused the key ({code}): {body.get('error', {}).get('message', '')}")
            if code not in (200, 400, 404):
                errors += 1
                print(f"  {pid}: HTTP {code}, skipped (re-run to retry)", flush=True)
                continue
            rows = to_rows(pid, code, body, today)
            w.writerows([{c: r.get(c, "") for c in COLS} for r in rows])
            attrs = to_attrs(pid, code, body, today)
            if attrs:
                wa.writerow(attrs)
            n_rev += sum(1 for r in rows if r.get("review_no"))
            if i % 100 == 0:
                f.flush(); fa.flush()
                print(f"  {i}/{len(todo)} cafés, {n_rev} reviews", flush=True)
            time.sleep(a.pause)
    print(f"done: {len(todo) - errors} cafés written, {n_rev} reviews, {errors} errors -> {OUT}")


if __name__ == "__main__":
    main()
