"""STAGE 3 - FEATURE ENGINEERING

Three transformations, chained in one scikit-learn Pipeline and FITTED ON TRAINING DATA ONLY:

1. BandMeans    - splits the 187-sample beat into 23 bands (~64 ms each) and appends the mean of each band
                  (a smoothed, low-resolution copy of the waveform)            -> +23 features
2. BeatStats    - appends 7 summary numbers per beat: mean, std, max, min, R-peak position, energy,
                  total variation (how "wiggly" the beat is)                     ->  +7 features
3. StandardScaler - rescales every feature to mean 0 / std 1 (learned on the training set).
                  (Random Forest does not need scaling, but keeping it makes it trivial to swap in
                  Logistic Regression / SVM later.)

Final feature vector: 187 raw samples + 23 band means + 7 stats = 217 features.
The fitted pipeline is saved with joblib so the API applies the IDENTICAL transformation at inference.
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .constants import N_BANDS, N_SAMPLES

# index ranges of the 23 bands inside the 187 raw samples (used here and for the UI "importance" strip)
BAND_INDEXES = np.array_split(np.arange(N_SAMPLES), N_BANDS)
STAT_NAMES = ["mean", "std", "max", "min", "peak_pos", "energy", "total_variation"]
N_FEATURES = N_SAMPLES + N_BANDS + len(STAT_NAMES)  # 217


class BandMeans(BaseEstimator, TransformerMixin):
    """Transformation 1: append the mean of each of the 23 bands."""

    def fit(self, X, y=None):
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X):
        raw = np.asarray(X)[:, :N_SAMPLES]
        bands = np.stack([raw[:, idx].mean(axis=1) for idx in BAND_INDEXES], axis=1)
        return np.hstack([np.asarray(X), bands])


class BeatStats(BaseEstimator, TransformerMixin):
    """Transformation 2: append 7 summary statistics computed from the raw 187 samples."""

    def fit(self, X, y=None):
        self.n_features_in_ = X.shape[1]
        return self

    def transform(self, X):
        raw = np.asarray(X)[:, :N_SAMPLES]
        stats = np.stack([
            raw.mean(axis=1),
            raw.std(axis=1),
            raw.max(axis=1),
            raw.min(axis=1),
            raw.argmax(axis=1) / N_SAMPLES,
            (raw ** 2).sum(axis=1),
            np.abs(np.diff(raw, axis=1)).sum(axis=1),
        ], axis=1)
        return np.hstack([np.asarray(X), stats])


def build_feature_pipeline() -> Pipeline:
    return Pipeline([
        ("band_means", BandMeans()),
        ("beat_stats", BeatStats()),
        ("scaler", StandardScaler()),
    ])


def fit_transform_train(X_train: np.ndarray) -> tuple[Pipeline, np.ndarray]:
    """Fit on TRAIN only, return (fitted pipeline, transformed train)."""
    pipe = build_feature_pipeline()
    return pipe, pipe.fit_transform(X_train)


def transform(pipe: Pipeline, X: np.ndarray) -> np.ndarray:
    """Apply the already-fitted pipeline (test set and API requests use this - never refit)."""
    return pipe.transform(X)


def save_features(pipe: Pipeline, path: str | Path) -> None:
    joblib.dump(pipe, path, compress=3)


def load_features(path: str | Path) -> Pipeline:
    return joblib.load(path)
