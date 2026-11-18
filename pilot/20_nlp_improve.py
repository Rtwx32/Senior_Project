"""Step 20 - raise the Jeddah accuracy of the review models with published techniques, and keep the best.

Baseline (19_nlp_jeddah.py, 5-fold CV over the 300 hand-labelled Jeddah reviews, training = Riyadh + the other
4/5 of Jeddah): macro-F1 sentiment 0.645, aspect 0.632; the plan asks for 0.80.

Techniques tried (each scored with the same 5-fold CV; the 300 labelled reviews are never in any extra training set):
  weak     Star ratings as sentiment labels for the 5,019 unlabelled Jeddah reviews: 1-2 stars -> سلبي, 4-5 -> ايجابي
           (3 stars left out: in the hand labels they are mostly not neutral). Distant supervision from ratings as in
           the Arabic review corpora LABR (Aly & Atiya, ACL 2013) and HARD (Elnagar et al. 2018). Sentiment only.
  weighted Class-weighted loss (inverse frequency), for the rare neutral class.
  dapt     Domain-adaptive pretraining: MARBERTv2 (Abdul-Mageed et al., ACL 2021) continues masked-language-model
           training on the unlabelled Jeddah and Riyadh review texts before fine-tuning (Gururangan et al., ACL 2020,
           "Don't Stop Pretraining").
  self     Self-training for aspect: the fold's model labels the unlabelled Jeddah reviews, predictions with
           probability >= SELF_CONF are added to training and the model is retrained (Du et al., NAACL 2021).
  ensemble Average of the class probabilities of the best TF-IDF and the best MARBERT configuration.

Metrics: macro-F1 over 3 sentiment classes (the plan's metric), macro-F1 over positive/negative only (what the
complaint summary uses; a neutral prediction counts as an error), aspect macro-F1 on the main aspect, and aspect
"lenient" accuracy: correct when the prediction is the main aspect or one of the review's extra aspects
(extra_aspects column; many Jeddah reviews discuss several aspects).
Selection rule, fixed before running: per task, the configuration with the highest CV macro-F1 is retrained on
Riyadh + all labelled Jeddah (+ its extra data) and replaces data/models/nlp_<task>; the reviews are re-scored and
the district summaries rewritten with 19_nlp_jeddah.py's functions.

Run from pilot/ (GPU):  python 20_nlp_improve.py
Outputs: outputs/tables_v3/nlp_improvement.csv (every configuration), nlp_jeddah_confusion.csv, district summaries
"""
import importlib
import json
import os
import time

os.environ["PIPELINE_VERSION"] = "v3"

import numpy as np                                    # noqa: E402
import pandas as pd                                   # noqa: E402
import torch                                          # noqa: E402
from sklearn.metrics import accuracy_score, f1_score  # noqa: E402
from sklearn.model_selection import StratifiedKFold   # noqa: E402
from torch.utils.data import DataLoader               # noqa: E402
from transformers import (AutoModelForMaskedLM, AutoModelForSequenceClassification, AutoTokenizer,  # noqa: E402
                          DataCollatorForLanguageModeling)

from config import INTERIM, RAW, ROOT, SEED, TAB      # noqa: E402

m19 = importlib.import_module("19_nlp_jeddah")
normalize, boot_f1, ASPECTS, DEV, MAX_LEN = m19.normalize, m19.boot_f1, m19.ASPECTS, m19.DEV, m19.MAX_LEN
MARBERT = "UBC-NLP/MARBERTv2"
DAPT_DIR = ROOT / "data" / "models" / "marbert_dapt"
REP = m19.JED_REPEAT
SELF_CONF = 0.9
POS, NEG, NEU = "ايجابي", "سلبي", "محايد"


# --- models with probabilities and optional class weights ------------------------------------------------------
class Tfidf(m19.Tfidf):
    def proba(self, x):
        p = self.m.predict_proba([normalize(t) for t in x])
        self.labels = list(self.m.classes_)
        return p


class Bert(m19.Bert):
    def __init__(self, name, weighted=False, epochs=3, lr=3e-5):
        super().__init__(str(name), epochs=epochs, lr=lr)
        self.weighted = weighted

    def fit(self, x, y):
        self.labels = sorted(set(y))
        lid = {l: i for i, l in enumerate(self.labels)}
        self.tok = AutoTokenizer.from_pretrained(self.name)
        torch.manual_seed(SEED)
        self.model = AutoModelForSequenceClassification.from_pretrained(self.name, num_labels=len(self.labels)).to(DEV)
        enc = self.tok([normalize(t) for t in x], truncation=True, padding="max_length", max_length=MAX_LEN,
                       return_tensors="pt")
        yy = torch.tensor([lid[l] for l in y])
        counts = np.bincount(yy.numpy(), minlength=len(self.labels))
        w = torch.tensor(len(yy) / (len(self.labels) * np.maximum(counts, 1)), dtype=torch.float).to(DEV)
        loss_fn = torch.nn.CrossEntropyLoss(weight=w if self.weighted else None)
        dl = DataLoader(list(zip(enc["input_ids"], enc["attention_mask"], yy)), batch_size=self.bs, shuffle=True,
                        generator=torch.Generator().manual_seed(SEED))
        opt = torch.optim.AdamW(self.model.parameters(), lr=self.lr, weight_decay=0.01)
        steps = self.epochs * len(dl)
        sched = torch.optim.lr_scheduler.LambdaLR(
            opt, lambda s: min(1.0, (s + 1) / (0.1 * steps)) * max(0.0, (steps - s) / steps))
        self.model.train()
        for _ in range(self.epochs):
            for ids, att, lab in dl:
                logits = self.model(input_ids=ids.to(DEV), attention_mask=att.to(DEV)).logits
                loss_fn(logits, lab.to(DEV)).backward(); opt.step(); sched.step(); opt.zero_grad()
        self.model.eval()
        return self

    @torch.no_grad()
    def proba(self, x, bs=128):
        out, x = [], [normalize(t) for t in x]
        for i in range(0, len(x), bs):
            enc = self.tok(x[i:i + bs], truncation=True, padding=True, max_length=MAX_LEN, return_tensors="pt")
            out.append(torch.softmax(self.model(**{k: v.to(DEV) for k, v in enc.items()}).logits, -1).cpu().numpy())
        return np.vstack(out)

    def predict(self, x):
        return [self.labels[i] for i in self.proba(x).argmax(1)]


class Ensemble:
    def __init__(self, members):
        self.members = members

    def fit(self, x, y):
        for m in self.members:
            m.fit(x, y)
        self.labels = sorted(set(y))
        return self

    def proba(self, x):
        ps = []
        for m in self.members:
            p = m.proba(x)
            idx = [list(m.labels).index(l) for l in self.labels]
            ps.append(p[:, idx])
        return np.mean(ps, axis=0)

    def predict(self, x):
        return [self.labels[i] for i in self.proba(x).argmax(1)]

    def save(self, path):
        path.mkdir(parents=True, exist_ok=True)
        for i, m in enumerate(self.members):
            m.save(path / f"member_{i}")
        json.dump({"labels": self.labels, "members": len(self.members)}, open(path / "ensemble.json", "w",
                                                                              encoding="utf-8"), ensure_ascii=False)


# --- data ----------------------------------------------------------------------------------------------------
def unlabelled(labelled_texts):
    """Real Jeddah reviews (Arabic) minus every text that is in the hand-labelled test set."""
    r = m19.real_reviews()
    seen = {normalize(t) for t in labelled_texts}
    return r[~r.text.map(normalize).isin(seen)].reset_index(drop=True)


def weak_sentiment(unl):
    w = unl[unl.stars.isin([1, 2, 4, 5])].copy()
    w["label"] = np.where(w.stars <= 2, NEG, POS)
    neg = w[w.label == NEG]
    pos = w[w.label == POS].sample(min(len(w[w.label == POS]), int(1.5 * len(neg))), random_state=SEED)
    return pd.concat([neg, pos]).sample(frac=1, random_state=SEED)


def domain_pretrain(texts, epochs=3, lr=5e-5, bs=32):
    """Continue MARBERTv2's masked-LM training on in-domain review texts (Gururangan et al. 2020)."""
    if (DAPT_DIR / "config.json").exists():
        print("DAPT model already there:", DAPT_DIR)
        return
    tok = AutoTokenizer.from_pretrained(MARBERT)
    torch.manual_seed(SEED)
    model = AutoModelForMaskedLM.from_pretrained(MARBERT).to(DEV)
    enc = tok([normalize(t) for t in texts], truncation=True, max_length=MAX_LEN)
    coll = DataCollatorForLanguageModeling(tok, mlm_probability=0.15)
    feats = [{"input_ids": i, "attention_mask": a} for i, a in zip(enc["input_ids"], enc["attention_mask"])]
    dl = DataLoader(feats, batch_size=bs, shuffle=True, collate_fn=coll, generator=torch.Generator().manual_seed(SEED))
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    model.train()
    for ep in range(epochs):
        tot = 0
        for b in dl:
            loss = model(**{k: v.to(DEV) for k, v in b.items()}).loss
            loss.backward(); opt.step(); opt.zero_grad(); tot += loss.item()
        print(f"  DAPT epoch {ep + 1}: mean MLM loss {tot / len(dl):.3f}", flush=True)
    DAPT_DIR.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(DAPT_DIR); tok.save_pretrained(DAPT_DIR)
    del model; torch.cuda.empty_cache()


# --- experiments ---------------------------------------------------------------------------------------------
def lenient_hits(jt, pred):
    extra = jt.extra_aspects.fillna("").map(lambda s: {p.split(":")[0] for p in s.split("؛") if p})
    return np.array([p == m or p in e for p, m, e in zip(pred, jt.aspect, extra)])


def run_config(task, name, make, riy, col, jt, y, extra=None, self_pool=None):
    """5-fold CV over the Jeddah labels. extra: (texts, labels) added to every fold; self_pool: texts for self-training."""
    p = np.empty(len(y), dtype=object)
    t0 = time.time()
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=SEED).split(jt, y):
        x_tr = riy.Review.tolist() + jt.text.iloc[tr].tolist() * REP
        y_tr = riy[col].tolist() + list(y[tr]) * REP
        if extra is not None:
            x_tr, y_tr = x_tr + extra[0], y_tr + extra[1]
        m = make().fit(x_tr, y_tr)
        if self_pool is not None:
            pr = m.proba(self_pool)
            keep = pr.max(1) >= SELF_CONF
            m = make().fit(x_tr + [t for t, k in zip(self_pool, keep) if k],
                           y_tr + [m.labels[i] for i, k in zip(pr.argmax(1), keep) if k])
        p[te] = m.predict(jt.text.iloc[te].tolist())
        del m; torch.cuda.empty_cache()
    f, (lo, hi) = f1_score(y, p, average="macro"), boot_f1(y, p)
    row = dict(task=task, config=name, macro_f1=round(f, 3), ci_low=round(lo, 3), ci_high=round(hi, 3),
               accuracy=round(accuracy_score(y, p), 3), n=len(y), minutes=round((time.time() - t0) / 60, 1))
    if task == "sentiment":
        m2 = np.isin(y, [POS, NEG])
        row["posneg_macro_f1"] = round(f1_score(y[m2], p[m2], labels=[POS, NEG], average="macro"), 3)
    else:
        row["lenient_accuracy"] = round(lenient_hits(jt, p).mean(), 3)
    print(row, flush=True)
    return row, p


def main():
    riy = pd.read_excel(RAW / "arabic_cafe_reviews_riyadh_zenodo17781916.xlsx").dropna()
    jed = pd.read_csv(INTERIM / "jeddah_reviews_labeled.csv")
    unl = unlabelled(jed.text)
    weak = weak_sentiment(unl)
    print(f"unlabelled Jeddah reviews: {len(unl)}; weak sentiment labels: {weak.label.value_counts().to_dict()}")
    domain_pretrain(unl.text.tolist() + riy.Review.tolist())

    rows, preds, makers = [], {}, {}
    plan = {
        "sentiment": [
            ("tfidf", lambda: Tfidf(), None),
            ("tfidf + weak", lambda: Tfidf(), "weak"),
            ("marbert + weak", lambda: Bert(MARBERT), "weak"),
            ("marbert + weak + weighted", lambda: Bert(MARBERT, weighted=True), "weak"),
            ("marbert-dapt + weak + weighted", lambda: Bert(DAPT_DIR, weighted=True), "weak"),
        ],
        "aspect": [
            ("marbert", lambda: Bert(MARBERT), None),
            ("marbert-dapt", lambda: Bert(DAPT_DIR), None),
            ("marbert-dapt + weighted", lambda: Bert(DAPT_DIR, weighted=True), None),
            ("marbert-dapt + self-training", lambda: Bert(DAPT_DIR), "self"),
            ("tfidf", lambda: Tfidf(), None),
        ],
    }
    for task, col in m19.TASKS.items():
        jt = (jed if task == "sentiment" else jed[jed.aspect.isin(ASPECTS)]).reset_index(drop=True)
        y = jt[task].values
        for name, make, kind in plan[task]:
            extra = (weak.text.tolist(), weak.label.tolist()) if kind == "weak" else None
            pool = unl.text.tolist() if kind == "self" else None
            row, p = run_config(task, name, make, riy, col, jt, y, extra, pool)
            rows.append(row); preds[(task, name)] = p; makers[(task, name)] = (make, kind)
        # ensemble of the best TF-IDF and the best MARBERT configuration of this task
        tr_rows = [r for r in rows if r["task"] == task]
        bt = max((r for r in tr_rows if r["config"].startswith("tfidf")), key=lambda r: r["macro_f1"])["config"]
        bb = max((r for r in tr_rows if r["config"].startswith("marbert")), key=lambda r: r["macro_f1"])["config"]
        kind = makers[(task, bb)][1]
        ens = lambda bt=bt, bb=bb: Ensemble([makers[(task, bt)][0](), makers[(task, bb)][0]()])  # noqa: E731
        extra = (weak.text.tolist(), weak.label.tolist()) if kind == "weak" else None
        name = f"ensemble: {bt} | {bb}"
        row, p = run_config(task, name, ens, riy, col, jt, y, extra, unl.text.tolist() if kind == "self" else None)
        rows.append(row); preds[(task, name)] = p; makers[(task, name)] = (ens, kind)

    res = pd.DataFrame(rows)
    base = {"sentiment": 0.645, "aspect": 0.632}
    res["gain_vs_19"] = res.apply(lambda r: round(r.macro_f1 - base[r.task], 3), axis=1)
    res["meets_0.80"] = res.macro_f1 >= 0.80
    best = res.loc[res.groupby("task").macro_f1.idxmax()]
    res["chosen"] = res.index.isin(best.index)
    res.to_csv(TAB / "nlp_improvement.csv", index=False, encoding="utf-8-sig")
    print(res.to_string(index=False))

    # retrain the chosen configuration on everything and replace the models used for scoring
    final, conf = {}, {}
    for _, r in best.iterrows():
        task, col = r.task, m19.TASKS[r.task]
        jt = (jed if task == "sentiment" else jed[jed.aspect.isin(ASPECTS)]).reset_index(drop=True)
        make, kind = makers[(task, r.config)]
        x = riy.Review.tolist() + jt.text.tolist() * REP
        yy = riy[col].tolist() + jt[task].tolist() * REP
        if kind == "weak":
            x, yy = x + weak.text.tolist(), yy + weak.label.tolist()
        m = make().fit(x, yy)
        if kind == "self":
            pr = m.proba(unl.text.tolist()); keep = pr.max(1) >= SELF_CONF
            m = make().fit(x + unl.text[keep].tolist(), yy + [m.labels[i] for i in pr.argmax(1)[keep]])
        m.save(ROOT / "data" / "models" / f"nlp_{task}")
        final[task] = m
        conf[task] = pd.crosstab(pd.Series(jt[task].values, name="manual"),
                                 pd.Series(preds[(task, r.config)], name="model"))
        print(f"{task}: final = {r.config} (CV macro-F1 {r.macro_f1})")
    pd.concat(conf, names=["task"]).to_csv(TAB / "nlp_jeddah_confusion.csv", encoding="utf-8-sig")

    m19.SCORED.mkdir(parents=True, exist_ok=True)
    for name, df, min_rev, out in [("real", m19.real_reviews(), 20, "district_review_summary.csv"),
                                   ("demo", m19.demo_reviews(), 10, "district_review_summary_demo.csv")]:
        df["sentiment_pred"] = final["sentiment"].predict(df.text.tolist())
        df["aspect_pred"] = final["aspect"].predict(df.text.tolist())
        df.to_parquet(m19.SCORED / f"jeddah_{name}_scored.parquet")
        s = m19.summary(df, min_rev)
        if name == "demo":
            s.insert(0, "SYNTHETIC_DEMO_DATA", True)
        s.to_csv(TAB / out, index=False, encoding="utf-8-sig")
        sent = df.sentiment_pred.map({NEG: -1, NEU: 0, POS: 1})
        print(f"{name}: corr(stars, predicted sentiment) = {np.corrcoef(df.stars, sent)[0, 1]:.2f}")


if __name__ == "__main__":
    main()
