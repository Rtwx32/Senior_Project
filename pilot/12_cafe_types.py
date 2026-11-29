"""Step 12 - café types: classify the v3 café layer, describe supply per district, and test a
suitability model per type (methodology section 2.10, equations 18-20; plan steps 9a.1-9a.8).

Types (definitions in methodology/تعريف أنواع الكافيهات.md), checked in this order for the primary type:
  drive    درايف ثرو        Google "خدمة الطلب أثناء القيادة", or a drive word in the name
  quick    سريع/تيك أواي     coffee-kiosk category, kiosk/express/stand words, takeout without dine-in, "زيارة سريعة"
  study    مذاكرة/عمل        "مناسب للعمل على الكمبيوتر المحمول", or Wi-Fi/students together with "هادئ", or study words
  seating  جلسات/عائلي       family / children / groups / outdoor / rooftop / table service / reservations, or lounge words
A café can be several types at once (team decision, Nov 2026): column `types` lists all that apply, e.g.
"درايف ثرو + جلسات/عائلي"; "بدون صفة خاصة" when Google lists the café's services and none applies, "غير معروف" when
there is no evidence. `type` keeps the first type in the order above for older readers. For cafés with Google
details the flags are Google's own declared attributes; for the rest they come from the name only. There is no
manual accuracy check (dropped by the team, Nov 2026).

Evidence. Google detail fields (additionalInfo) exist only for places whose detail page was scraped (mostly
A1), so a café without them is "unknown", not "not this type". The models therefore use as negatives only
cells with no café, or cells whose cafés all have Google details and none of this type.

Per type k (on the v3 grid and features, same spatial-block CV as 05_model.py):
  (18) y_c^k = 1[N_c^k >= 1],   P_c^k out-of-fold;   S_d^k = mean P^k of the district's best 20% cells
  (19) SI_d^k = (Σ N_c^k + 0.5) / (Σ μ_c^k + 0.5),  μ^k from an out-of-fold Poisson model
  (20) status: «غير ملائم» if pct(S_d^k) < 0.7, else «فرصة» SI < 0.8, «مشبّع» SI > 1.2, «متوازن» between
  temporal test: model trained on cafés dated before 2022 (Foursquare), scored on cells that gained a café of
  type k in 2022-25, compared with the general model trained the same way (hypothesis H6)
A type with fewer than MIN_CELLS positive cells, or that fails the temporal test, is shown as supply only.

Run from pilot/:  python 12_cafe_types.py      (needs 02b_merge_google.py and the v3 steps 04-06)
Outputs
  data/interim/cafes_typed.parquet
  outputs/tables_v3/type_counts.csv, district_type_mix.csv, model_by_type.csv,
  validation_temporal_by_type.csv, district_type_status.csv,
  type_label_sample.csv     300 cafés for the manual accuracy check (plan step 9a.3), column type_manual empty
"""
import importlib
import json
import os
import re

os.environ["PIPELINE_VERSION"] = "v3"

import h3                                      # noqa: E402
import numpy as np                             # noqa: E402
import pandas as pd                            # noqa: E402
from sklearn.model_selection import GroupKFold  # noqa: E402

from config import CAFES, GRID, H3_RES, INTERIM, N_FOLDS, PROCESSED, RAW, SEED, TAB  # noqa: E402

val = importlib.import_module("07_validation")
rec = importlib.import_module("08_recommend")

TYPES = {"drive": "درايف ثرو", "quick": "سريع/تيك أواي", "study": "مذاكرة/عمل", "seating": "جلسات/عائلي"}
NO_TYPE = "بدون صفة خاصة"      # Google lists the café's services and none of the four types applies
UNKNOWN = "غير معروف"          # no Google details and nothing in the name
MIN_CELLS = 500         # methodology 2.10: fewer positive cells -> merge or describe supply only
MIN_NEW = 30             # temporal test needs at least this many new type-k cells to be read
OPT = {  # Google additionalInfo option -> flag
    "خدمة الطلب أثناء القيادة": "drive_thru", "الجلوس داخل المكان": "dine_in", "طعام سفري": "takeout",
    "زيارة سريعة": "quick_visit", "مناسب للعمل على الكمبيوتر المحمول": "laptop", "Wi-Fi": "wifi",
    "اتصال Wi-Fi مجاني": "wifi", "هادئ": "quiet", "طلاب جامعيون": "students", "مناسب للعائلة": "family",
    "مناسب للأطفال": "kids", "مجموعات": "groups", "أماكن جلوس في الهواء الطلق": "outdoor",
    "خدمة المائدة": "table", "يقبل الحجوزات": "reservations", "أماكن جلوس على السطح": "rooftop",
}
NAME = {
    "drive": re.compile(r"درايف|درايڤ|\bdrive", re.I),
    "quick": re.compile(r"كشك|kiosk|اكسبرس|إكسبرس|express|to ?go|تو ?قو|ستاند|\bstand\b|كوخ|truck|عربة|كرفان|"
                        r"كارافان|caravan|كبينة|booth", re.I),
    "study": re.compile(r"ستدي|study|مكتبة|library|cowork|كوورك|work ?space|ورك ?سبيس", re.I),
    "seating": re.compile(r"لاونج|lounge|جلسات|حديقة|garden|تراس|terrace|استراحة|عائل|family", re.I),
}


def google_details():
    """Per placeId: option flags from the most recent record that has additionalInfo."""
    rows = []
    for f in sorted((RAW / "google_t0").glob("*/*.json")):
        for x in json.load(open(f, encoding="utf-8")):
            info = x.get("additionalInfo")
            if not x.get("placeId") or not info:
                continue
            flags = {v: False for v in set(OPT.values())}
            for items in info.values():
                for it in items or []:
                    for k, v in it.items():
                        if k in OPT and v is True:
                            flags[OPT[k]] = True
                        if k == "الجلوس داخل المكان" and v is False:
                            flags["no_dine_in"] = True
            rows.append(dict(place_id=x["placeId"], scraped_at=x.get("scrapedAt"), **flags))
    d = pd.DataFrame(rows).sort_values("scraped_at").drop_duplicates("place_id", keep="last")
    d["no_dine_in"] = d.get("no_dine_in", False)
    return d.drop(columns="scraped_at").fillna(False).set_index("place_id")


def osm_flags(c):
    """Declared service tags from OpenStreetMap (01c_osm_cafe_tags.py), matched to the layer by name within 50 m.
    drive_through=yes/only -> drive; drive_through=only, takeaway=only, or no seating at all -> quick;
    outdoor_seating=yes -> seating (as Google's outdoor-seating flag). internet_access alone is not 'study' (the
    Google rule needs a quiet place too), and 'no' tags are not used to rule a type out."""
    out = pd.DataFrame(False, index=c.index, columns=["osm_drive", "osm_quick", "osm_seating", "osm_any"])
    path = RAW / "osm_cafes_jeddah.csv"
    if not path.exists():
        return out
    m02b = importlib.import_module("02b_merge_google")
    sp1 = importlib.import_module("02c_merge_sp1")
    o = pd.read_csv(path, encoding="utf-8-sig")
    o = o[o[["drive_through", "takeaway", "outdoor_seating", "indoor_seating"]].notna().any(axis=1)]
    om = sp1.to_metric(o.assign(name=o.name.fillna(o.name_en)).dropna(subset=["name"]).reset_index(drop=True))
    dst = c[["name", "x", "y"]].reset_index(drop=True)
    hit = m02b.best_match(om, dst)
    if "name_en" in om:                                  # try the English name where the main name did not match
        alt = om.assign(name=om.name_en)
        alt_hit = m02b.best_match(alt[alt.name.notna()], dst)
        miss = hit.dst_idx.lt(0) & alt_hit.reindex(hit.index).dst_idx.ge(0)
        hit.loc[miss, "dst_idx"] = alt_hit.loc[miss[miss].index, "dst_idx"]
    om, idx = om[hit.dst_idx.values >= 0], hit.dst_idx.values[hit.dst_idx.values >= 0]
    dt_, ta = om.drive_through.fillna(""), om.takeaway.fillna("")
    no_seats = om.indoor_seating.eq("no") & om.outdoor_seating.eq("no")
    for col, v in [("osm_drive", dt_.isin(["yes", "only"])),
                   ("osm_quick", dt_.eq("only") | ta.eq("only") | no_seats),
                   ("osm_seating", om.outdoor_seating.eq("yes")), ("osm_any", pd.Series(True, index=om.index))]:
        hits = pd.Series(v.values, index=c.index[idx]).groupby(level=0).any()
        out.loc[hits.index, col] = hits
    return out


def api_flags(c):
    """Google's declared attributes from the Places API (db/fetch_reviews_places_api.py): drive-through opening hours
    -> drive; takeout without dine-in -> quick; outdoor seating, good for groups / children, reservable -> seating."""
    out = pd.DataFrame(False, index=c.index, columns=["api_drive", "api_quick", "api_seating", "api_any"])
    path = RAW / "places_api_attributes.csv"
    if not path.exists():
        return out
    a = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig").drop_duplicates("place_id", keep="last")
    a = a.set_index("place_id").reindex(c.place_id)
    t = lambda col: a[col].eq("true").values   # noqa: E731
    f = lambda col: a[col].eq("false").values  # noqa: E731
    out["api_drive"] = t("drive_through_hours")
    out["api_quick"] = t("takeout") & f("dine_in")
    out["api_seating"] = t("outdoor_seating") | t("good_for_groups") | t("good_for_children") | t("reservable")
    out["api_any"] = a.drop(columns="collected_on").ne("").any(axis=1).values
    return out


REVIEW_WORDS = {
    "drive": re.compile(r"درايف|من السيار|بالسيار|بسيارت|drive", re.I),
    "quick": re.compile(r"كشك|تيك ?[اأ]واي|سفري|take ?away|ستاند", re.I),
    "study": re.compile(r"مذاكر|[اأ]درس|لاب ?توب|laptop|study|[اأ]شتغل على|مكان هادي للعمل", re.I),
    "seating": re.compile(r"عوائل|عائل|[اأ]طفال|جلسات خارجي|جلسة خارجي|family", re.I),
}
MIN_MENTIONS, MIN_REVIEW_PRECISION, MIN_REVIEW_FLAGGED = 2, 0.80, 15


def review_flags(c, declared):
    """Types mentioned in REAL reviews (never the synthetic demo reviews: they were written from the types, so
    using them would be circular). A type is mentioned when >= MIN_MENTIONS reviews of the café use its words.
    The evidence is used only for types whose mentions agree with the declared types (Google details, OSM, Places
    API) at >= MIN_REVIEW_PRECISION on cafés that have both; results in outputs/tables_v3/review_type_evidence.csv."""
    out = pd.DataFrame(False, index=c.index, columns=[f"rev_{k}" for k in TYPES])
    files = [p for p in (RAW / "reviews_t0").glob("*.csv")]
    rows = []
    if files:
        r = pd.concat([pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig") for p in files])
        if "source" in r:
            r = r[r.source.ne("synthetic")]
        r = r[r.review_text.ne("")]
        for k, pat in REVIEW_WORDS.items():
            n = r[r.review_text.str.contains(pat)].groupby("place_id").size()
            hit = c.place_id.map(n).fillna(0).ge(MIN_MENTIONS).values
            both = hit & declared["has"].values
            prec = declared[k].values[both].mean() if both.sum() else np.nan
            use = bool(both.sum() >= MIN_REVIEW_FLAGGED and prec >= MIN_REVIEW_PRECISION)
            rows.append(dict(type=TYPES[k], cafes_with_reviews=int(c.place_id.isin(r.place_id).sum()),
                             mentioned=int(hit.sum()), mentioned_and_declared_info=int(both.sum()),
                             precision_vs_declared=None if np.isnan(prec) else round(prec, 3), used=use))
            if use:
                out[f"rev_{k}"] = hit
    if not rows:
        rows = [dict(type=t, note="no real reviews yet (run db/fetch_reviews_places_api.py)") for t in TYPES.values()]
    pd.DataFrame(rows).to_csv(TAB / "review_type_evidence.csv", index=False, encoding="utf-8-sig")
    return out


def classify(c):
    det = google_details()
    c = c.join(det, on="place_id")
    c["has_details"] = c.place_id.isin(det.index)
    f = {k: c[k].fillna(False).astype(bool) for k in set(OPT.values()) | {"no_dine_in"}}
    nm = c.name.fillna("")
    by_name = {k: nm.str.contains(p) for k, p in NAME.items()}
    kiosk = c.category.fillna("").eq("كشك لبيع القهوة")
    osm, api = osm_flags(c), api_flags(c)
    c["t_drive"] = f["drive_thru"] | by_name["drive"] | osm.osm_drive | api.api_drive
    c["t_quick"] = (kiosk | by_name["quick"] | f["quick_visit"] | (f["takeout"] & f["no_dine_in"]) | osm.osm_quick
                    | api.api_quick)
    c["t_study"] = f["laptop"] | ((f["wifi"] | f["students"]) & f["quiet"]) | by_name["study"]
    c["t_seating"] = (f["family"] | f["kids"] | f["groups"] | f["outdoor"] | f["rooftop"] | f["table"]
                      | f["reservations"] | by_name["seating"] | osm.osm_seating | api.api_seating)
    # real-review mentions, only for types where they agree with the declared sources (precision gate)
    declared = pd.DataFrame({"has": c.has_details | osm.osm_any | api.api_any,
                             **{k: c[f"t_{k}"] for k in TYPES}})
    rev = review_flags(c, declared)
    for k in TYPES:
        c[f"t_{k}"] = c[f"t_{k}"] | rev[f"rev_{k}"]
    c["osm_tags"] = osm.osm_any
    c["type"] = np.select([c[f"t_{k}"] for k in TYPES], list(TYPES.values()), "غير محدد")   # legacy single type
    c["type_evidence"] = np.select(
        [c.has_details, api.api_any, osm.osm_any, rev.any(axis=1), pd.concat(by_name, axis=1).any(axis=1) | kiosk],
        ["google_details", "places_api", "osm", "reviews", "name"], "none")
    # all types that apply, e.g. "درايف ثرو + جلسات/عائلي" (team decision Nov 2026: a café can be several types)
    flags = pd.DataFrame({label: c[f"t_{k}"].values for k, label in TYPES.items()}, index=c.index)
    c["types"] = flags.apply(lambda r: " + ".join(t for t, v in r.items() if v), axis=1)
    c.loc[c.types.eq("") & c.has_details, "types"] = NO_TYPE      # Google lists its services, none of these
    c.loc[c.types.eq(""), "types"] = UNKNOWN                       # no Google details and nothing in the name
    return c.drop(columns=list(det.columns))


def oof_all(model_fn, X, y, fit_mask, groups):
    """Out-of-fold predictions for every row; each fold model is fitted on fit_mask rows of the other blocks."""
    out = np.zeros(len(y))
    for tr, te in GroupKFold(N_FOLDS).split(X, y, groups):
        tr = tr[fit_mask[tr]]
        m = model_fn().fit(X[tr], y[tr])
        out[te] = m.predict_proba(X[te])[:, 1] if hasattr(m, "predict_proba") else m.predict(X[te])
    return out


def paired_diff(y, a, b, blocks, n=500):
    """AUC(a) − AUC(b) on the same cells, with a paired spatial-block bootstrap 95% CI."""
    from sklearn.metrics import roc_auc_score
    rng = np.random.default_rng(SEED)
    ub = np.unique(blocks)
    by = {k: np.where(blocks == k)[0] for k in ub}
    vals = []
    for _ in range(n):
        t = np.concatenate([by[k] for k in rng.choice(ub, len(ub), replace=True)])
        if y[t].min() != y[t].max():
            vals.append(roc_auc_score(y[t], a[t]) - roc_auc_score(y[t], b[t]))
    return roc_auc_score(y, a) - roc_auc_score(y, b), np.percentile(vals, 2.5), np.percentile(vals, 97.5)


def cell_counts(d, cafes, mask):
    idx = pd.Series(np.arange(len(d)), index=d.h3)
    cc = idx.reindex([h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(cafes.lat[mask], cafes.lon[mask])])
    return np.bincount(cc.dropna().astype(int), minlength=len(d)).astype(float)


def main():
    c = classify(pd.read_parquet(CAFES))
    c.to_parquet(INTERIM / "cafes_typed.parquet")
    d = pd.read_parquet(PROCESSED / "opportunity.parquet")
    d = d.merge(pd.read_parquet(GRID)[["h3", "lat", "lon"]], on="h3", how="left")
    feats = json.load(open(PROCESSED / "feature_list.json"))["features"]
    X = d[feats].values.astype(float)
    groups = d.block.values
    train = ((d.candidate | (d.cafe_n > 0)) & ~d.get("label_unknown", pd.Series(False, index=d.index)).fillna(False).astype(bool)).values
    # cells whose only cafés are unverified are left out of training (04_features.label_unknown)
    n_all = cell_counts(d, c, np.ones(len(c), bool))
    n_unk = cell_counts(d, c, ~c.has_details.values)               # cafés whose type flags are unobserved
    dated = c.created.notna().values
    pre_all = cell_counts(d, c, dated & (c.created < "2022-01-01").values)

    # general model rebuilt from pre-2022 cafés only (the H6 baseline of the temporal test)
    y_pre = (pre_all > 0).astype(int)
    p_gen_pre = oof_all(val.clf, X, y_pre, train, groups)

    counts, models, temporal, status = [], [], [], []
    type_cells = pd.DataFrame({"h3": d.h3.values})   # per-cell out-of-fold type scores (web app)
    # supply per district: a café is counted under every type it has
    mix = c.groupby("district").agg(cafes=("name", "size"), cafes_with_type_info=("type_evidence", lambda s: (s != "none").sum()),
                                    **{label: (f"t_{k}", "sum") for k, label in TYPES.items()})
    for k, label in TYPES.items():
        flag = c[f"t_{k}"].values
        n_k = cell_counts(d, c, flag)
        y = (n_k > 0).astype(int)
        # negatives: no café at all, or every café in the cell observed and none of type k
        known = (n_all == 0) | (n_unk == 0)
        fit = train & ((y == 1) | known)
        pos_cells = int((y[train] == 1).sum())
        row = dict(type=label, cafes=int(flag.sum()), cafes_from_details=int((flag & c.has_details.values).sum()),
                   positive_cells=pos_cells, negative_cells=int((fit & (y == 0)).sum()))
        row["decision"] = "model" if pos_cells >= MIN_CELLS else "supply only (fewer than 500 cells)"
        counts.append(row)
        print(row, flush=True)

        p = oof_all(val.clf, X, y, fit, groups)
        auc, lo, hi = val.block_boot_auc(y[fit], p[fit], groups[fit], n=300)
        models.append(dict(type=label, spatial_auc=auc, ci_low=lo, ci_high=hi, positives=int(y[fit].sum()),
                           n=int(fit.sum()), base_rate=y[fit].mean()))

        mu = oof_all(val.reg, X, n_k, fit, groups)
        mu *= n_k[fit].sum() / max(mu[fit].sum(), 1e-9)

        # temporal: cafés of type k dated before 2022 -> which cells gained one in 2022-25?
        pre_k = cell_counts(d, c, flag & dated & (c.created < "2022-01-01").values)
        new_k = (cell_counts(d, c, flag & dated & (c.created >= "2022-01-01").values) > 0).astype(int)
        p_k_pre = oof_all(val.clf, X, (pre_k > 0).astype(int), fit, groups)
        m = train & (pre_k == 0)
        trow = dict(type=label, new_cells=int(new_k[m].sum()), n=int(m.sum()))
        if new_k[m].sum() >= MIN_NEW:
            for nm_, s in [("type_model", p_k_pre), ("general_model", p_gen_pre)]:
                a, l_, h_ = val.block_boot_auc(new_k[m], s[m], groups[m], n=300)
                trow.update({f"auc_{nm_}": a, f"ci_low_{nm_}": l_, f"ci_high_{nm_}": h_})
            trow["passes"] = bool(trow["ci_low_type_model"] > 0.5)
            diff, dlo, dhi = paired_diff(new_k[m], p_k_pre[m], p_gen_pre[m], groups[m])
            trow.update(auc_diff_type_minus_general=diff, diff_ci_low=dlo, diff_ci_high=dhi,
                        H6_type_beats_general=bool(dlo > 0))
        else:
            trow["passes"] = False
            trow["note"] = f"fewer than {MIN_NEW} new type cells with an opening date: not testable"
        temporal.append(trow)
        print(trow, flush=True)

        type_cells[f"p_{k}"] = p
        d2 = d.assign(p_raw=p, mu_oof=mu, cafe_n=n_k)
        t = rec.district_table(d2)
        t["S_pct"] = t.suitability.rank(pct=True)
        # Status from suitability only. Methodology eq. (20) also splits suitable districts into فرصة / متوازن /
        # مشبّع by the type's saturation SI, but (a) saturation failed external validation for all cafés
        # (07_validation.py) and (b) most cafés have no known type, so observed type counts and SI are too low
        # everywhere and "فرصة" would appear because of missing data. SI is kept in the table for reference only.
        t["status"] = np.where(t.S_pct < 0.7, "غير ملائم", "ملائم")
        recommend = row["decision"] == "model" and trow["passes"]
        status.append(pd.DataFrame({"district": t.index, "type": label, "suitability": t.suitability.values,
                                    "suitability_pct": t.S_pct.values, "cafes_of_type": t.cafes.values,
                                    "expected_of_type": t.expected.values, "SI": t.saturation_SI.values,
                                    "status": t.status.values if recommend else "وصف المعروض فقط"}))

    type_cells.to_parquet(PROCESSED / "type_cell_predictions.parquet")
    pd.DataFrame(counts).to_csv(TAB / "type_counts.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(models).to_csv(TAB / "model_by_type.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(temporal).to_csv(TAB / "validation_temporal_by_type.csv", index=False, encoding="utf-8-sig")
    pd.concat(status).to_csv(TAB / "district_type_status.csv", index=False, encoding="utf-8-sig")
    mix.reset_index().to_csv(TAB / "district_type_mix.csv", index=False, encoding="utf-8-sig")

    # 300 cafés stratified by primary type: first in the A4 review list (17_a4_cafe_list.py). The manual type check
    # (plan 9a.3) was dropped by the team in Nov 2026, so type_manual stays empty.
    rng = np.random.default_rng(SEED)
    pool = c[c.place_id.notna()].copy()
    per = {t: 60 for t in pool.type.unique()}
    sample = pd.concat([g.sample(min(len(g), per[t]), random_state=rng.integers(1e9)) for t, g in pool.groupby("type")])
    sample = sample.head(300)
    sample["google_maps"] = "https://www.google.com/maps/search/?api=1&query=Google&query_place_id=" + sample.place_id
    sample["type_manual"] = ""
    sample[["place_id", "name", "district", "category", "type", "type_evidence", "google_maps", "type_manual"]].to_csv(
        TAB / "type_label_sample.csv", index=False, encoding="utf-8-sig")

    print("\ntypes per café:\n", c.types.value_counts().head(12).to_string())
    print("\nevidence:\n", c.type_evidence.value_counts().to_string())
    print(pd.DataFrame(counts).to_string(index=False))
    print(pd.DataFrame(models).round(3).to_string(index=False))
    print(pd.DataFrame(temporal).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
