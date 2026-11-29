"""Web layer for the public site (web/): build, load into Supabase, and write the site's offline copy.

What it computes (all from the saved pipeline-v3 models, no retraining):
  web_cells           candidate H3 cells: calibrated suitability, rank, per-type scores (12_cafe_types.py),
                      the 3 strongest SHAP reasons up and down (TreeExplainer on data/processed_v3/xgb_variantA.json)
  web_districts       district reasons (mean SHAP over its best 20 % cells), per-type percentiles, type supply,
                      mean Google rating
  web_review_aspects  per district and aspect: positive / negative / neutral counts from the saved review models
                      (real team reviews; synthetic demo reviews kept apart with is_synthetic = true)
  web_review_quotes   up to 6 short real quotes per district (no reviewer data)
  web_cafes           open cafés with type flags and Google rating

Then it reads every web table (and the existing app tables) back from Supabase and writes web/public/data/*.json,
so the offline copy is exactly what the database holds.

    python db/build_web_layer.py              build + load + export
    python db/build_web_layer.py --export     only re-export the JSON from Supabase
    python db/build_web_layer.py --dry-run    build and write JSON locally, nothing sent to Supabase
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "db"))
from dburl import MISSING, db_url  # noqa: E402

P3 = ROOT / "data" / "processed_v3"
TAB = ROOT / "outputs" / "tables_v3"
OUT = ROOT / "web" / "public" / "data"
MIGRATIONS = [ROOT / "supabase" / "migrations" / f for f in ("20261129000000_web_layer.sql", "20261129010000_review_topics.sql")]
EXCLUDE = ("مطار", "ميناء", "صناعي", "صناعية", "حكومي", "عسكري", "المستودعات", "الخمرة")   # as 08_recommend.py
ASPECTS = ["المشروبات", "المأكولات", "الخدمة", "الجلسات", "الاسعار"]
# features that are not "reasons" a café owner can read (elevation was dropped from the app on the team's request)
HIDE = {"elev_m", "water_ta"}


def pack(series, k=3, sign=1):
    s = series[[c for c in series.index if c not in HIDE]] * sign
    s = s[s > 0].sort_values(ascending=False).head(k)
    return "|".join(f"{f}:{v * sign:.3f}" for f, v in s.items())


def build():
    import shap
    from xgboost import XGBClassifier
    import h3

    feats = json.load(open(P3 / "feature_list.json"))["features"]
    d = pd.read_parquet(P3 / "opportunity.parquet")
    t = pd.read_parquet(P3 / "type_cell_predictions.parquet")
    d = d.merge(t, on="h3", how="left")
    c = d[d.candidate].copy()
    ll = np.array([h3.cell_to_latlng(x) for x in c.h3])
    c["lat"], c["lon"] = ll[:, 0], ll[:, 1]
    c["rank_pct"] = c.p_raw.rank(pct=True)

    model = XGBClassifier()
    model.load_model(P3 / "xgb_variantA.json")
    sv = pd.DataFrame(shap.TreeExplainer(model).shap_values(c[feats].values.astype(float)), columns=feats,
                      index=c.index)
    print(f"SHAP for {len(c):,} candidate cells", flush=True)

    cells = pd.DataFrame({
        "h3": c.h3, "district": c.district, "lat": c.lat.round(6), "lon": c.lon.round(6),
        "suitability": c.p_cal.round(4), "rank_pct": c.rank_pct.round(4),
        "p_drive": c.p_drive.round(4), "p_study": c.p_study.round(4), "p_seating": c.p_seating.round(4),
        "cafes": c.cafe_n.fillna(0).astype(int), "pop": c["pop"].round(1),
        "reasons_pos": [pack(sv.loc[i]) for i in c.index],
        "reasons_neg": [pack(sv.loc[i], sign=-1) for i in c.index],
    })

    # districts: the same "best 20 % cells" rule as 08_recommend.district_table
    cd = c[~c.district.fillna("").str.contains("|".join(EXCLUDE))]
    rows = []
    for name, g in cd.groupby("district"):
        k = max(3, int(np.ceil(0.2 * len(g))))
        best = g.nlargest(k, "p_raw").index
        m = sv.loc[best].mean()
        rows.append(dict(name=name, reasons_pos=pack(m), reasons_neg=pack(m, sign=-1)))
    dist = pd.DataFrame(rows).set_index("name")

    st = pd.read_csv(TAB / "district_type_status.csv", encoding="utf-8-sig")
    for key, label in [("drive", "درايف ثرو"), ("study", "مذاكرة/عمل"), ("seating", "جلسات/عائلي")]:
        dist[f"pct_{key}"] = st[st.type == label].set_index("district").suitability_pct.round(4)
    mix = pd.read_csv(TAB / "district_type_mix.csv", encoding="utf-8-sig").set_index("district")
    for key, label in [("drive", "درايف ثرو"), ("study", "مذاكرة/عمل"), ("seating", "جلسات/عائلي"),
                       ("quick", "سريع/تيك أواي")]:
        inf = f"{label} (متوقع)"
        dist[f"n_{key}"] = (mix[label] + (mix[inf] if inf in mix else 0)).reindex(dist.index)
    dist["n_typed"] = mix.cafes_with_type_info.reindex(dist.index)

    # reviews: real (team files, scored by the saved models) and synthetic demo, kept apart
    asp = []
    for f, synth in [("jeddah_real_scored.parquet", False), ("jeddah_demo_scored.parquet", True)]:
        r = pd.read_parquet(ROOT / "data" / "interim" / "reviews_scored" / f)
        g = r.groupby(["district", "aspect_pred"]).sentiment_pred.value_counts().unstack(fill_value=0)
        for (dname, a), row in g.iterrows():
            asp.append(dict(district=dname, aspect=a, is_synthetic=synth, n=int(row.sum()),
                            positive=int(row.get("ايجابي", 0)), negative=int(row.get("سلبي", 0)),
                            neutral=int(row.get("محايد", 0))))
    aspects = pd.DataFrame(asp)

    q = []
    quotes = pd.DataFrame(q, columns=["district", "cafe", "stars", "aspect", "sentiment", "text", "topic", "kind"])
    print(f"cells {len(cells):,}, districts {len(dist)}, aspect rows {len(aspects)}, quotes {len(quotes)}", flush=True)
    return cells, dist.reset_index(), aspects, quotes


MIN_LIKE_N, MIN_LIKE_SHARE = 8, 0.65          # a like: mentioned in >= 8 reviews, >= 65 % of them positive
MIN_COMPLAINT_NEG, MIN_COMPLAINT_SHARE = 4, 0.35   # a complaint: >= 4 negative mentions, >= 35 % of all mentions
NOT_A_CLAIM = {"crowd"}       # "busy" describes demand; it is neither a like nor a complaint
PERSON = (r"http|@|\d{6,}|[اأإ]ستاذ|الاخ|الأخ|الاخت|الأخت|اخوي|أخوي|المدعو|\[محذوف\]|\(|"
          r"خاصه|خاصة|الموظف |الموظفه |الموظفة |الانس|الآنس|انسه|آنسه|اشكر|أشكر|شكرا|شكراً|شكر خاص|الشكر|بالاخص|بالأخص|خصوصا|خصوصاً|وخاصه|وخاصة|يعطيه|يعطيها|يسعده|يسعدها|"
          r"من يد|(?<![\w])ام [^\s]+|(?<![\w])أم [^\s]+|(?<![\w])ابو [^\s]+|(?<![\w])أبو [^\s]+|"
          r"الموظف[هة]? [^\s]+ (?:بشوش|محترم|خدوم|عسل|ما ?قصر)|كابتن|معلم|الشيف|"
          r"خصم|اعلامي|إعلامي|سناب|انستقرام|زورني|"
          r"مقرف|اشكال|أشكال|قليل ادب|قليلين ادب|قله ادب|ابو كلب|حيوان|زباله|عفن|استغفر|نيجيريا|افارق|يتضارب|تتضارب"
          )


def insights():
    """Per district: up to 5 likes and 5 complaints (the site shows 3, type-relevant first), and up to 2 quotes per
    claim. A quote must contain a clause about that topic with the same direction, have matching stars (likes 4-5,
    complaints 1-3), be short, and name nobody."""
    sc = ROOT / "data" / "interim" / "reviews_scored"
    rows, quotes, used = [], [], set()
    real = pd.read_parquet(sc / "jeddah_real_scored.parquet")
    for f, synthetic in (("jeddah_real_topics.parquet", False), ("jeddah_demo_topics.parquet", True)):
        m = pd.read_parquet(sc / f)
        for dname, g in m.groupby("district"):
            g = g[~g.topic.isin(NOT_A_CLAIM)]
            t = g.groupby("topic").polarity.agg(n="size", positive=lambda x: int((x > 0).sum()), negative=lambda x: int((x < 0).sum()))
            likes = t[(t.n >= MIN_LIKE_N) & (t.positive / t.n >= MIN_LIKE_SHARE)].sort_values(["positive", "n"], ascending=False).head(5)
            comps = t[(t.negative >= MIN_COMPLAINT_NEG) & (t.negative / t.n >= MIN_COMPLAINT_SHARE)]
            comps = comps[~comps.index.isin(likes.index)].sort_values(["negative", "n"], ascending=False).head(5)
            for kind, sel in (("like", likes), ("complaint", comps)):
                for rank, (topic, r) in enumerate(sel.iterrows(), 1):
                    rows.append(dict(district=dname, kind=kind, rank=rank, topic=topic, n=int(r.n), positive=int(r.positive),
                                     negative=int(r.negative), is_synthetic=synthetic))
                    if synthetic:
                        continue                                     # synthetic texts are never quoted
                    sign = 1 if kind == "like" else -1
                    # explicit evidence only: the clause has a cue word for this topic and direction (not MARBERT's
                    # guess); short, focused reviews first; one review is quoted once per district
                    cand = g[(g.topic == topic) & (g.polarity == sign) & (g.polarity_source == "lexicon")]
                    focus = g.groupby("review").topic.nunique()
                    order = sorted(cand.review.unique(), key=lambda rid: (focus.get(rid, 9), len(str(real.loc[rid].text))))
                    picked = 0
                    for rid in order:
                        if (dname, rid) in used:
                            continue
                        rv = real.loc[rid]
                        text = re.sub(r"\s+", " ", re.sub(r"<br\s*/?>", " ", str(rv.text))).strip()
                        if not (25 <= len(text) <= 160) or re.search(PERSON, text):
                            continue
                        if (kind == "like" and rv.stars < 4) or (kind == "complaint" and rv.stars > 3):
                            continue
                        used.add((dname, rid))
                        quotes.append(dict(district=dname, cafe=rv.cafe, stars=int(rv.stars), aspect=None,
                                           sentiment="ايجابي" if sign > 0 else "سلبي", text=text, topic=topic, kind=kind))
                        picked += 1
                        if picked == 2:
                            break
    return pd.DataFrame(rows), pd.DataFrame(quotes)


def topics():
    """Detailed review topics per district (pilot/27_review_topics.py) and the topic table with test precision."""
    sc = ROOT / "data" / "interim" / "reviews_scored"
    parts = []
    for f in ("jeddah_real_topics.parquet", "jeddah_demo_topics.parquet"):
        m = pd.read_parquet(sc / f)
        g = m.groupby(["district", "topic", "is_synthetic"]).polarity
        parts.append(pd.DataFrame({"n": g.size(), "positive": g.apply(lambda x: int((x > 0).sum())),
                                   "negative": g.apply(lambda x: int((x < 0).sum())),
                                   "neutral": g.apply(lambda x: int((x == 0).sum()))}).reset_index())
    t = pd.concat(parts)
    names = json.load(open(sc / "topics.json", encoding="utf-8"))
    prec = pd.read_csv(TAB / "review_topics_precision.csv", encoding="utf-8-sig").set_index("topic")
    info = pd.DataFrame([dict(topic=k, name_ar=v["ar"], name_en=v["en"],
                              checked=int(prec.checked.get(k, 0)) if k in prec.index else None,
                              topic_precision=float(prec.topic_precision.get(k)) if k in prec.index else None,
                              polarity_accuracy=float(prec.polarity_accuracy.get(k)) if k in prec.index else None,
                              shown_in_app=(k not in NOT_A_CLAIM) and (bool(prec.shown_in_app.get(k, True)) if k in prec.index else True),
                              note=(prec.note.get(k) if k in prec.index and isinstance(prec.note.get(k), str) else None))
                         for k, v in names.items()])
    return t, info


def cafes_from_db(cur):
    cur.execute("""
        with g as (
            select distinct on (place_id) place_id, rating, reviews_count
            from google_places where rating is not null
            order by place_id, scraped_at desc nulls last)
        select c.cafe_id, c.name, c.district, st_y(c.geom), st_x(c.geom), c.place_id,
               concat_ws(',', case when c.is_drive then 'drive' end, case when c.is_study then 'study' end,
                         case when c.is_seating then 'seating' end, case when c.is_quick then 'quick' end,
                         case when c.cafe_types_inferred like '%%جلسات%%' and not coalesce(c.is_seating, false)
                              then 'seating?' end),
               g.rating, g.reviews_count
        from cafes c left join g on g.place_id = c.place_id
        where c.status = 'open'""")
    cols = ["cafe_id", "name", "district", "lat", "lon", "place_id", "types", "rating", "reviews_count"]
    return pd.DataFrame(cur.fetchall(), columns=cols)


def load(con, cells, dist, aspects, quotes):
    rtopics, tinfo = topics()
    rins, quotes = insights()
    from psycopg import sql
    with con.cursor() as cur:
        for mig in MIGRATIONS:
            cur.execute(mig.read_text(encoding="utf-8"))
        cafes = cafes_from_db(cur)
        r = cafes.groupby("district").rating.agg(["mean", "count"])
        dist["rating_mean"] = dist.name.map(r["mean"]).round(2)
        dist["rating_n"] = dist.name.map(r["count"]).fillna(0).astype(int)
        for table, df in [("web_cells", cells), ("web_districts", dist), ("web_review_aspects", aspects),
                          ("web_review_quotes", quotes), ("web_cafes", cafes), ("web_review_topics", rtopics),
                          ("web_topic_info", tinfo), ("web_review_insights", rins)]:
            cur.execute(sql.SQL("truncate {}").format(sql.Identifier(table)))
            df = df.astype(object).where(df.notna(), None)
            cols = list(df.columns)
            stmt = sql.SQL("insert into {} ({}) values ({})").format(
                sql.Identifier(table), sql.SQL(", ").join(map(sql.Identifier, cols)),
                sql.SQL(", ").join(sql.Placeholder() * len(cols)))
            cur.executemany(stmt, [tuple(x) for x in df.itertuples(index=False)])
            print(f"  {table:20s} {len(df):>7,} rows", flush=True)
        cur.execute("insert into pipeline_meta (key, value) values ('web_layer_built_at', now()::text) "
                    "on conflict (key) do update set value = excluded.value")
    con.commit()


def read_all(cur):
    """Everything the site reads, straight from Supabase."""
    def q(s):
        cur.execute(s)
        cols = [x.name for x in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=cols)
    return {
        "districts_geo": q("""select d.name, d.name_en, d.km2,
                                     st_asgeojson(st_simplifypreservetopology(d.geom, 0.0004), 5) as geom
                              from districts d"""),
        "overview": q("select * from v_district_overview"),
        "web_districts": q("select * from web_districts"),
        "web_cells": q("select * from web_cells"),
        "web_cafes": q("select * from web_cafes"),
        "aspects": q("select * from web_review_aspects"),
        "quotes": q("select district, cafe, stars, sentiment, text, topic, kind from web_review_quotes order by id"),
        "insights": q("select * from web_review_insights order by district, kind, rank"),
        "meta": q("select key, value from pipeline_meta"),
        "type_status": q("select district, cafe_type, status from district_type_status"),
        "topics": q("select * from web_review_topics"),
        "topic_info": q("select * from web_topic_info order by topic"),
    }


def clean(v):
    if isinstance(v, float) and np.isnan(v):
        return None
    if hasattr(v, "item"):
        return v.item()
    if v.__class__.__name__ == "Decimal":
        return float(v)
    return v


def records(df):
    return [{k: clean(v) for k, v in r.items()} for r in df.to_dict("records")]


def metrics():
    """Headline numbers for the 'model' page, from the v3 output tables."""
    mc = pd.read_csv(TAB / "model_comparison.csv")
    vt = pd.read_csv(TAB / "validation_temporal.csv")
    mt = pd.read_csv(TAB / "model_by_type.csv", encoding="utf-8-sig")
    shp = pd.read_csv(TAB / "shap_importance.csv").head(12)
    nlp = pd.read_csv(TAB / "nlp_improvement.csv", encoding="utf-8-sig")
    vc = pd.read_csv(TAB / "validation_closure.csv") if (TAB / "validation_closure.csv").exists() else None
    out = {
        "model_comparison": records(mc[mc.variant.str.startswith("A_")][["model", "cv", "roc_auc", "pr_auc"]]
                                    .round(4)),
        "temporal": records(vt[vt.scope == "all candidate cells"][["score", "auc", "ci_low", "ci_high"]].round(4)),
        "by_type": records(mt[["type", "spatial_auc", "ci_low", "ci_high"]].round(4)),
        "shap": records(shp.round(4)),
        "nlp": records(nlp[nlp.chosen][["task", "config", "macro_f1", "accuracy", "posneg_macro_f1"]].round(3)),
    }
    if vc is not None:
        out["closure"] = records(vc.round(4).head(6))
    return out


def export(data):
    OUT.mkdir(parents=True, exist_ok=True)
    g = data["districts_geo"]
    ov = data["overview"].set_index("name")
    wd = data["web_districts"].set_index("name")
    feats = []
    for _, r in g.iterrows():
        props = {"name": r["name"], "name_en": r.name_en, "km2": clean(r.km2)}
        if r["name"] in ov.index:
            props.update({k: clean(v) for k, v in ov.loc[r["name"]].items()})
        if r["name"] in wd.index:
            props.update({k: clean(v) for k, v in wd.loc[r["name"]].items()})
        feats.append({"type": "Feature", "properties": props, "geometry": json.loads(r.geom)})
    dump("districts.geojson", {"type": "FeatureCollection", "features": feats})

    c = data["web_cells"]
    cols = ["h3", "district", "lat", "lon", "suitability", "rank_pct", "p_drive", "p_study", "p_seating", "cafes",
            "pop", "reasons_pos", "reasons_neg"]
    dump("cells.json", {"cols": cols, "rows": [[clean(v) for v in row] for row in c[cols].itertuples(index=False)]})
    k = data["web_cafes"]
    cols = ["cafe_id", "name", "district", "lat", "lon", "place_id", "types", "rating", "reviews_count"]
    dump("cafes.json", {"cols": cols, "rows": [[clean(v) for v in row] for row in k[cols].itertuples(index=False)]})
    dump("reviews.json", {"aspects": records(data["aspects"]), "quotes": records(data["quotes"]),
                          "topics": records(data["topics"]), "topic_info": records(data["topic_info"]),
                          "insights": records(data["insights"])})
    meta = {r.key: r.value for r in data["meta"].itertuples()}
    dump("meta.json", {"meta": meta, "metrics": metrics(),
                       "type_status": records(data["type_status"])})
    write_nlp()


def write_nlp():
    """The saved TF-IDF review models as JSON, so the site can analyse a typed review in the browser."""
    import joblib
    out = {}
    for task in ("aspect", "sentiment"):
        m = joblib.load(ROOT / "data" / "models" / f"nlp_{task}" / "tfidf.joblib")
        vec, lr = m[0], m[1]
        vocab = sorted(vec.vocabulary_.items(), key=lambda kv: kv[1])
        out[task] = {
            "classes": list(lr.classes_), "ngram": list(vec.ngram_range), "sublinear": bool(vec.sublinear_tf),
            "terms": [t for t, _ in vocab],
            "idf": [round(float(x), 4) for x in vec.idf_],
            "coef": [[round(float(x), 4) for x in row] for row in lr.coef_],
            "intercept": [round(float(x), 4) for x in lr.intercept_],
        }
    dump("nlp_tfidf.json", out)


def dump(name, obj):
    p = OUT / name
    p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  wrote {p.relative_to(ROOT)} ({p.stat().st_size / 1e6:.2f} MB)", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--export", action="store_true", help="only re-export JSON from Supabase")
    ap.add_argument("--dry-run", action="store_true", help="build only; nothing is sent to Supabase")
    a = ap.parse_args()
    if a.dry_run:
        cells, dist, aspects, quotes = build()
        print(cells.head(3).T, dist.head(3).T, quotes.head(3).T, sep="\n")
        return
    import psycopg
    url = db_url()
    if not url:
        raise SystemExit(MISSING)
    with psycopg.connect(url, connect_timeout=20) as con:
        if not a.export:
            load(con, *build())
        with con.cursor() as cur:
            export(read_all(cur))


if __name__ == "__main__":
    main()
