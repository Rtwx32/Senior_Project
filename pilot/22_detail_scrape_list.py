"""Step 22 - list the Google cafés whose service details (drive-through, laptop-friendly, family, outdoor seating ...)
Google has not given us yet, as Apify input for one more detail scrape (same settings as the A1 round).

Why: café types are only reliable when Google declares the attributes (12_cafe_types.py). Models on the other
signals do not reach 80% precision for most types (21_type_inference.py; a learned name model, as in the POI
literature, raised AUC only slightly). So the best fix is the declared data itself for the remaining cafés.

Run from pilot/ after 12_cafe_types.py:  python 22_detail_scrape_list.py
Outputs (pilot/inputs/a1_details/)
  details_part1.json ...   Apify input for compass/crawler-google-places, one file per account (<= PART cafés)
  details_place_ids.csv     place_id, name, district, part
After the run, save each output as data/raw/google_t0/<member>/A1_details_partN_<date>.json and rerun 02b, 12, 21:
the A1 records (inputPlaceId) are read automatically and their additionalInfo fills the declared types.
"""
import json
import os

os.environ["PIPELINE_VERSION"] = "v3"

import pandas as pd                 # noqa: E402

from config import INTERIM, ROOT    # noqa: E402

OUT = ROOT / "pilot" / "inputs" / "a1_details"
PART = 640                          # about what one free account covered in A1 (637 per part)


def main():
    c = pd.read_parquet(INTERIM / "cafes_typed.parquet")
    todo = c[c.place_id.notna() & ~c.has_details].drop_duplicates("place_id").sort_values(["district", "name"])
    todo = todo.reset_index(drop=True)
    todo["part"] = todo.index // PART + 1
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("details_part*.json"):
        old.unlink()
    for p, g in todo.groupby("part"):
        inp = {"searchStringsArray": [f"place_id:{pid}" for pid in g.place_id],
               "language": "ar", "maxCrawledPlacesPerSearch": 1, "scrapePlaceDetailPage": True,
               "maxReviews": 0, "maxImages": 0, "scrapeReviewsPersonalData": False}
        json.dump(inp, open(OUT / f"details_part{p}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    todo[["place_id", "name", "district", "part"]].to_csv(OUT / "details_place_ids.csv", index=False,
                                                          encoding="utf-8-sig")
    print(f"{len(todo)} Google cafés without service details -> {todo.part.nunique()} input files in {OUT}")


if __name__ == "__main__":
    main()
