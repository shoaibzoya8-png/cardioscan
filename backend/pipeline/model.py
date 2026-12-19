"""STAGE 4 - MODEL

A Random Forest = many decision trees that vote. Easy to explain, trains in a couple of minutes on a CPU,
and gives class probabilities (used as the "confidence" in the app) and feature importances.

class_weight="balanced_subsample" tells every tree to pay more attention to the rare classes
(Supraventricular, Fusion), because ~83% of the beats are Normal.

This module also saves / loads the trained model. The API loads it ONCE at startup (see app/ml_state.py).
"""
from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier

from .constants import N_BANDS, N_CLASSES, N_SAMPLES
from .features import BAND_INDEXES, load_features, save_features

MODEL_FILE = "model.joblib"
FEATURES_FILE = "features.joblib"
META_FILE = "model_meta.json"
METRICS_FILE = "metrics.json"
SAMPLES_FILE = "samples.csv"


def train_model(X_train: np.ndarray, y_train: np.ndarray, n_estimators: int = 100,
                random_state: int = 42) -> RandomForestClassifier:
    model = RandomForestClassifier(
        n_estimators=n_estimators,
        min_samples_leaf=2,                # smaller trees -> smaller model file
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=random_state,
    )
    return model.fit(X_train, y_train)


def predict_proba(model: RandomForestClassifier, X_feat: np.ndarray) -> np.ndarray:
    """Always returns an (n, 5) matrix, even if a class was missing in the training data."""
    proba = model.predict_proba(X_feat)
    full = np.zeros((len(X_feat), N_CLASSES))
    full[:, model.classes_.astype(int)] = proba
    return full


def band_importance(model: RandomForestClassifier) -> list[float]:
    """Global feature importance summed per 8-sample band, scaled so the largest band = 1.
    The UI shades these bands on the waveform ("where the model looks")."""
    imp = model.feature_importances_
    raw = imp[:N_SAMPLES]
    bands = imp[N_SAMPLES:N_SAMPLES + N_BANDS]
    per_band = np.array([raw[idx].sum() for idx in BAND_INDEXES]) + bands
    per_band = per_band / per_band.max() if per_band.max() > 0 else per_band
    return [round(float(v), 4) for v in per_band]


def save_artifacts(model, features_pipe, meta: dict, artifacts_dir: str | Path) -> None:
    d = Path(artifacts_dir)
    d.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, d / MODEL_FILE, compress=3)
    save_features(features_pipe, d / FEATURES_FILE)
    (d / META_FILE).write_text(json.dumps(meta, indent=2))


def load_artifacts(artifacts_dir: str | Path):
    """Returns (model, features_pipeline, meta). Raises FileNotFoundError if not trained yet."""
    d = Path(artifacts_dir)
    for name in (MODEL_FILE, FEATURES_FILE, META_FILE):
        if not (d / name).exists():
            raise FileNotFoundError(f"{d / name} missing - train the model first (python -m pipeline.run_pipeline)")
    return joblib.load(d / MODEL_FILE), load_features(d / FEATURES_FILE), json.loads((d / META_FILE).read_text())
