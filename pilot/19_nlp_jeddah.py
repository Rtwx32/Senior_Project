"""Step 19 - review NLP for Jeddah: train on Riyadh, test on Jeddah, summarise complaints and praise per district
(plan steps 9.2 and 9.3).

Training data: 3,000 Riyadh café reviews with aspect + sentiment labels (Al-Dossari 2025, CC BY 4.0).
Test data:     300 Jeddah reviews labelled by hand (data/interim/jeddah_reviews_labeled.csv, 16_review_labels.py;
               one labeller, the team decided not to measure agreement). The model never sees them in training.
               Aspect is scored on the 207 reviews whose aspect is one of the 5 Riyadh classes ('أخرى' left out).

Models (same three as the feasibility test 09): TF-IDF char n-grams + logistic regression, fine-tuned CAMeLBERT-DA,
fine-tuned MARBERTv2. Each is trained on 80% of Riyadh; the model for each task is chosen on the other 20% of Riyadh,
so the Jeddah score is not inflated by picking the best model on the test set. All Jeddah scores are reported.
Criterion in the plan: macro-F1 >= 0.80 on Jeddah. 95% intervals from 1,000 bootstrap resamples of the Jeddah reviews.

Stage 2: the Riyadh-only models fall well short on Jeddah (macro-F1 about 0.59 sentiment, 0.48-0.56 aspect), so the
Jeddah labels are also used for training, scored honestly by 5-fold cross-validation over the Jeddah reviews (each
fold's model trains on Riyadh + 4/5 of Jeddah and is scored on the 1/5 it never saw). TF-IDF and MARBERTv2 are
compared; the better one per task is retrained on Riyadh + all Jeddah labels and used below.

Then the chosen models label every real Jeddah review (data/existing/All_Reviews.xlsx, Arabic texts) and the
synthetic demo reviews (data/synthetic/reviews_synthetic.csv), and per district we count the aspects of negative
and positive reviews: the top 3 complaints and the top 3 praises.

Run from pilot/ (GPU recommended):  python 19_nlp_jeddah.py
Outputs
  outputs/tables_v3/nlp_jeddah_transfer.csv          every model x task: Riyadh validation and Jeddah test scores
  outputs/tables_v3/nlp_jeddah_confusion.csv         chosen models on Jeddah
  outputs/tables_v3/district_review_summary.csv      REAL reviews only (cafés in the team's export)
  outputs/tables_v3/district_review_summary_demo.csv SYNTHETIC demo reviews, all districts (never for results)
  data/interim/reviews_scored/*.parquet               labelled reviews with text (git-ignored)
  data/models/nlp_{sentiment,aspect}/                 chosen models (git-ignored)
"""
import ast
import json
import os
import re
import time

os.environ["PIPELINE_VERSION"] = "v3"

import geopandas as gpd                                     # noqa: E402
import joblib                                               # noqa: E402
import numpy as np                                          # noqa: E402
import pandas as pd                                         # noqa: E402
import torch                                                # noqa: E402
from shapely import wkb                                     # noqa: E402
from sklearn.feature_extraction.text import TfidfVectorizer  # noqa: E402
from sklearn.linear_model import LogisticRegression         # noqa: E402
from sklearn.metrics import accuracy_score, f1_score        # noqa: E402
from sklearn.model_selection import StratifiedKFold, train_test_split  # noqa: E402
from sklearn.pipeline import make_pipeline                  # noqa: E402
from torch.utils.data import DataLoader                     # noqa: E402
from transformers import AutoModelForSequenceClassification, AutoTokenizer  # noqa: E402

from config import CRS_LL, INTERIM, RAW, ROOT, SEED, TAB    # noqa: E402

DEV = "cuda" if torch.cuda.is_available() else "cpu"
ASPECTS = ["المشروبات", "المأكولات", "الخدمة", "الجلسات", "الاسعار"]
TASKS = {"sentiment": "Result", "aspect": "Attribute"}
BERTS = {"camelbert-da": "CAMeL-Lab/bert-base-arabic-camelbert-da", "marbertv2": "UBC-NLP/MARBERTv2"}
MAX_LEN = 128
JED_REPEAT = 3        # Jeddah examples are repeated so ~240 of them are not drowned by 3,000 Riyadh ones
MODELS = ROOT / "data" / "models"
SCORED = INTERIM / "reviews_scored"


def normalize(s):
    s = re.sub(r"<br\s*/?>", " ", str(s))
    s = re.sub(r"[إأآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"\s+", " ", re.sub(r"(.)\1{2,}", r"\1", s)).strip()


# --- models -------------------------------------------------------------------------------------------------
class Tfidf:
    def fit(self, x, y):
        self.m = make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True),
                               LogisticRegression(max_iter=3000, class_weight="balanced", C=4.0))
        self.m.fit([normalize(t) for t in x], y)
        return self

    def predict(self, x):
        return list(self.m.predict([normalize(t) for t in x]))

    def save(self, path):
        path.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.m, path / "tfidf.joblib")


class Bert:
    def __init__(self, name, epochs=3, lr=3e-5, bs=32):
        self.name, self.epochs, self.lr, self.bs = name, epochs, lr, bs

    def fit(self, x, y):
        self.labels = sorted(set(y))
        lid = {l: i for i, l in enumerate(self.labels)}
        self.tok = AutoTokenizer.from_pretrained(self.name)
        torch.manual_seed(SEED)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.name, num_labels=len(self.labels)).to(DEV)
        enc = self.tok([normalize(t) for t in x], truncation=True, padding="max_length", max_length=MAX_LEN,
                       return_tensors="pt")
        yy = torch.tensor([lid[l] for l in y])
        g = torch.Generator().manual_seed(SEED)
        dl = DataLoader(list(zip(enc["input_ids"], enc["attention_mask"], yy)), batch_size=self.bs, shuffle=True,
                        generator=g)
        opt = torch.optim.AdamW(self.model.parameters(), lr=self.lr, weight_decay=0.01)
        steps = self.epochs * len(dl)
        sched = torch.optim.lr_scheduler.LambdaLR(
            opt, lambda s: min(1.0, (s + 1) / (0.1 * steps)) * max(0.0, (steps - s) / steps))
        self.model.train()
        for _ in range(self.epochs):
            for ids, att, lab in dl:
                out = self.model(input_ids=ids.to(DEV), attention_mask=att.to(DEV), labels=lab.to(DEV))
                out.loss.backward(); opt.step(); sched.step(); opt.zero_grad()
        self.model.eval()
        return self

    @torch.no_grad()
    def predict(self, x, bs=128):
        out = []
        x = [normalize(t) for t in x]
        for i in range(0, len(x), bs):
            enc = self.tok(x[i:i + bs], truncation=True, padding=True, max_length=MAX_LEN, return_tensors="pt")
            out += self.model(**{k: v.to(DEV) for k, v in enc.items()}).logits.argmax(-1).cpu().tolist()
        return [self.labels[p] for p in out]

    def save(self, path):
        self.model.save_pretrained(path); self.tok.save_pretrained(path)
        json.dump({"labels": self.labels, "base": self.name}, open(path / "labels.json", "w", encoding="utf-8"),
                  ensure_ascii=False)


def boot_f1(y, p, n=1000):
    rng = np.random.default_rng(SEED)
    y, p = np.asarray(y), np.asarray(p)
    vals = [f1_score(y[i], p[i], average="macro") for i in (rng.integers(0, len(y), len(y)) for _ in range(n))]
    return np.percentile(vals, 2.5), np.percentile(vals, 97.5)


# --- data ---------------------------------------------------------------------------------------------------
def districts_of(lat, lon):
    d = pd.read_parquet(RAW / "overture_districts_jeddah.parquet")
    poly = gpd.GeoDataFrame({"district": d["name"]}, geometry=d["wkb"].apply(lambda b: wkb.loads(bytes(b))), crs=CRS_LL)
    pts = gpd.GeoDataFrame(geometry=gpd.points_from_xy(lon, lat), crs=CRS_LL)
    j = gpd.sjoin(pts, poly, how="left", predicate="within")
    return j[~j.index.duplicated()].district.values


def real_reviews():
    x = pd.read_excel(ROOT / "data" / "existing" / "All_Reviews.xlsx")
    x = x[(x.originalLanguage == "ar") & x.text.fillna("").str.strip().ne("")].copy()
    loc = x.location.apply(lambda s: ast.literal_eval(s) if isinstance(s, str) else s)
    x["lat"], x["lon"] = loc.str["lat"], loc.str["lng"]
    x["district"] = districts_of(x.lat, x.lon)
    return x[["title", "district", "stars", "text"]].rename(columns={"title": "cafe"}).reset_index(drop=True)


def demo_reviews():
    s = pd.read_csv(ROOT / "data" / "synthetic" / "reviews_synthetic.csv", encoding="utf-8-sig").dropna(subset=["review_text"])
    typed = pd.read_parquet(INTERIM / "cafes_typed.parquet").drop_duplicates("place_id").set_index("place_id")
    s["district"] = s.place_id.map(typed.district)
    s["cafe"] = s.place_id.map(typed.name)
    return s.rename(columns={"review_text": "text"})[["cafe", "district", "stars", "text"]].reset_index(drop=True)


def summary(df, min_reviews):
    rows = []
    for dist, g in df.dropna(subset=["district"]).groupby("district"):
        if len(g) < min_reviews:
            continue
        neg, pos = g[g.sentiment_pred == "سلبي"], g[g.sentiment_pred == "ايجابي"]
        top = lambda s: "، ".join(f"{a} ({c / len(s):.0%})" for a, c in s.aspect_pred.value_counts().head(3).items())  # noqa: E731
        rows.append(dict(district=dist, cafes=g.cafe.nunique(), reviews=len(g),
                         share_negative=round(len(neg) / len(g), 3), share_positive=round(len(pos) / len(g), 3),
                         top_complaints=top(neg) if len(neg) else "", top_praise=top(pos) if len(pos) else ""))
    return pd.DataFrame(rows).sort_values("reviews", ascending=False)


# --- main ---------------------------------------------------------------------------------------------------
def main():
    riy = pd.read_excel(RAW / "arabic_cafe_reviews_riyadh_zenodo17781916.xlsx").dropna()
    jed = pd.read_csv(INTERIM / "jeddah_reviews_labeled.csv")
    test = {"sentiment": jed, "aspect": jed[jed.aspect.isin(ASPECTS)]}
    jcol = {"sentiment": "sentiment", "aspect": "aspect"}
    rows, chosen = [], {}
    for task, col in TASKS.items():
        tr, va = train_test_split(riy, test_size=0.2, random_state=SEED, stratify=riy[col])
        best = None
        for mname, make in [("tfidf_logistic", lambda: Tfidf())] + [(k, lambda v=v: Bert(v)) for k, v in BERTS.items()]:
            t0 = time.time()
            m = make().fit(tr.Review.tolist(), tr[col].tolist())
            f_val = f1_score(va[col], m.predict(va.Review.tolist()), average="macro")
            yj = test[task][jcol[task]].tolist()
            pj = m.predict(test[task].text.tolist())
            f_j, (lo, hi) = f1_score(yj, pj, average="macro"), boot_f1(yj, pj)
            rows.append(dict(task=task, model=mname, riyadh_val_macro_f1=round(f_val, 3),
                             jeddah_macro_f1=round(f_j, 3), jeddah_ci_low=round(lo, 3), jeddah_ci_high=round(hi, 3),
                             jeddah_accuracy=round(accuracy_score(yj, pj), 3), jeddah_n=len(yj),
                             seconds=round(time.time() - t0)))
            print(rows[-1], flush=True)
            if best is None or f_val > best[0]:
                best = (f_val, mname, m, pj)
        chosen[task] = best
        for r in rows:
            if r["task"] == task:
                r["chosen_on_riyadh_val"] = r["model"] == best[1]
    res = pd.DataFrame(rows)
    chosen = {t: v[1] for t, v in chosen.items()}
    torch.cuda.empty_cache()

    # stage 2: the Riyadh-only models miss Jeddah's longer, Hijazi reviews. Add Jeddah labels to the training data
    # and estimate the Jeddah score by 5-fold cross-validation: each fold's model sees Riyadh + the other 4/5 of
    # Jeddah (repeated JED_REPEAT times) and is scored on the held-out 1/5 it never saw.
    makers = {"tfidf_logistic": lambda: Tfidf(), "marbertv2": lambda: Bert(BERTS["marbertv2"])}
    cv_rows, final, preds_cv = [], {}, {}
    for task, col in TASKS.items():
        jt = test[task].reset_index(drop=True)
        y = jt[jcol[task]].values
        best = None
        for mname, make in makers.items():
            p = np.empty(len(y), dtype=object)
            for tr_i, te_i in StratifiedKFold(5, shuffle=True, random_state=SEED).split(jt, y):
                m = make().fit(riy.Review.tolist() + jt.text.iloc[tr_i].tolist() * JED_REPEAT,
                               riy[col].tolist() + list(y[tr_i]) * JED_REPEAT)
                p[te_i] = m.predict(jt.text.iloc[te_i].tolist())
                del m; torch.cuda.empty_cache()
            f, (lo, hi) = f1_score(y, p, average="macro"), boot_f1(y, p)
            cv_rows.append(dict(task=task, model=mname, training="Riyadh + Jeddah (5-fold CV)",
                                jeddah_macro_f1=round(f, 3), jeddah_ci_low=round(lo, 3), jeddah_ci_high=round(hi, 3),
                                jeddah_accuracy=round(accuracy_score(y, p), 3), jeddah_n=len(y)))
            print(cv_rows[-1], flush=True)
            if best is None or f > best[0]:
                best = (f, mname, p)
        preds_cv[task] = (y, best[2])
        final[task] = makers[best[1]]().fit(riy.Review.tolist() + jt.text.tolist() * JED_REPEAT,
                                            riy[col].tolist() + list(y) * JED_REPEAT)
        final[task].save(MODELS / f"nlp_{task}")
        print(f"{task}: final model {best[1]} on Riyadh + all Jeddah labels -> data/models/nlp_{task}")
        for r in cv_rows:
            if r["task"] == task:
                r["chosen"] = r["model"] == best[1]
    res = pd.concat([res.assign(training="Riyadh only"), pd.DataFrame(cv_rows)], ignore_index=True)
    res["meets_0.80"] = res.jeddah_macro_f1 >= 0.80
    res.to_csv(TAB / "nlp_jeddah_transfer.csv", index=False, encoding="utf-8-sig")
    conf = pd.concat({t: pd.crosstab(pd.Series(y, name="manual"), pd.Series(p, name="model"))
                      for t, (y, p) in preds_cv.items()}, names=["task"])
    conf.to_csv(TAB / "nlp_jeddah_confusion.csv", encoding="utf-8-sig")
    chosen = {t: (None, None, m) for t, m in final.items()}

    SCORED.mkdir(parents=True, exist_ok=True)
    for name, df, min_rev, out in [("real", real_reviews(), 20, "district_review_summary.csv"),
                                   ("demo", demo_reviews(), 10, "district_review_summary_demo.csv")]:
        df["sentiment_pred"] = chosen["sentiment"][2].predict(df.text.tolist())
        df["aspect_pred"] = chosen["aspect"][2].predict(df.text.tolist())
        df.to_parquet(SCORED / f"jeddah_{name}_scored.parquet")
        s = summary(df, min_rev)
        if name == "demo":
            s.insert(0, "SYNTHETIC_DEMO_DATA", True)
        s.to_csv(TAB / out, index=False, encoding="utf-8-sig")
        sent = df.sentiment_pred.map({"سلبي": -1, "محايد": 0, "ايجابي": 1})
        print(f"{name}: {len(df)} reviews, {df.district.nunique()} districts; "
              f"corr(stars, predicted sentiment) = {np.corrcoef(df.stars, sent)[0, 1]:.2f}")
    print(res.to_string(index=False))


if __name__ == "__main__":
    main()
