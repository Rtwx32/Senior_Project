"""Step 24 - push the review models further with ensembles (after 20_nlp_improve.py).

Current models (20): sentiment = MARBERTv2 + star weak labels + class weights (CV macro-F1 0.685);
aspect = domain-adapted MARBERTv2 + class weights (0.700).
Ensembles reduce the variance of fine-tuned transformers: averaging several runs with different random seeds,
and averaging different pretrained Arabic models (MARBERTv2, Abdul-Mageed et al. 2021; CAMeLBERT-DA,
Inoue et al. 2021) are standard ways to lower the error without new data.

Same protocol as 19/20: 5-fold CV over the 300 hand-labelled Jeddah reviews, the labelled reviews never in extra
training data, the same weak labels / class weights as the current best. A configuration replaces the current
model only if its CV macro-F1 is higher; then it is retrained on everything, saved to data/models/nlp_<task>, and
the reviews and district summaries are re-scored.
Run from pilot/ (GPU):  python 24_nlp_ensemble.py
Output: outputs/tables_v3/nlp_ensemble.csv (+ nlp_jeddah_confusion.csv and district summaries when adopted)
"""
import importlib
import os

os.environ["PIPELINE_VERSION"] = "v3"

import numpy as np                         # noqa: E402
import pandas as pd                        # noqa: E402
import torch                               # noqa: E402

from config import INTERIM, RAW, ROOT, TAB  # noqa: E402

m19 = importlib.import_module("19_nlp_jeddah")
m20 = importlib.import_module("20_nlp_improve")
CAMEL = "CAMeL-Lab/bert-base-arabic-camelbert-da"
SEEDS = [42, 7, 2024]
CURRENT = {"sentiment": 0.685, "aspect": 0.700}


class SeedBert(m20.Bert):
    """m20.Bert with its own random seed (m20.Bert reads the module-level SEED when it trains)."""
    def __init__(self, name, seed, weighted=True):
        super().__init__(name, weighted=weighted)
        self.seed = seed

    def fit(self, x, y):
        old = m20.SEED
        m20.SEED = self.seed
        try:
            return super().fit(x, y)
        finally:
            m20.SEED = old


def main():
    riy = pd.read_excel(RAW / "arabic_cafe_reviews_riyadh_zenodo17781916.xlsx").dropna()
    jed = pd.read_csv(INTERIM / "jeddah_reviews_labeled.csv")
    unl = m20.unlabelled(jed.text)
    weak = m20.weak_sentiment(unl)
    plan = {
        "sentiment": [
            ("MARBERTv2 x3 seeds (+weak, weighted)",
             lambda: m20.Ensemble([SeedBert(m20.MARBERT, s) for s in SEEDS])),
            ("MARBERTv2 + CAMeLBERT-DA (+weak, weighted)",
             lambda: m20.Ensemble([SeedBert(m20.MARBERT, 42), SeedBert(CAMEL, 42)])),
        ],
        "aspect": [
            ("MARBERTv2-DAPT x3 seeds (weighted)",
             lambda: m20.Ensemble([SeedBert(m20.DAPT_DIR, s) for s in SEEDS])),
            ("MARBERTv2-DAPT + CAMeLBERT-DA (weighted)",
             lambda: m20.Ensemble([SeedBert(m20.DAPT_DIR, 42), SeedBert(CAMEL, 42)])),
            ("MARBERTv2-DAPT + MARBERTv2 (weighted)",
             lambda: m20.Ensemble([SeedBert(m20.DAPT_DIR, 42), SeedBert(m20.MARBERT, 42)])),
        ],
    }
    rows, preds, makers = [], {}, {}
    for task, col in m19.TASKS.items():
        jt = (jed if task == "sentiment" else jed[jed.aspect.isin(m19.ASPECTS)]).reset_index(drop=True)
        y = jt[task].values
        extra = (weak.text.tolist(), weak.label.tolist()) if task == "sentiment" else None
        for name, make in plan[task]:
            row, p = m20.run_config(task, name, make, riy, col, jt, y, extra)
            row["gain_vs_current"] = round(row["macro_f1"] - CURRENT[task], 3)
            rows.append(row); preds[(task, name)] = p; makers[(task, name)] = make
            torch.cuda.empty_cache()
    res = pd.DataFrame(rows)
    res["adopt"] = False
    for task in m19.TASKS:
        sub = res[res.task == task]
        best = sub.loc[sub.macro_f1.idxmax()]
        if best.macro_f1 > CURRENT[task]:
            res.loc[best.name, "adopt"] = True
    res.to_csv(TAB / "nlp_ensemble.csv", index=False, encoding="utf-8-sig")
    print(res.to_string(index=False))

    adopted = res[res.adopt]
    if adopted.empty:
        print("no ensemble beats the current models; nothing replaced")
        return
    final = {}
    conf = pd.read_csv(TAB / "nlp_jeddah_confusion.csv", encoding="utf-8-sig", index_col=[0, 1])
    for _, r in adopted.iterrows():
        task, col = r.task, m19.TASKS[r.task]
        jt = (jed if task == "sentiment" else jed[jed.aspect.isin(m19.ASPECTS)]).reset_index(drop=True)
        x = riy.Review.tolist() + jt.text.tolist() * m20.REP
        yy = riy[col].tolist() + jt[task].tolist() * m20.REP
        if task == "sentiment":
            x, yy = x + weak.text.tolist(), yy + weak.label.tolist()
        m = makers[(task, r.config)]().fit(x, yy)
        m.save(ROOT / "data" / "models" / f"nlp_{task}")
        final[task] = m
        c = pd.crosstab(pd.Series(jt[task].values, name="manual"), pd.Series(preds[(task, r.config)], name="model"))
        conf = conf.drop(index=task, level=0, errors="ignore")
        conf = pd.concat([conf, pd.concat({task: c}, names=["task"])])
        print(f"{task}: adopted {r.config} (CV macro-F1 {r.macro_f1})")
    conf.to_csv(TAB / "nlp_jeddah_confusion.csv", encoding="utf-8-sig")

    # re-score with the adopted models; the task that was not replaced keeps its saved model's predictions
    for name, min_rev, out in [("real", 20, "district_review_summary.csv"),
                               ("demo", 10, "district_review_summary_demo.csv")]:
        df = pd.read_parquet(m19.SCORED / f"jeddah_{name}_scored.parquet")
        for task, m in final.items():
            df[f"{task}_pred"] = m.predict(df.text.tolist())
        df.to_parquet(m19.SCORED / f"jeddah_{name}_scored.parquet")
        s = m19.summary(df, min_rev)
        if name == "demo":
            s.insert(0, "SYNTHETIC_DEMO_DATA", True)
        s.to_csv(TAB / out, index=False, encoding="utf-8-sig")
        sent = df.sentiment_pred.map({m20.NEG: -1, m20.NEU: 0, m20.POS: 1})
        print(f"{name}: corr(stars, predicted sentiment) = {np.corrcoef(df.stars, sent)[0, 1]:.2f}")


if __name__ == "__main__":
    main()
