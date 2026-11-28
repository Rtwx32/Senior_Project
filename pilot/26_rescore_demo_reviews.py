"""Step 26 - score the synthetic demo reviews again with the saved review models (no training).

Run after 15_reviews_mvp.py regenerates data/synthetic/reviews_synthetic.csv, so the demo district summary matches the
texts in the database. Uses the final models saved by 19/20 (data/models/nlp_sentiment, nlp_aspect).
!! Demo data only: the output is marked SYNTHETIC_DEMO_DATA and is never used for any result.
Run from pilot/ (GPU optional):  python 26_rescore_demo_reviews.py
Output: data/interim/reviews_scored/jeddah_demo_scored.parquet, outputs/tables_v3/district_review_summary_demo.csv
"""
import importlib
import json
import os

os.environ["PIPELINE_VERSION"] = "v3"

import numpy as np                           # noqa: E402
import torch                                 # noqa: E402
from transformers import AutoModelForSequenceClassification, AutoTokenizer  # noqa: E402

from config import TAB                       # noqa: E402

m19 = importlib.import_module("19_nlp_jeddah")


class Saved:
    """A fine-tuned model saved by 19/20 (save_pretrained + labels.json)."""
    def __init__(self, path):
        self.labels = json.load(open(path / "labels.json", encoding="utf-8"))["labels"]
        self.tok = AutoTokenizer.from_pretrained(path)
        self.model = AutoModelForSequenceClassification.from_pretrained(path).to(m19.DEV).eval()

    @torch.no_grad()
    def predict(self, x, bs=128):
        out = []
        x = [m19.normalize(t) for t in x]
        for i in range(0, len(x), bs):
            enc = self.tok(x[i:i + bs], truncation=True, padding=True, max_length=m19.MAX_LEN, return_tensors="pt")
            out += self.model(**{k: v.to(m19.DEV) for k, v in enc.items()}).logits.argmax(-1).cpu().tolist()
        return [self.labels[p] for p in out]


def main():
    df = m19.demo_reviews()
    for task in ("sentiment", "aspect"):
        df[f"{task}_pred"] = Saved(m19.MODELS / f"nlp_{task}").predict(df.text.tolist())
    m19.SCORED.mkdir(parents=True, exist_ok=True)
    df.to_parquet(m19.SCORED / "jeddah_demo_scored.parquet")
    s = m19.summary(df, 10)
    s.insert(0, "SYNTHETIC_DEMO_DATA", True)
    s.to_csv(TAB / "district_review_summary_demo.csv", index=False, encoding="utf-8-sig")
    sent = df.sentiment_pred.map({"سلبي": -1, "محايد": 0, "ايجابي": 1})
    print(f"demo: {len(df)} reviews, {df.district.nunique()} districts; "
          f"corr(stars, predicted sentiment) = {np.corrcoef(df.stars, sent)[0, 1]:.2f}")


if __name__ == "__main__":
    main()
