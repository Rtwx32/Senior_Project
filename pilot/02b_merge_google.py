"""Step 2b - merge the Google Maps t0 scan (Apify A1 + A2) into the open café layer.

A1 re-scraped the team's known place IDs, so it carries the closure status (permanentlyClosed) and
popular times. A2 scanned the city by region with café search terms, so it finds cafés the open layer
misses. Both are read from every JSON under data/raw/google_t0/<member>/.

Rules
  - café = Google primary category in CAFE_CATS (the team list of db/load_google_places.py: cafés, coffee shops,
    tea and bubble-tea shops, roasteries, traditional and hookah cafés); bakeries, restaurants and sweets are out,
    and the NOT_CAFE name filter of 02_cafes.py is applied too
  - inside the Jeddah governorate polygon only
  - one record per placeId (latest scrape wins; popular times taken from whichever record has them)
  - Google-vs-Google: two place IDs within MATCH_M with agreeing names are one café (most reviews kept)
  - Google-vs-open: same café when within MATCH_M and names agree (names.py, Arabic or Latin), as in 02c
      open on Google, matched     -> the open café gets place_id, rating, reviews, category, popular times
      open on Google, unmatched   -> new row (source_layer google_t0)
      closed on Google, matched   -> the open-layer café is removed from the layer and counted as closed,
                                     unless an operating Google place also matched it
      closed on Google, unmatched -> closed set
  - temporarily closed places are neither positives nor closures (status unknown)
  - Google rows have no opening date (created = NaT), so they count as undated in the temporal test

Inputs
  data/raw/google_t0/*/*.json                     Apify Google Maps scraper output (A1, A2)
  data/interim/cafes_open.parquet                 from 02_cafes.py
  data/interim/cafes_closed.parquet               from 02_cafes.py (Foursquare closures)
  data/raw/overture_governorate_jeddah.parquet, overture_districts_jeddah.parquet   from 01a_places.py
Outputs
  data/interim/google_t0_places.parquet           every Google place read (cafés and non-cafés), one per placeId
  data/interim/cafes_google.parquet               café layer for PIPELINE_VERSION=v3: since 2026-11-28 only cafés
                                                  with a Google rating (config.RATED_ONLY)
  data/interim/cafes_closed_google.parquet        closures for the v3 closure test (rated Google closures when
                                                  RATED_ONLY)
  data/interim/cafes_google_all.parquet, cafes_closed_google_all.parquet   the full layers, before that filter
  outputs/tables_v3/google_merge_summary.csv
  outputs/tables_v3/google_scan_coverage.csv      places per file and search term; flags searches that
                                                  probably hit the scraper's per-search cap

Run from pilot/:  python 02b_merge_google.py   then   PIPELINE_VERSION=v3 python 03_grid.py ... 08_recommend.py
"""
import importlib
import json
import os
import re

os.environ["PIPELINE_VERSION"] = "v3"         # this step only builds the v3 layer

import geopandas as gpd                        # noqa: E402
import numpy as np                             # noqa: E402
import pandas as pd                            # noqa: E402
from scipy.spatial import cKDTree              # noqa: E402
from shapely import wkb                        # noqa: E402

from config import RATED_ONLY, CRS_LL, INTERIM, RAW, TAB   # noqa: E402
from names import name_score                   # noqa: E402

sp1 = importlib.import_module("02c_merge_sp1")
NOT_CAFE = importlib.import_module("02_cafes").NOT_CAFE

MATCH_M = 50
MIN_RATIO = 60
CAFE_CATS = {   # the Arabic list is the team's list in db/load_google_places.py (one café definition everywhere)
    "كافيه", "مقهى", "متجر القهوة", "محمصة قهوة", "مقهى للشيشة/الأرجيلة", "مقهى لشرب الشاي", "كشك لبيع القهوة",
    "مقهى إسبرسو", "مقهى مشروبات الشيكولاتة", "شاي الحليب اللؤلؤي", "مقهى فني", "مقهى تقليدي",
    "cafe", "café", "coffee shop", "espresso bar", "coffee roasters", "coffee stand", "tea house", "coffee store",
}
CAP_HINT = 400          # a search term returning a round count >= this probably stopped at the scraper cap


def read_scan():
    """All Apify JSON files -> one row per record, plus a coverage table per file and search term."""
    recs, cov = [], []
    for f in sorted((RAW / "google_t0").glob("*/*.json")):
        items = json.load(open(f, encoding="utf-8"))
        task = "A1" if items and all(x.get("inputPlaceId") for x in items) else "A2"
        member = f.parent.name
        terms = pd.Series([x.get("searchString") for x in items]).value_counts()
        if task == "A1":
            cov.append(dict(file=f.name, member=member, task=task, search="place IDs", places=len(items)))
        for t, n in (terms.items() if task == "A2" else []):
            cov.append(dict(file=f.name, member=member, task=task, search=t, places=int(n),
                            likely_capped=bool(n >= CAP_HINT and n % 100 == 0)))
        for x in items:
            loc = x.get("location") or {}
            hist = x.get("popularTimesHistogram") or {}
            occ = [h.get("occupancyPercent") for day in hist.values() for h in (day or [])
                   if h.get("occupancyPercent") is not None]
            recs.append(dict(
                place_id=x.get("placeId"), name=x.get("title"), category=x.get("categoryName"),
                categories=[c for c in (x.get("categories") or []) if isinstance(c, str)],
                lat=loc.get("lat"), lon=loc.get("lng"),
                permanently_closed=bool(x.get("permanentlyClosed")),
                temporarily_closed=bool(x.get("temporarilyClosed")),
                rating=x.get("totalScore"), reviews=x.get("reviewsCount"),
                neighborhood_google=x.get("neighborhood"),
                popular_mean=np.mean(occ) if occ else np.nan, popular_peak=max(occ) if occ else np.nan,
                scraped_at=pd.to_datetime(x.get("scrapedAt"), errors="coerce", utc=True),
                task=task, file=f.name, member=member))
    return pd.DataFrame(recs), pd.DataFrame(cov)


def one_per_place(r):
    """Latest scrape per placeId; popular times from any record that has them."""
    r = r.dropna(subset=["place_id"]).sort_values("scraped_at")
    pop = r.dropna(subset=["popular_mean"]).groupby("place_id")[["popular_mean", "popular_peak"]].last()
    tasks = r.groupby("place_id")["task"].agg(lambda s: "+".join(sorted(set(s))))
    p = r.groupby("place_id").last().drop(columns=["popular_mean", "popular_peak", "task"])
    return p.join(pop).join(tasks).reset_index()


def is_cafe(p):
    cat = p.category.fillna("").str.strip().str.lower()
    return cat.isin(CAFE_CATS) & ~p.name.fillna("").apply(lambda s: bool(NOT_CAFE.search(s)))


def in_jeddah(g):
    gov = pd.read_parquet(RAW / "overture_governorate_jeddah.parquet")
    poly = gpd.GeoSeries(gov["wkb"].apply(lambda b: wkb.loads(bytes(b))), crs=CRS_LL).union_all()
    return g.within(poly).values


def attach_districts(g):
    """District name per café (name_en too when the districts extract has it)."""
    dist = pd.read_parquet(RAW / "overture_districts_jeddah.parquet")
    cols = {"name": "district", "name_en": "district_en"}
    dist = gpd.GeoDataFrame(dist[[c for c in cols if c in dist]].rename(columns=cols),
                            geometry=dist["wkb"].apply(lambda b: wkb.loads(bytes(b))), crs=CRS_LL)
    j = gpd.sjoin(g, dist, how="left", predicate="within").drop(columns="index_right")
    return j[~j.index.duplicated()]


def dedupe_google(c, log):
    """Two place IDs within MATCH_M with agreeing names are one café; keep the one with most reviews."""
    c = c.sort_values("reviews", ascending=False, na_position="last").reset_index(drop=True)
    drop = set()
    for i, j in sorted(cKDTree(np.c_[c.x, c.y]).query_pairs(MATCH_M)):
        if i not in drop and j not in drop and name_score(c.name.iat[i], c.name.iat[j]) >= MIN_RATIO:
            drop.add(j)
    log["Google: same café under two place IDs (dropped)"] = len(drop)
    return c.drop(index=sorted(drop)).reset_index(drop=True)


def best_match(src, dst):
    """For each src row, the best-named dst row within MATCH_M; -1 when names do not agree."""
    tree = cKDTree(np.c_[dst.x, dst.y])
    out = []
    for (x, y), nm in zip(np.c_[src.x, src.y], src.name):
        cand = [(name_score(nm, dst.name.iat[i]), -np.hypot(dst.x.iat[i] - x, dst.y.iat[i] - y), i)
                for i in tree.query_ball_point((x, y), MATCH_M)]
        r, negd, i = max(cand) if cand else (0, np.nan, -1)
        out.append((i if r >= MIN_RATIO else -1, r, -negd))
    return pd.DataFrame(out, columns=["dst_idx", "name_ratio", "match_m"], index=src.index)


def main():
    log = {}
    raw, cov = read_scan()
    log["Google records read (A1 + A2)"] = len(raw)
    log["  of which A1 (known place IDs)"] = int(raw.task.eq("A1").sum())
    log["  of which A2 (city scan)"] = int(raw.task.eq("A2").sum())
    p = one_per_place(raw)
    log["unique place IDs"] = len(p)
    p = p.dropna(subset=["lat", "lon"])
    p["is_cafe"] = is_cafe(p)
    g = sp1.to_metric(p)
    p["in_jeddah"] = in_jeddah(g)
    pd.DataFrame(g.drop(columns="geometry").assign(is_cafe=p.is_cafe, in_jeddah=p.in_jeddah)).to_parquet(
        INTERIM / "google_t0_places.parquet")
    log["not a café by Google category (dropped)"] = int((~p.is_cafe).sum())
    log["café outside Jeddah governorate (dropped)"] = int((p.is_cafe & ~p.in_jeddah).sum())

    c = g[p.is_cafe.values & p.in_jeddah.values].copy()
    c.loc[c.rating.isna() | c.reviews.fillna(0).eq(0), ["rating", "reviews"]] = np.nan
    log["Google cafés in Jeddah"] = len(c)
    log["  permanently closed"] = int(c.permanently_closed.sum())
    log["  temporarily closed (left out of both sets)"] = int((c.temporarily_closed & ~c.permanently_closed).sum())
    c = c[~(c.temporarily_closed & ~c.permanently_closed)]
    g_open = dedupe_google(c[~c.permanently_closed], log)
    g_closed = c[c.permanently_closed].reset_index(drop=True)
    log["Google operating cafés (deduplicated)"] = len(g_open)

    op = sp1.to_metric(sp1.open_layer())
    log["open layer cafés (02_cafes.py)"] = len(op)
    mo, mc = best_match(g_open, op), best_match(g_closed, op)
    hit = g_open.join(mo)[mo.dst_idx >= 0].sort_values("match_m").drop_duplicates("dst_idx")
    log["Google operating matched to open layer"] = int((mo.dst_idx >= 0).sum())
    log["Google operating new (not in open layer)"] = int((mo.dst_idx < 0).sum())

    # Google closures that are open-layer cafés -> drop them from the layer, unless Google also
    # lists an operating place that matched the same open café (relocation or branch)
    gone = set(mc.dst_idx[mc.dst_idx >= 0]) - set(hit.dst_idx)
    log["open-layer cafés Google says are closed (removed)"] = len(gone)

    keep = ["place_id", "rating", "reviews", "category", "popular_mean", "popular_peak"]
    op = op.join(hit.set_index("dst_idx")[keep])
    op["source_layer"] = np.where(op.place_id.notna(), "open+google:", "open:") + op.sources.astype(str)
    # reverse direction: the matching above pairs each Google café with one open café, so a second
    # open-data record of the same café (same name within MATCH_M of a Google café) stays behind; drop it
    rest = op[op.place_id.isna() & ~op.index.isin(gone)]
    dup = rest.index[best_match(rest, g_open).dst_idx.values >= 0]
    log["open-data duplicates of a Google café (dropped)"] = len(dup)
    op = op.drop(index=sorted(gone | set(dup)))
    new = g_open[mo.dst_idx.values < 0][["name", "lon", "lat", "x", "y"] + keep].copy()
    new["source_layer"] = "google_t0"
    new["created"] = pd.NaT
    comb = pd.concat([op.drop(columns=["geometry", "sources"]), new], ignore_index=True)
    comb = attach_districts(gpd.GeoDataFrame(comb, geometry=gpd.points_from_xy(comb.lon, comb.lat), crs=CRS_LL))
    comb = pd.DataFrame(comb.drop(columns="geometry"))
    comb.to_parquet(INTERIM / "cafes_google_all.parquet")
    log["v3 café layer, all sources"] = len(comb)
    if RATED_ONLY:   # keep cafés Google shows with a rating (reviews is NaN when Google shows no review)
        comb = comb[comb.reviews.notna()].reset_index(drop=True)
        log["  left out: no Google rating (open-data only, or 0 reviews)"] = log["v3 café layer, all sources"] - len(comb)
    comb.to_parquet(INTERIM / "cafes_google.parquet")
    log["v3 café layer"] = len(comb)
    log["  with Google rating/reviews"] = int(comb.reviews.notna().sum())
    log["  with popular times"] = int(comb.popular_mean.notna().sum())
    log["  with an opening date (Foursquare)"] = int(comb.created.notna().sum())

    # closure set: Foursquare closures + Google closures, the same café counted once
    fsq = pd.read_parquet(INTERIM / "cafes_closed.parquet")
    fsq["source_layer"] = "fsq_closed"
    gc = g_closed[["name", "lon", "lat", "x", "y", "place_id"]].copy()
    gc["source_layer"] = "google_t0_closed"
    if len(gc) and len(fsq):
        both = best_match(gc, fsq)
        log["Google closures already in Foursquare closures"] = int((both.dst_idx >= 0).sum())
        gc = gc[both.dst_idx.values < 0]
    # a Google closure whose name matches an operating café within MATCH_M is a relocation, not a closure
    reloc = best_match(gc, comb).dst_idx.values >= 0
    log["Google closures with an operating same-name café within 50 m (dropped)"] = int(reloc.sum())
    closed = pd.concat([fsq, gc[~reloc]], ignore_index=True)
    closed.to_parquet(INTERIM / "cafes_closed_google_all.parquet")
    if RATED_ONLY:   # Google closures whose last record still shows a rating
        rated_ids = set(c.place_id[c.rating.notna() & c.reviews.fillna(0).gt(0)])
        log["closure set, all sources"] = len(closed)
        closed = closed[closed.place_id.isin(rated_ids)].reset_index(drop=True)
    closed.to_parquet(INTERIM / "cafes_closed_google.parquet")
    log["v3 closure set (Foursquare + Google)"] = len(closed)

    cov.to_csv(TAB / "google_scan_coverage.csv", index=False, encoding="utf-8-sig")
    capped = cov[cov.get("likely_capped", pd.Series(False, index=cov.index)).fillna(False).astype(bool)]
    log["A2 searches that probably hit the per-search cap"] = len(capped)
    summ = pd.DataFrame(list(log.items()), columns=["step", "n"])
    summ.to_csv(TAB / "google_merge_summary.csv", index=False, encoding="utf-8-sig")
    print(summ.to_string(index=False))
    if len(capped):
        print("\nA2 searches that probably stopped at the scraper cap (coverage incomplete there):")
        print(capped[["file", "search", "places"]].to_string(index=False))
    print("\nsource mix:\n", comb.source_layer.str.split(":").str[0].value_counts().to_string())


if __name__ == "__main__":
    main()
