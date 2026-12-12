"""Loads the trained TF-IDF + classifier and combines it with the rule engine into one explainable result."""
import threading

import joblib
import numpy as np

from config import Config
from ml.extractor import extract_entities
from ml.rules import run_rules
from ml.text_utils import clean_text

_lock = threading.Lock()
_cache = {}


def _load():
    with _lock:
        if not _cache:
            d = Config.MODEL_DIR
            try:
                _cache["tfidf"] = joblib.load(d / "tfidf_vectorizer.pkl")
                _cache["model"] = joblib.load(d / "fake_job_model.pkl")
                _cache["lr"] = joblib.load(d / "explain_lr_model.pkl")
            except FileNotFoundError as exc:
                raise RuntimeError("Model files not found. Run:  python train_model.py") from exc
    return _cache


def model_ready() -> bool:
    try:
        _load()
        return True
    except RuntimeError:
        return False


def _top_terms(tfidf, lr, vec, k=4):
    """Words in THIS message that pushed the Logistic Regression score toward 'scam'."""
    names = tfidf.get_feature_names_out()
    row = vec.tocoo()
    contrib = [(names[c], v * lr.coef_[0][c]) for c, v in zip(row.col, row.data)]
    contrib = [t for t in contrib if t[1] > 0]
    contrib.sort(key=lambda t: t[1], reverse=True)
    return [w for w, _ in contrib[:k]]


def analyze(raw_text: str) -> dict:
    m = _load()
    cleaned = clean_text(raw_text)
    vec = m["tfidf"].transform([cleaned])
    ml_prob = float(m["model"].predict_proba(vec)[0][1])

    rules = run_rules(raw_text)
    reasons = list(rules["reasons"])

    if ml_prob >= 0.6:
        terms = _top_terms(m["tfidf"], m["lr"], vec)
        extra = f" Key words: {', '.join(terms)}." if terms else ""
        reasons.append({
            "type": "danger" if ml_prob >= 0.8 else "warning",
            "title": "Writing Style Matches Known Fake Job Posts",
            "desc": f"Our ML model is {ml_prob * 100:.0f}% confident this wording resembles reported scam messages.{extra}",
        })
    elif ml_prob <= 0.2 and not rules["reasons"]:
        reasons.append({
            "type": "safe",
            "title": "Wording Looks Like a Normal Recruitment Message",
            "desc": "The ML model found little similarity with reported scam messages. Still verify the sender.",
        })

    if not reasons:
        reasons.append({
            "type": "warning",
            "title": "Limited Verification Details Found",
            "desc": "Always verify the sender email domain on the company's official LinkedIn or careers page before sharing documents.",
        })

    w = Config.ML_WEIGHT
    risk = int(round(w * ml_prob * 100 + (1 - w) * rules["score"]))
    risk = max(4, min(98, risk))

    ent = extract_entities(raw_text)
    return {
        "risk_score": risk,
        "ml_probability": round(ml_prob * 100, 1),
        "rule_score": rules["score"],
        "verdict": "HIGH" if risk >= 65 else "SUSPICIOUS" if risk >= 40 else "LIKELY_AUTHENTIC",
        "reasons": reasons,
        "red_keywords": rules["red_keywords"],
        "green_keywords": rules["green_keywords"],
        "entities": ent,
        # only count a payment as "lost" if the message is actually risky
        "amount": ent["amount"] if risk >= 55 else 0,
    }
