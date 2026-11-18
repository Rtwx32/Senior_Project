"""Step 17 - the A4 café list: every Google café of the v3 layer, for review collection.

Order: the 300 cafés of the type-labelling sample (outputs/tables_v3/type_label_sample.csv) first, then the
rest by district and name. Batches of 400. Links use the place ID only, so the file stays small.

Run from pilot/ after 02b_merge_google.py and 12_cafe_types.py, and before 15_reviews_mvp.py:
    python 17_a4_cafe_list.py
Outputs (pilot/inputs/a4_reviews/)
    all_cafes.csv          batch, row (1..N over the whole list), place_id, name, district, maps_url
    batch_01.csv ...       the same rows split by batch, row numbered within the batch
Re-running after the café layer changes renumbers the list; finish or restart any collection in progress.
"""
import os

os.environ["PIPELINE_VERSION"] = "v3"

import pandas as pd                 # noqa: E402

from config import CAFES, ROOT, TAB  # noqa: E402

OUT = ROOT / "pilot" / "inputs" / "a4_reviews"
BATCH = 400


def main():
    c = pd.read_parquet(CAFES)
    c = c[c.place_id.notna()].drop_duplicates("place_id")
    sample = pd.read_csv(TAB / "type_label_sample.csv", encoding="utf-8-sig").place_id
    c["prio"] = (~c.place_id.isin(sample)).astype(int)
    c = c.sort_values(["prio", "district", "name"]).reset_index(drop=True)
    c["batch"] = c.index // BATCH + 1
    c["maps_url"] = "https://www.google.com/maps/place/?q=place_id:" + c.place_id
    out = c[["batch", "place_id", "name", "district", "maps_url"]].copy()
    out.insert(1, "row", range(1, len(out) + 1))
    for old in OUT.glob("batch_*.csv"):
        old.unlink()
    out.to_csv(OUT / "all_cafes.csv", index=False, encoding="utf-8-sig")
    for b, g in out.groupby("batch"):
        g.assign(row=range(1, len(g) + 1)).to_csv(OUT / f"batch_{b:02d}.csv", index=False, encoding="utf-8-sig")
    print(f"{len(out)} cafés in {out.batch.nunique()} batches; first {int((c.prio == 0).sum())} are the labelling sample")


if __name__ == "__main__":
    main()
