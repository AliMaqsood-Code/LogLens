"""Train anomaly models for a log format and save them with their metrics.

Run from the project root:
    python -m app.ml.train                       # OpenStack, all algorithms
    python -m app.ml.train --format openstack --algos logreg,svm
Each trained model is saved as trained_models/<format>_<algo>.joblib with a
matching <format>_<algo>.json holding its metadata and evaluation metrics.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.svm import LinearSVC

from app.ml.labeling import RULESETS, apply_rules
from app.ml.parsers.openstack import load_structured_csv
from app.ml.parsers.registry import get_parser

ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = ROOT / "trained_models"
SEED = 42
VERSION = "v1"

# ---------------------------------------------------------------- datasets
# One loader per format; each returns a DataFrame in the common column layout.
DATASETS = {
    "openstack": lambda: load_structured_csv(
        str(ROOT / "dataset" / "OpenStack_2k.log_structured.csv")
    ),
}
LABEL_SOURCES = {
    "openstack": "rule-based (proof of concept, OpenStack 2k sample)",
}

# -------------------------------------------------------------- algorithms
# Every classifier must provide predict_proba (it becomes the anomaly score).
ALGORITHMS = {
    "logreg": (
        "Logistic Regression",
        lambda: LogisticRegression(class_weight="balanced", max_iter=1000, random_state=SEED),
    ),
    "svm": (
        "Linear SVM (calibrated)",
        lambda: CalibratedClassifierCV(LinearSVC(class_weight="balanced", random_state=SEED), cv=3),
    ),
    "rf": (
        "Random Forest",
        lambda: RandomForestClassifier(
            n_estimators=200, class_weight="balanced", random_state=SEED, n_jobs=-1
        ),
    ),
}


def make_pipeline(algo: str) -> Pipeline:
    return Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
            ("clf", ALGORITHMS[algo][1]()),
        ]
    )


def train_one(fmt: str, algo: str, X, y, rule_counts: dict) -> dict:
    """Evaluate on a held-out split, then fit on all data and save model + metadata."""
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=SEED)
    pred = make_pipeline(algo).fit(X_tr, y_tr).predict(X_te)
    tn, fp, fn, tp = confusion_matrix(y_te, pred).ravel()
    cv = cross_val_score(
        make_pipeline(algo), X, y, scoring="f1",
        cv=StratifiedKFold(5, shuffle=True, random_state=SEED),
    )

    final = make_pipeline(algo).fit(X, y)  # metrics above come from held-out data
    MODELS_DIR.mkdir(exist_ok=True)
    stem = f"{fmt}_{algo}"
    joblib.dump(final, MODELS_DIR / f"{stem}.joblib")

    meta = {
        "name": f"{ALGORITHMS[algo][0]} ({fmt})",
        "version": VERSION,
        "algorithm": ALGORITHMS[algo][0],
        "algo_key": algo,
        "log_format": fmt,
        "label_source": LABEL_SOURCES[fmt],
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "file_path": f"trained_models/{stem}.joblib",
        "n_lines": int(len(y)),
        "n_anomalous": int(y.sum()),
        "rule_counts": rule_counts,
        "accuracy": round(accuracy_score(y_te, pred), 4),
        "precision": round(precision_score(y_te, pred, zero_division=0), 4),
        "recall": round(recall_score(y_te, pred, zero_division=0), 4),
        "f1": round(f1_score(y_te, pred, zero_division=0), 4),
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        "cv_f1_mean": round(float(cv.mean()), 4),
        "cv_f1_std": round(float(cv.std()), 4),
    }
    (MODELS_DIR / f"{stem}.json").write_text(json.dumps(meta, indent=2))
    return meta


def train_format(fmt: str, algos=None) -> list:
    if fmt not in DATASETS or fmt not in RULESETS:
        raise SystemExit(f"Cannot train '{fmt}': missing dataset loader or labeling rules.")
    algos = algos or list(ALGORITHMS)
    unknown = [a for a in algos if a not in ALGORITHMS]
    if unknown:
        raise SystemExit(f"Unknown algorithm(s): {unknown}. Choose from {list(ALGORITHMS)}")

    df = apply_rules(DATASETS[fmt](), fmt)
    X, y = get_parser(fmt).build_text(df), df["label"]
    rule_counts = {
        r: int(df["reasons"].str.contains(r).sum()) for r in RULESETS[fmt](df).columns
    }
    return [train_one(fmt, a, X, y, rule_counts) for a in algos]


def main():
    ap = argparse.ArgumentParser(description="Train LogLens anomaly models.")
    ap.add_argument("--format", default="openstack", help="log format name")
    ap.add_argument("--algos", default="", help=f"comma-separated subset of {list(ALGORITHMS)}")
    args = ap.parse_args()
    algos = [a.strip() for a in args.algos.split(",") if a.strip()] or None

    results = train_format(args.format, algos)
    print(f"{'model':<34}{'acc':>7}{'prec':>7}{'rec':>7}{'f1':>7}{'cv_f1':>8}")
    for m in results:
        print(f"{m['name']:<34}{m['accuracy']:>7}{m['precision']:>7}{m['recall']:>7}"
              f"{m['f1']:>7}{m['cv_f1_mean']:>8}")
    print(f"\nSaved {len(results)} model(s) to {MODELS_DIR}")


if __name__ == "__main__":
    main()