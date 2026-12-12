"""
Train the fake-job classifier.

    python train_model.py                       # uses data/fake_job_postings.csv (synthetic, generated)
    python train_model.py --data path/to/emscad.csv

Accepted CSV formats
  1. columns  text,label                     (label 1 = fake)
  2. EMSCAD / Kaggle "Fake Job Postings"     (title, company_profile, description, requirements, benefits, fraudulent)

Pipeline: clean_text -> TF-IDF (1-2 grams) -> {LogisticRegression, RandomForest, LinearSVC(calibrated)}.
The best model by F1 becomes the scorer; Logistic Regression is always saved too, because its coefficients
give per-word explanations for the UI.
"""
import argparse
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.svm import LinearSVC

from config import Config
from ml.text_utils import clean_text

EMSCAD_TEXT_COLS = ["title", "company_profile", "description", "requirements", "benefits"]


def load_dataset(path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if {"text", "label"}.issubset(df.columns):
        out = df[["text", "label"]].copy()
    elif "fraudulent" in df.columns:
        cols = [c for c in EMSCAD_TEXT_COLS if c in df.columns]
        out = pd.DataFrame({"text": df[cols].fillna("").agg(" ".join, axis=1), "label": df["fraudulent"]})
    else:
        raise SystemExit("CSV must have (text,label) or EMSCAD columns incl. 'fraudulent'.")
    out = out.dropna(subset=["text", "label"])
    out["label"] = out["label"].astype(int)
    out["clean"] = out["text"].map(clean_text)
    return out[out["clean"].str.len() > 5].drop_duplicates(subset="clean").reset_index(drop=True)


def evaluate(name, model, X_test, y_test):
    proba = model.predict_proba(X_test)[:, 1]
    pred = (proba >= 0.5).astype(int)
    m = {
        "model": name,
        "accuracy": round(accuracy_score(y_test, pred), 4),
        "precision": round(precision_score(y_test, pred, zero_division=0), 4),
        "recall": round(recall_score(y_test, pred, zero_division=0), 4),
        "f1": round(f1_score(y_test, pred, zero_division=0), 4),
        "roc_auc": round(roc_auc_score(y_test, proba), 4),
        "confusion_matrix": confusion_matrix(y_test, pred).tolist(),
    }
    print(f"{name:<22} acc={m['accuracy']:.3f}  prec={m['precision']:.3f}  rec={m['recall']:.3f}  "
          f"f1={m['f1']:.3f}  auc={m['roc_auc']:.3f}")
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(Config.TRAINING_CSV))
    ap.add_argument("--test-size", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    df = load_dataset(args.data)
    print(f"Loaded {len(df)} rows  (fake={df.label.sum()}, genuine={(df.label == 0).sum()})")

    X_train_txt, X_test_txt, y_train, y_test = train_test_split(
        df["clean"], df["label"], test_size=args.test_size, stratify=df["label"], random_state=args.seed)

    tfidf = TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=0.9, sublinear_tf=True, max_features=30000)
    X_train = tfidf.fit_transform(X_train_txt)
    X_test = tfidf.transform(X_test_txt)

    candidates = {
        "LogisticRegression": LogisticRegression(max_iter=2000, class_weight="balanced", C=3.0),
        "RandomForest": RandomForestClassifier(n_estimators=300, class_weight="balanced", n_jobs=-1, random_state=args.seed),
        "LinearSVC (calibrated)": CalibratedClassifierCV(LinearSVC(class_weight="balanced"), cv=3),
    }

    results, fitted = [], {}
    for name, clf in candidates.items():
        clf.fit(X_train, y_train)
        fitted[name] = clf
        results.append(evaluate(name, clf, X_test, y_test))

    best = max(results, key=lambda r: (r["f1"], r["roc_auc"]))
    print(f"\nBest model: {best['model']}")

    Config.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(tfidf, Config.MODEL_DIR / "tfidf_vectorizer.pkl")
    joblib.dump(fitted[best["model"]], Config.MODEL_DIR / "fake_job_model.pkl")
    joblib.dump(fitted["LogisticRegression"], Config.MODEL_DIR / "explain_lr_model.pkl")

    with open(Config.MODEL_DIR / "metrics.json", "w", encoding="utf-8") as fh:
        json.dump({"best_model": best["model"], "n_train": int(len(y_train)), "n_test": int(len(y_test)),
                   "results": results}, fh, indent=2)

    # top words the explainer model associates with scams / genuine jobs
    lr = fitted["LogisticRegression"]
    names = np.array(tfidf.get_feature_names_out())
    order = np.argsort(lr.coef_[0])
    print("\nTop scam indicators :", ", ".join(names[order[-12:]][::-1]))
    print("Top genuine signals :", ", ".join(names[order[:12]]))
    print(f"\nSaved models to {Config.MODEL_DIR}")


if __name__ == "__main__":
    main()
