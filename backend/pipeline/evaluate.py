"""STAGE 5 - MODEL ACCURACY AND PERFORMANCE METRICS

All numbers are computed HERE, by our own code, on the HELD-OUT TEST SET (never seen in training).
The official Kaggle split is 87,554 train / 21,892 test = 80 / 20.

Classification metrics required by the project: Accuracy, Precision, Recall, F1, Confusion Matrix (+ ROC curves).
Because ~83% of beats are Normal, accuracy alone is flattering - so we also report macro F1 (every class
counts equally) and per-class recall.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.metrics import (accuracy_score, confusion_matrix, precision_recall_fscore_support,
                             roc_auc_score, roc_curve)

from .constants import CLASS_NAMES, N_CLASSES

ROC_GRID = np.linspace(0, 1, 101)   # same x-axis for every class -> small JSON, easy to plot


def evaluate_predictions(y_true: np.ndarray, proba: np.ndarray) -> dict:
    """y_true: (n,) ints 0..4   proba: (n, 5) class probabilities. Returns a JSON-serialisable dict."""
    y_true = np.asarray(y_true).astype(int)
    y_pred = proba.argmax(axis=1)
    labels = list(range(N_CLASSES))

    cm = confusion_matrix(y_true, y_pred, labels=labels)
    prec, rec, f1, support = precision_recall_fscore_support(y_true, y_pred, labels=labels, zero_division=0)
    _, _, macro_f1, _ = precision_recall_fscore_support(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    macro_p, macro_r, _, _ = precision_recall_fscore_support(y_true, y_pred, labels=labels, average="macro", zero_division=0)
    _, _, weighted_f1, _ = precision_recall_fscore_support(y_true, y_pred, labels=labels, average="weighted", zero_division=0)

    total = cm.sum()
    per_class, roc_curves, aucs = [], [], []
    for k in labels:
        tp = cm[k, k]
        fp = cm[:, k].sum() - tp
        fn = cm[k, :].sum() - tp
        tn = total - tp - fp - fn
        per_class.append({
            "id": k, "name": CLASS_NAMES[k],
            "precision": float(prec[k]), "recall": float(rec[k]), "f1": float(f1[k]),
            "specificity": float(tn / (tn + fp)) if (tn + fp) else 0.0,
            "support": int(support[k]),
        })
        # ROC (one-vs-rest) needs both positives and negatives in the test set
        is_k = (y_true == k).astype(int)
        if is_k.sum() and (1 - is_k).sum():
            fpr, tpr, _ = roc_curve(is_k, proba[:, k])
            auc = float(roc_auc_score(is_k, proba[:, k]))
            aucs.append(auc)
            roc_curves.append({"id": k, "name": CLASS_NAMES[k], "auc": auc,
                               "tpr": [round(float(v), 4) for v in np.interp(ROC_GRID, fpr, tpr)]})

    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_precision": float(macro_p),
        "macro_recall": float(macro_r),
        "macro_f1": float(macro_f1),
        "weighted_f1": float(weighted_f1),
        "macro_auc": float(np.mean(aucs)) if aucs else None,
        "total": int(total),
        "per_class": per_class,
        "confusion_matrix": cm.tolist(),
        "roc": {"fpr": [round(float(v), 4) for v in ROC_GRID], "curves": roc_curves},
    }


def evaluate_model(model, features_pipe, X_test: np.ndarray, y_test: np.ndarray) -> dict:
    from .model import predict_proba          # local import keeps this module light
    from .features import transform
    proba = predict_proba(model, transform(features_pipe, X_test))
    return evaluate_predictions(y_test, proba)


def save_metrics(metrics: dict, path: str | Path) -> None:
    Path(path).write_text(json.dumps(metrics, indent=2))
