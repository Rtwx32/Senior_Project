"""Live model API for the site (web/). Runs the project's saved models; the site works without it, and shows a
"live" badge and the MARBERT analysis when it is reachable.

    .venv/Scripts/python -m uvicorn api.main:app --port 8000          (from the repository root)

Endpoints
  GET  /health                 which models are loaded, device
  POST /analyze  {text}        review aspect + sentiment with the fine-tuned MARBERT models (19/20_nlp_*.py),
                               falling back to the saved TF-IDF models when torch is unavailable
  GET  /explain?h3=...         live XGBoost prediction + SHAP for one H3 cell (data/processed_v3/xgb_variantA.json)
  GET  /point?lat=..&lon=..    the same for the H3 cell under any point in Jeddah
"""
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
P3 = ROOT / "data" / "processed_v3"
MODELS = ROOT / "data" / "models"
MAX_LEN = 128

app = FastAPI(title="Jeddah café suitability – live models", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["GET", "POST"], allow_headers=["*"])


def normalize(s):
    """Same text normalisation as pilot/19_nlp_jeddah.normalize (the models were trained on it)."""
    s = re.sub(r"<br\s*/?>", " ", str(s))
    s = re.sub(r"[إأآ]", "ا", s).replace("ة", "ه").replace("ى", "ي")
    return re.sub(r"\s+", " ", re.sub(r"(.)\1{2,}", r"\1", s)).strip()


# --- review models ------------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def bert():
    try:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
    except ImportError:
        return None
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    out = {"device": dev, "torch": torch}
    for task in ("aspect", "sentiment"):
        p = MODELS / f"nlp_{task}"
        out[task] = (json.load(open(p / "labels.json", encoding="utf-8"))["labels"],
                     AutoTokenizer.from_pretrained(p),
                     AutoModelForSequenceClassification.from_pretrained(p).to(dev).eval())
    return out


@lru_cache(maxsize=1)
def tfidf():
    import joblib
    return {t: joblib.load(MODELS / f"nlp_{t}" / "tfidf.joblib") for t in ("aspect", "sentiment")}


class Review(BaseModel):
    text: str = Field(min_length=2, max_length=2000)


@app.post("/analyze")
def analyze(r: Review):
    x = normalize(r.text)
    b = bert()
    res = {"engine": "marbert" if b else "tfidf"}
    for task in ("aspect", "sentiment"):
        if b:
            labels, tok, model = b[task]
            with b["torch"].no_grad():
                enc = tok([x], truncation=True, padding=True, max_length=MAX_LEN, return_tensors="pt")
                logits = model(**{k: v.to(b["device"]) for k, v in enc.items()}).logits[0]
                p = b["torch"].softmax(logits, -1).cpu().numpy()
        else:
            m = tfidf()[task]
            labels, p = list(m.classes_), m.predict_proba([x])[0]
        order = np.argsort(-p)
        res[task] = [{"label": labels[i], "p": round(float(p[i]), 4)} for i in order]
    return res


# --- suitability model --------------------------------------------------------------------------------------
@lru_cache(maxsize=1)
def suit():
    import shap
    from xgboost import XGBClassifier
    feats = json.load(open(P3 / "feature_list.json"))["features"]
    d = pd.read_parquet(P3 / "opportunity.parquet").set_index("h3")
    m = XGBClassifier()
    m.load_model(P3 / "xgb_variantA.json")
    return {"feats": feats, "d": d, "model": m, "expl": shap.TreeExplainer(m)}


@app.get("/explain")
def explain(h3: str):
    s = suit()
    if h3 not in s["d"].index:
        raise HTTPException(404, "cell outside the study grid")
    row = s["d"].loc[h3]
    x = row[s["feats"]].values.astype(float)[None, :]
    p = float(s["model"].predict_proba(x)[0, 1])
    sv = s["expl"].shap_values(x)[0]
    contrib = sorted(({"feature": f, "value": round(float(v), 4), "shap": round(float(c), 4)}
                      for f, v, c in zip(s["feats"], x[0], sv)), key=lambda z: -abs(z["shap"]))
    return {"h3": h3, "district": row.district, "candidate": bool(row.candidate), "p_raw": round(p, 4),
            "p_cal": round(float(row.p_cal), 4), "base_value": round(float(np.ravel(s["expl"].expected_value)[0]), 4),
            "contributions": contrib[:12]}


@app.get("/point")
def point(lat: float, lon: float):
    import h3
    return explain(h3.latlng_to_cell(lat, lon, 9))


@app.get("/health")
def health():
    b = bert()
    return {"ok": True, "review_engine": "marbert" if b else "tfidf", "device": b["device"] if b else "cpu",
            "suitability_model": (P3 / "xgb_variantA.json").exists()}
