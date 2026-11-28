"""Step 14 - completeness of the v3 café layer (plan step 4.1).

Checks
  1. May 2026 survey (t-1, data/existing/Jeddah_Super_Scan_20260505_2238.xlsx, 1,249 Google cafés with place IDs):
     how many the Nov 2026 scan (t0) found again, how many are now permanently or temporarily closed, how many
     are in the v3 layer (by place ID, or within 50 m with an agreeing name), and how many t0 never returned
  2. Open data vs Google: share of each source confirmed by the other
  3. Starbucks: branches in the v3 layer against the plan's floor of 48 official branches (>= 90% expected)
  4. Scan coverage: A2 searches that probably hit the scraper's per-search cap (from 02b_merge_google.py)
  5. Districts: cafés per district from each source, to show where Google added most

Run from pilot/ after 02b_merge_google.py:  python 14_completeness.py
Outputs: outputs/tables_v3/completeness_t0.csv, completeness_by_district.csv
"""
import importlib
import os
import re

os.environ["PIPELINE_VERSION"] = "v3"

import numpy as np                 # noqa: E402
import pandas as pd                # noqa: E402

from config import INTERIM, ROOT, TAB  # noqa: E402

m02b = importlib.import_module("02b_merge_google")
sp1 = importlib.import_module("02c_merge_sp1")

MAY = ROOT / "data" / "existing" / "Jeddah_Super_Scan_20260505_2238.xlsx"
STARBUCKS = re.compile(r"starbucks|ستاربكس|ستار بكس", re.I)
STARBUCKS_OFFICIAL_MIN = 48


def main():
    rows = []
    add = lambda k, v, note="": rows.append(dict(check=k, value=v, note=note))  # noqa: E731
    places = pd.read_parquet(INTERIM / "google_t0_places.parquet")
    layer = pd.read_parquet(INTERIM / "cafes_google_all.parquet")   # full layer: completeness is about every source

    # 1. May survey
    may = pd.read_excel(MAY)
    may["place_id"] = may["رابط خرائط جوجل"].str.extract(r"query_place_id=([\w-]+)")[0]
    may = may.rename(columns={"اسم الكافي": "name", "Latitude": "lat", "Longitude": "lon"}).dropna(subset=["lat", "lon"])
    may = may.drop_duplicates("place_id")
    add("May 2026 survey cafés (unique place IDs)", len(may))
    t0 = places.set_index("place_id")
    found = may.place_id.isin(t0.index)
    add("  found again in the Nov 2026 scan", int(found.sum()), f"{found.mean():.1%}")
    st = t0.reindex(may.place_id[found])
    add("  now permanently closed (May -> Nov)", int(st.permanently_closed.sum()),
        f"{st.permanently_closed.mean():.1%} of those found, in about 6 months")
    add("  now temporarily closed", int((st.temporarily_closed & ~st.permanently_closed).sum()))
    add("  not returned by the Nov scan", int((~found).sum()),
        "not in A1 lists and not reached by A2 (capped or missing regions)")
    in_layer_id = may.place_id.isin(layer.place_id.dropna())
    mm = sp1.to_metric(may)
    near = m02b.best_match(mm, layer).dst_idx.values >= 0
    in_layer = in_layer_id.values | near
    open_now = ~may.place_id.isin(t0.index[t0.permanently_closed | t0.temporarily_closed]).values
    add("  May cafés still operating that are in the v3 layer", int((in_layer & open_now).sum()),
        f"{(in_layer & open_now).sum() / open_now.sum():.1%} of the {open_now.sum()} not known to be closed")

    # 2. open data vs Google
    src = layer.source_layer.str.split(":").str[0]
    n_open = int(src.isin(["open", "open+google"]).sum())
    n_google = int(src.isin(["google_t0", "open+google"]).sum())
    both = int(src.eq("open+google").sum())
    add("v3 layer cafés", len(layer))
    add("  open-data cafés confirmed by Google", both, f"{both / n_open:.1%} of {n_open} open-data cafés")
    add("  Google cafés already in open data", both, f"{both / n_google:.1%} of {n_google} Google cafés")
    add("  open-data only (not seen by Google)", int(src.eq("open").sum()),
        "may be closed, renamed, or in areas the scan did not finish")

    # 3. Starbucks
    sb = layer[layer.name.fillna("").str.contains(STARBUCKS)]
    add("Starbucks branches in the v3 layer", len(sb),
        f"plan floor {STARBUCKS_OFFICIAL_MIN} official branches; "
        f"{min(len(sb) / STARBUCKS_OFFICIAL_MIN, 1):.0%} of the floor (official list not yet in the repo)")

    # 4. scan coverage
    cov = pd.read_csv(TAB / "google_scan_coverage.csv")
    capped = cov[cov.get("likely_capped", False).fillna(False).astype(bool)]
    add("A2 searches probably stopped at the per-search cap", len(capped),
        "; ".join(f"{f.split('_2026')[0]}/{s}" for f, s in zip(capped.file, capped.search)))
    a2 = sorted({f.split("_2026")[0] for f in cov.file[cov.task == "A2"]})
    add("A2 region files present", len(a2), ", ".join(a2))

    res = pd.DataFrame(rows)
    res.to_csv(TAB / "completeness_t0.csv", index=False, encoding="utf-8-sig")
    print(res.to_string(index=False))

    # 5. per district
    by = layer.assign(src=src).groupby(["district", "src"]).size().unstack(fill_value=0)
    by["total"] = by.sum(axis=1)
    by["google_share_new"] = by.get("google_t0", 0) / by.total
    by.sort_values("total", ascending=False).reset_index().to_csv(
        TAB / "completeness_by_district.csv", index=False, encoding="utf-8-sig")
    print("\ndistricts where Google added the largest share of cafés:")
    print(by[by.total >= 20].sort_values("google_share_new", ascending=False).head(10).round(2).to_string())


if __name__ == "__main__":
    main()
