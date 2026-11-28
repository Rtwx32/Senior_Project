"""Step 15 - review layer for the MVP demo: the team's real Google reviews where we have them, and clearly
labelled SYNTHETIC reviews for every other café, so the demo can show review-based features before the real
A4 collection (db/fetch_reviews_places_api.py or the manual prompt) replaces them.

!! Synthetic reviews are demo data. Every row carries source = 'synthetic' and is_synthetic = true. They must
!! not be used for any number in the report (NLP evaluation, district complaint summaries, model features),
!! and the demo must say that review texts for those cafés are illustrative.

A. Real reviews: data/existing/All_Reviews.xlsx (the team's Apify export, Feb 2026, 19 cafés). Cafés are matched to
   the v3 Google café list by name and location (50 m, as in 02b). Per matched café the 10 newest reviews with
   text are kept. Reviewer id, url, photo count, local-guide flag and images are never read into the output.
   -> data/raw/reviews_t0/reviews_team_existing.csv  (git-ignored; texts belong to their authors)

B. Synthetic reviews for the other cafés of pilot/inputs/a4_reviews/all_cafes.csv that are in the v3 layer (since
   2026-11-28 only cafés with a Google rating), then for the permanently closed cafés of the v3 closure set
   (cafes_closed_google.parquet, rated Google closures), so every café the app shows has reviews:
   - number per café: 5, fewer when Google shows fewer reviews, none when it shows none
   - stars drawn around the café's real Google rating
   - topics (aspects) weighted by the café's context: its type flags from 12_cafe_types.py (drive-through,
     quick, study, seating) and its cell's surroundings from the v3 features (distance to universities, sea,
     malls and offices; food-and-drink density -> crowding and parking)
   - sentiment follows the stars (4-5 positive, 3 mixed, 1-2 negative); text composed from phrase banks in
     Saudi/Hijazi Arabic with some English, every text unique across the whole file
   - aspect and sentiment labels are written next to each text
   -> data/synthetic/reviews_synthetic.csv

Both files use the db/load_reviews.py format plus source / is_synthetic / aspects / sentiment columns.
Run from pilot/:  python 15_reviews_mvp.py
"""
import ast
import importlib
import os
import re

os.environ["PIPELINE_VERSION"] = "v3"

import h3                                   # noqa: E402
import numpy as np                          # noqa: E402
import pandas as pd                         # noqa: E402

from config import CLOSED, H3_RES, INTERIM, PROCESSED, ROOT, SEED  # noqa: E402

m02b = importlib.import_module("02b_merge_google")
sp1 = importlib.import_module("02c_merge_sp1")

TEAM = ROOT / "data" / "existing" / "All_Reviews.xlsx"
CAFES = ROOT / "pilot" / "inputs" / "a4_reviews" / "all_cafes.csv"
OUT_REAL = ROOT / "data" / "raw" / "reviews_t0" / "reviews_team_existing.csv"
OUT_SYN = ROOT / "data" / "synthetic" / "reviews_synthetic.csv"
COLS = ["place_id", "review_no", "stars", "review_text", "review_age", "has_owner_reply", "status", "collected_on",
        "source", "is_synthetic", "aspects", "sentiment"]
TODAY = "2026-11-16"
RNG = np.random.default_rng(SEED)

# ---------------------------------------------------------------------------------------------------------
# phrase banks: aspect -> sentiment -> clauses ({item}, {dessert}, {district}, {time} are filled at random)
AR = {
    "coffee": {
        "pos": ["القهوة عندهم مضبوطة والـ{item} طعمه متوازن", "{item} من أطيب اللي جربتها في جدة",
                "البن واضح إنه مختص والتحميص ممتاز", "طلبت {item} وكان رهيب، لا مر ولا حامض",
                "قهوتهم ثابتة كل مرة أجي نفس الجودة", "الـ{item} عندهم يعدل المزاج", "الإسبريسو قوي ونظيف وما فيه حرقة",
                "جربت المحصول الجديد عندهم وكان فيه نكهات فواكه حلوة", "القهوة الباردة عندهم منعشة ومو مويه"],
        "neg": ["الـ{item} كان مويه ما فيه طعم قهوة", "القهوة محروقة ومرة زيادة عن اللزوم",
                "طلبت {item} وجاني بارد وطعمه غريب", "الجودة نزلت عن أول، القهوة صارت عادية جدًا",
                "الحليب مو مضبوط في الـ{item} وطالع ثقيل", "القهوة ما تستاهل الضجة اللي عليها",
                "كل مرة طعم القهوة يختلف، ما فيه ثبات"]},
    "staff": {
        "pos": ["الموظفين ودودين ويرحبون فيك من أول ما تدخل", "الباريستا فاهم شغله ونصحني بـ{item}",
                "التعامل راقي والخدمة سريعة", "الشباب محترمين ويسألون عن رأيك في الطلب",
                "الموظفة لطيفة وصبرت علي لين اخترت", "استقبالهم يفتح النفس", "خدمة العملاء عندهم ممتازة وحلوا مشكلتي بسرعة"],
        "neg": ["الموظف ما كان مهتم وكأننا نزعجه", "التعامل جاف وما فيه ولا ابتسامة",
                "غلطوا في الطلب مرتين وما اعتذروا", "الكاشير مشغول بجواله والطابور واقف",
                "طلبت تعديل بسيط ورفضوا بطريقة مو حلوة", "الخدمة بطيئة والموظفين قليل وقت الزحمة"]},
    "price": {
        "pos": ["الأسعار معقولة مقارنة بالجودة", "سعر الـ{item} مناسب وكمية حلوة", "فيه عروض حلوة {time}",
                "قيمة مقابل سعر ممتازة", "أسعارهم مناسبة للطلاب والشباب"],
        "neg": ["الأسعار مبالغ فيها لكوب صغير", "الـ{item} بسعر مو منطقي أبدًا", "غالي مقارنة بالكافيهات اللي حوله",
                "دفعت كثير وطلع الطلب عادي", "الأسعار زادت فجأة بدون ما تتحسن الجودة"]},
    "seating": {
        "pos": ["الجلسات مريحة والمكان واسع", "الديكور رايق والإضاءة هادية", "فيه جلسات خارجية حلوة {time}",
                "مكان مناسب للعوايل والقعدات الطويلة", "الجو العام هادي ومريح للأعصاب", "الجلسات الأرضية مريحة وتناسب الشلة",
                "المكان نظيف ومرتب والموسيقى خفيفة"],
        "neg": ["الجلسات ضيقة والطاولات لازقة في بعض", "الكراسي غير مريحة ما تقدر تطول",
                "الصوت عالي مرة وما تقدر تسولف", "المكيف ضعيف والجو حار داخل", "المكان صغير وما فيه مكان للعوايل",
                "الجلسات الخارجية حارة وما فيها مراوح"]},
    "dessert": {
        "pos": ["الـ{dessert} عندهم خطير وطازج", "جربت {dessert} مع القهوة وكان توليفة حلوة",
                "الحلا عندهم مو مسكر زيادة وهذا اللي أحبه", "{dessert} يستاهل تجي عشانه بس"],
        "neg": ["الـ{dessert} ناشف وواضح إنه مو طازج", "الحلا سكره زايد مرة", "{dessert} صغير وسعره مبالغ فيه",
                "خيارات الحلا قليلة ومكررة"]},
    "wait": {
        "pos": ["الطلب جاهز بسرعة حتى وقت الزحمة", "ما انتظرت أكثر من خمس دقايق", "سريعين في التحضير ومنظمين"],
        "neg": ["انتظرت ربع ساعة على {item} واحد", "الطلبات تتأخر والمنادي ما ينادي",
                "الانتظار طويل {time} وما فيه نظام", "طلبت من التطبيق ووصلت وما كان جاهز"]},
    "clean": {
        "pos": ["المكان نظيف وحتى دورات المياه نظيفة", "واضح إنهم مهتمين بالنظافة والترتيب"],
        "neg": ["الطاولات ما تنمسح والمكان يحتاج نظافة", "دورة المياه وسخة وما فيها مناديل", "لقيت شي في الكوب، مرة مقرف"]},
    "parking": {
        "pos": ["المواقف متوفرة وقريبة", "سهل توصله والمواقف كثيرة"],
        "neg": ["المواقف معدومة لازم تدور كثير", "الموقف زحمة {time} وصعب توقف",
                "الشارع ضيق والمواقف قليلة", "تعبت لين لقيت موقف"]},
    "study": {
        "pos": ["مكان مناسب للمذاكرة والواي فاي سريع", "فيه أفياش عند كل طاولة وهذا شي مهم لي",
                "هادي وأقدر أشتغل على اللابتوب ساعات", "المكان مليان طلاب يذاكرون والجو يساعد على التركيز",
                "الإنترنت ممتاز ومناسب للاجتماعات أونلاين"],
        "neg": ["الواي فاي يقطع كل شوي", "ما فيه أفياش كفاية للابتوب", "مو مناسب للمذاكرة، الصوت عالي",
                "يطلبون منك تطلع إذا طولت بالجلوس", "الإنترنت يحتاج كود كل ساعة وهذا مزعج"]},
    "view": {
        "pos": ["الإطلالة على البحر تجنن خصوصًا {time}", "جلسة على الكورنيش مع {item} ما لها مثيل",
                "المنظر حلو والهوا عليل", "قريب من البحر وتقدر تتمشى بعدين"],
        "neg": ["الإطلالة حلوة بس الرطوبة تخرب الجلسة", "المكان زحمة مرة {time} بسبب الكورنيش",
                "الأسعار مرتفعة عشان الإطلالة بس"]},
    "drive": {
        "pos": ["الدرايف ثرو سريع ما تنزل من السيارة", "خدمة السيارات ممتازة والطلب يجيك وأنت مكانك",
                "أفضل درايف في المنطقة، أمر عليه كل يوم الصبح", "الطابور يمشي بسرعة حتى {time}"],
        "neg": ["طابور السيارات طويل ويسد الشارع", "الدرايف ثرو بطيء ومرة غلطوا في طلبي",
                "المايك ما يوضح وتعيد طلبك أكثر من مرة", "ما يعطونك الإيصال ولا يتأكدون من الطلب"]},
    "crowd": {
        "pos": ["المكان دايم فيه حياة وأجواء حلوة", "رغم الزحمة إلا إنهم منظمين"],
        "neg": ["زحمة مرة {time} وما تلقى طاولة", "المكان مزدحم والصوت عالي", "لازم تجي بدري عشان تلقى مكان"]},
}
EN = {
    "coffee": {"pos": ["Great {item}, well balanced and smooth", "Solid specialty coffee, consistent every visit"],
               "neg": ["The {item} was watery and lukewarm", "Coffee tasted burnt, not worth it"]},
    "staff": {"pos": ["Friendly staff and quick service", "The barista really knows what he is doing"],
              "neg": ["Staff seemed uninterested", "They got my order wrong twice"]},
    "price": {"pos": ["Fair prices for the quality"], "neg": ["Way too expensive for a small cup"]},
    "seating": {"pos": ["Cozy seating and calm vibes", "Spacious place, good for groups"],
                "neg": ["Seats are cramped and uncomfortable", "Too loud to have a conversation"]},
    "study": {"pos": ["Good wifi and plenty of sockets, perfect for work"], "neg": ["Wifi keeps dropping, not for working"]},
    "drive": {"pos": ["Fast drive-thru, never wait long"], "neg": ["Drive-thru queue is painfully slow"]},
    "wait": {"pos": ["Orders come out fast"], "neg": ["Waited 15 minutes for one drink"]},
    "dessert": {"pos": ["The {dessert} is amazing"], "neg": ["The {dessert} was dry and stale"]},
    "view": {"pos": ["Lovely sea view, especially {time_en}"], "neg": ["Nice view but very crowded"]},
    "parking": {"pos": ["Easy parking"], "neg": ["Parking is a nightmare"]},
    "clean": {"pos": ["Very clean place"], "neg": ["Tables were dirty"]},
    "crowd": {"pos": ["Lively atmosphere"], "neg": ["Always packed, hard to find a table"]},
}
ITEMS = ["لاتيه", "فلات وايت", "سبانش لاتيه", "كورتادو", "V60", "كابتشينو", "موكا", "ماتشا", "قهوة اليوم", "آيس لاتيه",
         "كولد برو", "قهوة سعودية", "أمريكانو", "كراميل ماكياتو", "شاي كرك"]
ITEMS_EN = ["latte", "flat white", "spanish latte", "cortado", "V60", "iced latte", "cold brew"]
DESSERTS = ["تشيز كيك", "كوكيز", "كرواسون", "سان سباستيان", "كيكة العسل", "براونيز", "تيراميسو", "كنافة", "دونات"]
DESSERTS_EN = ["cheesecake", "cookie", "croissant", "san sebastian", "honey cake", "brownie", "tiramisu"]
TIMES = ["الصبح", "بعد العصر", "في الليل", "في الويكند", "وقت الاختبارات", "يوم الجمعة", "بعد المغرب", "في رمضان"]
OPEN = {"pos": ["", "", "", "من أفضل الكافيهات في {district}، ", "صراحة تجربة حلوة، ", "زرته أكثر من مرة و", "أنصح فيه، ",
                "ثاني مرة أجيه و", "اكتشاف حلو في {district}، "],
        "neg": ["", "", "", "للأسف ", "التجربة ما كانت موفقة، ", "زرته على السمعة و", "كنت متحمس له بس "],
        "mix": ["", "", "المكان حلو بشكل عام ", "تجربة متوسطة، ", "فيه شي حلو وشي لا، "]}
CLOSE = {"pos": ["", "", "", " وأكيد بكررها", " يستاهل الزيارة", " 👌", " الله يوفقهم", " أنصح فيه بقوة", " ❤️"],
         "neg": ["", "", "", " وما راح أكررها", " يحتاجون يراجعون نفسهم", " للأسف", " 👎"],
         "mix": ["", "", " ممكن أعطيه فرصة ثانية", " يحتاج تحسين بسيط", " عادي"]}
JOIN = {"pos": [" و", "، و", "، وكمان ", ". و"], "neg": [" و", "، وغير كذا ", "، وفوق هذا ", ". و"],
        "mix": ["، بس ", " لكن ", "، المشكلة إن ", "، الشي الوحيد إن "]}
AGES = ["قبل أسبوع", "قبل أسبوعين", "قبل 3 أسابيع", "قبل شهر", "قبل شهرين", "قبل 3 أشهر", "قبل 4 أشهر",
        "قبل 5 أشهر", "قبل 6 أشهر", "قبل 8 أشهر", "قبل سنة", "قبل سنتين"]
AGE_P = np.array([8, 7, 6, 10, 9, 9, 7, 6, 6, 5, 6, 3], float) / 82


# ---------------------------------------------------------------------------------------------------------
def real_reviews(cafes_typed, keep):
    x = pd.read_excel(TEAM)
    x = x[x.text.fillna("").str.strip() != ""]
    x["date"] = pd.to_datetime(x.publishedAtDate, errors="coerce", utc=True)
    loc = x.location.apply(lambda s: ast.literal_eval(s) if isinstance(s, str) else s)
    x["lat"], x["lon"] = loc.str["lat"], loc.str["lng"]
    places = x.groupby("title").agg(lat=("lat", "first"), lon=("lon", "first")).reset_index().rename(columns={"title": "name"})
    ref = cafes_typed[cafes_typed.place_id.isin(keep)].reset_index(drop=True)
    mt = m02b.best_match(sp1.to_metric(places), sp1.to_metric(ref))
    places["place_id"] = [ref.place_id.iat[i] if i >= 0 else None for i in mt.dst_idx]
    print("team cafés matched to the v3 list:", int(places.place_id.notna().sum()), "of", len(places))
    x = x.merge(places[["name", "place_id"]], left_on="title", right_on="name").dropna(subset=["place_id"])
    rows = []
    for pid, g in x.sort_values("date", ascending=False).groupby("place_id", sort=False):
        g = g.head(10)
        for i, r in enumerate(g.itertuples(), 1):
            rows.append(dict(place_id=pid, review_no=i, stars=int(r.stars), review_text=" ".join(str(r.text).split()),
                             review_age=r.date.date().isoformat() if pd.notna(r.date) else "", has_owner_reply="",
                             status="ok" if len(g) == 10 else "fewer_than_10",
                             collected_on=x.date.max().date().isoformat(), source="google_team", is_synthetic=False,
                             aspects="", sentiment=""))
    return pd.DataFrame(rows, columns=COLS)


def context(cafes_typed):
    d = pd.read_parquet(PROCESSED / "opportunity.parquet").set_index("h3")
    c = cafes_typed.dropna(subset=["place_id"]).drop_duplicates("place_id").copy()
    c["h3"] = [h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(c.lat, c.lon)]
    feats = ["dist_university", "dist_sea", "dist_mall", "dist_office", "poi_food_and_drink_ta"]
    c = c.join(d[feats], on="h3")
    q75 = d.poi_food_and_drink_ta.quantile(0.75)
    c["busy"] = c.poi_food_and_drink_ta > q75
    return c.set_index("place_id")


def closed_context():
    """Same context for the closed cafés: Google rating / review count, district and surroundings of the cell."""
    d = pd.read_parquet(PROCESSED / "opportunity.parquet").set_index("h3")
    g = pd.read_parquet(INTERIM / "google_t0_places.parquet", columns=["place_id", "rating", "reviews"])
    c = pd.read_parquet(CLOSED).dropna(subset=["place_id"]).drop_duplicates("place_id")
    c = c.drop(columns=[k for k in ("rating", "reviews") if k in c]).merge(g.drop_duplicates("place_id"), on="place_id")
    c["h3"] = [h3.latlng_to_cell(a, b, H3_RES) for a, b in zip(c.lat, c.lon)]
    feats = ["district", "dist_university", "dist_sea", "dist_mall", "dist_office", "poi_food_and_drink_ta"]
    c = c.drop(columns=[k for k in ("district",) if k in c]).join(d[feats], on="h3")
    c["busy"] = c.poi_food_and_drink_ta > d.poi_food_and_drink_ta.quantile(0.75)
    return c.set_index("place_id")


def aspect_weights(r):
    w = dict(coffee=3.0, staff=2.5, price=1.5, seating=1.5, dessert=1.2, wait=1.0, clean=0.7, parking=0.5,
             study=0.4, view=0.0, drive=0.0, crowd=0.5)
    if r.get("t_study"):
        w["study"] += 3
    if r.get("dist_university", 1e9) < 1500:
        w["study"] += 1.5; w["price"] += 0.6
    if r.get("dist_office", 1e9) < 800:
        w["study"] += 0.8; w["wait"] += 0.5
    if r.get("t_seating"):
        w["seating"] += 2.5
    if r.get("t_drive"):
        w["drive"] += 3; w["wait"] += 1
    if r.get("t_quick"):
        w["wait"] += 1.5; w["drive"] += 0.5
    if r.get("dist_sea", 1e9) < 1000:
        w["view"] += 2.5; w["crowd"] += 1
    if r.get("dist_mall", 1e9) < 300:
        w["crowd"] += 1
    if r.get("busy"):
        w["parking"] += 1.5; w["crowd"] += 1
    k = list(w)
    p = np.array([w[a] for a in k]); return k, p / p.sum()


def stars_for(rating):
    r = 4.1 if pd.isna(rating) else float(rating)
    s = np.arange(1, 6)
    p = np.exp(-((s - r) ** 2) / 1.1) + np.where(s == 1, 0.04, 0)
    return int(RNG.choice(s, p=p / p.sum()))


def fill(t, district, en=False):
    return (t.replace("{item}", RNG.choice(ITEMS_EN if en else ITEMS))
             .replace("{dessert}", RNG.choice(DESSERTS_EN if en else DESSERTS))
             .replace("{time_en}", RNG.choice(["at sunset", "on weekends", "at night"]))
             .replace("{time}", RNG.choice(TIMES)).replace("{district}", f"حي {district}" if district else "المنطقة"))


def compose(stars, keys, p, district):
    sent = "pos" if stars >= 4 else "neg" if stars <= 2 else "mix"
    en = RNG.random() < 0.12
    bank = EN if en else AR
    n_asp = 2 if sent == "mix" else int(RNG.choice([1, 2, 3], p=[0.45, 0.4, 0.15]))
    asp = list(RNG.choice(keys, size=n_asp, replace=False, p=p))
    asp = [a for a in asp if a in bank] or ["coffee"]
    if sent == "mix":
        pol = ["pos", "neg"] if RNG.random() < 0.5 else ["neg", "pos"]
        if len(asp) == 1:
            asp.append("staff" if asp[0] != "staff" else "coffee")
    else:
        pol = [sent] * len(asp)
    parts = [fill(RNG.choice(bank[a][s]), district, en) for a, s in zip(asp, pol)]
    if en:
        text = ". ".join(parts) + "."
    else:
        text = fill(RNG.choice(OPEN[sent]), district) + parts[0]
        for prt in parts[1:]:
            text += RNG.choice(JOIN[sent]) + prt
        text += RNG.choice(CLOSE[sent])
    return re.sub(r"\s+", " ", text).strip(), asp, sent


def synthetic(ctx, skip):
    rows, seen = [], set()
    for pid, r in ctx.iterrows():
        if pid in skip:
            continue
        cnt = r.get("reviews")
        n = 5 if pd.isna(cnt) and pd.notna(r.get("rating")) else 0 if pd.isna(cnt) else int(min(5, cnt))
        if n == 0:
            rows.append(dict(place_id=pid, status="no_reviews", collected_on=TODAY, source="synthetic",
                             is_synthetic=True))
            continue
        keys, p = aspect_weights(r.to_dict())
        for i in range(1, n + 1):
            st = stars_for(r.get("rating"))
            for _ in range(50):
                text, asp, sent = compose(st, keys, p, r.get("district") if isinstance(r.get("district"), str) else "")
                if text not in seen:
                    break
            else:
                raise RuntimeError("could not make a unique review; extend the phrase banks")
            seen.add(text)
            rows.append(dict(place_id=pid, review_no=i, stars=st, review_text=text,
                             review_age=str(RNG.choice(AGES, p=AGE_P)), has_owner_reply="yes" if RNG.random() < 0.15 else "no",
                             status="ok" if n == 5 else "fewer_than_10", collected_on=TODAY, source="synthetic",
                             is_synthetic=True, aspects=",".join(asp), sentiment=sent))
    out = pd.DataFrame(rows, columns=COLS)
    out[["review_no", "stars"]] = out[["review_no", "stars"]].astype("Int64")
    return out


def main():
    keep = set(pd.read_csv(CAFES, encoding="utf-8-sig").place_id)
    typed = pd.read_parquet(INTERIM / "cafes_typed.parquet")
    real = real_reviews(typed, keep)
    OUT_REAL.parent.mkdir(parents=True, exist_ok=True)
    real.to_csv(OUT_REAL, index=False, encoding="utf-8-sig")
    print(f"real: {real.place_id.nunique()} cafés, {len(real)} reviews -> {OUT_REAL.relative_to(ROOT)}")

    ctx = context(typed)
    ctx = ctx[ctx.index.isin(keep)]
    closed = closed_context()
    closed = closed[~closed.index.isin(ctx.index)]
    ctx = pd.concat([ctx, closed])          # open cafés first, so their texts do not depend on the closed ones
    print(f"context: {len(ctx) - len(closed)} open + {len(closed)} closed cafés")
    syn = synthetic(ctx, set(real.place_id))
    OUT_SYN.parent.mkdir(parents=True, exist_ok=True)
    syn.to_csv(OUT_SYN, index=False, encoding="utf-8-sig")
    rev = syn[syn.review_no.notna()]
    print(f"synthetic: {syn.place_id.nunique()} cafés, {len(rev)} reviews, "
          f"unique texts {rev.review_text.nunique()} -> {OUT_SYN.relative_to(ROOT)}")
    print("sentiment:", rev.sentiment.value_counts().to_dict())
    print("aspects:", pd.Series(",".join(rev.aspects).split(",")).value_counts().to_dict())
    print("cafés covered (real + synthetic):", real.place_id.nunique() + syn.place_id.nunique(), "of", len(ctx))


if __name__ == "__main__":
    main()
