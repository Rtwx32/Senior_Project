"""Step 9 - feasibility of the Arabic review layer (aspect + sentiment).

Data: 3,000 Riyadh café reviews, 3-annotator majority labels, CC BY 4.0
      (Al-Dossari 2025, Zenodo doi:10.5281/zenodo.17781916). No personal data.
Tests (same stratified 80/20 split, seed 42):
  1. TF-IDF char n-grams + logistic regression (baseline)
  2. effect of the original report's preprocessing (stop-word removal incl. negations)
  3. pretrained CAMeLBERT-DA sentiment model, no training (zero-shot transfer)
  4. fine-tuned CAMeLBERT-DA and MARBERTv2 (3 epochs, GPU)
Metric: macro-F1. Output: outputs/tables/nlp_feasibility.csv
"""
import re
import time

import numpy as np
import pandas as pd
import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.model_selection import train_test_split
from torch.utils.data import DataLoader
from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

from config import RAW, SEED, TAB

DEV = "cuda" if torch.cuda.is_available() else "cpu"
NEGATIONS = ["لا", "ما", "مو", "مب", "غير", "ليس", "مافي", "ماهو", "لم", "لن"]
STOP = set("في من على الى إلى عن مع هذا هذه ذلك كان كانت هو هي انا و او أو ثم جدا جداً كل بس".split()) | set(NEGATIONS)


def normalize(s):
    s = re.sub(r"[إأآ]", "ا", str(s)).replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"(.)\1{2,}", r"\1", s)


def strip_stop(s):
    return " ".join(w for w in str(s).split() if w not in STOP)


def tfidf_f1(tr, te, ytr, yte):
    vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), min_df=2, sublinear_tf=True)
    clf = LogisticRegression(max_iter=3000, class_weight="balanced", C=4.0)
    clf.fit(vec.fit_transform(tr), ytr)
    return f1_score(yte, clf.predict(vec.transform(te)), average="macro")


def finetune_f1(model_name, tr, te, ytr, yte, epochs=3, lr=3e-5, bs=32, max_len=64):
    labels = sorted(set(ytr))
    lid = {l: i for i, l in enumerate(labels)}
    tok = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForSequenceClassification.from_pretrained(model_name, num_labels=len(labels)).to(DEV)
    torch.manual_seed(SEED)
    enc = lambda xs: tok(list(xs), truncation=True, padding="max_length", max_length=max_len, return_tensors="pt")
    Xtr, Xte = enc(tr), enc(te)
    ytr_t = torch.tensor([lid[l] for l in ytr])
    dl = DataLoader(list(zip(Xtr["input_ids"], Xtr["attention_mask"], ytr_t)), batch_size=bs, shuffle=True)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=0.01)
    steps = epochs * len(dl)
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1.0, (s + 1) / (0.1 * steps)) * max(0.0, (steps - s) / steps))
    model.train()
    for _ in range(epochs):
        for ids, att, yy in dl:
            out = model(input_ids=ids.to(DEV), attention_mask=att.to(DEV), labels=yy.to(DEV))
            out.loss.backward(); opt.step(); sched.step(); opt.zero_grad()
    model.eval(); preds = []
    with torch.no_grad():
        for i in range(0, len(te), 128):
            logits = model(input_ids=Xte["input_ids"][i:i + 128].to(DEV),
                           attention_mask=Xte["attention_mask"][i:i + 128].to(DEV)).logits
            preds += logits.argmax(-1).cpu().tolist()
    return f1_score(yte, [labels[p] for p in preds], average="macro")


def main():
    d = pd.read_excel(RAW / "arabic_cafe_reviews_riyadh_zenodo17781916.xlsx").dropna()
    d["text"] = d["Review"].map(normalize)
    rows = []
    for task, col in [("sentiment (3 classes)", "Result"), ("aspect (5 classes)", "Attribute")]:
        tr, te = train_test_split(d, test_size=0.2, random_state=SEED, stratify=d[col])
        rows.append(dict(task=task, method="TF-IDF + logistic", macro_f1=tfidf_f1(tr.text, te.text, tr[col], te[col])))
        rows.append(dict(task=task, method="TF-IDF + logistic, report's stop-word removal (incl. negations)",
                         macro_f1=tfidf_f1(tr.text.map(strip_stop), te.text.map(strip_stop), tr[col], te[col])))
        for name in ["CAMeL-Lab/bert-base-arabic-camelbert-da", "UBC-NLP/MARBERTv2"]:
            t = time.time()
            f1 = finetune_f1(name, tr.Review, te.Review, tr[col].tolist(), te[col].tolist())
            rows.append(dict(task=task, method=f"fine-tuned {name.split('/')[-1]}", macro_f1=f1,
                             seconds=round(time.time() - t)))
            print(rows[-1], flush=True)
        if col == "Result":   # zero-shot: pretrained Arabic sentiment model, no training on these data
            pipe = pipeline("text-classification", model="CAMeL-Lab/bert-base-arabic-camelbert-da-sentiment",
                            device=0 if DEV == "cuda" else -1)
            m = {"positive": "ايجابي", "negative": "سلبي", "neutral": "محايد"}
            pr = [m[p["label"]] for p in pipe(te.Review.tolist(), batch_size=64, truncation=True)]
            rows.append(dict(task=task, method="pretrained CAMeLBERT-DA-sentiment (no training)",
                             macro_f1=f1_score(te[col], pr, average="macro")))
    res = pd.DataFrame(rows)
    res.to_csv(TAB / "nlp_feasibility.csv", index=False)
    print(res.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
