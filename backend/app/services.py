"""Inference + parsing helpers used by the prediction routes."""
from __future__ import annotations

import io
import time

import numpy as np
from sklearn.metrics import confusion_matrix

from pipeline import features as feat_mod
from pipeline import model as model_mod
from pipeline.constants import N_CLASSES, N_SAMPLES

from .config import settings
from .errors import BeatFormatError, ModelNotReadyError
from .ml_state import state

LOW_CONFIDENCE = 0.7     # below this a person should review the beat
LOW_MARGIN = 0.2         # top-2 classes closer than this -> "needs review"


def pad_beats(beats: list[list[float]]) -> np.ndarray:
    """Zero-pad shorter beats to 187 samples (same convention as the training data)."""
    arr = np.zeros((len(beats), N_SAMPLES), dtype=np.float32)
    for i, b in enumerate(beats):
        arr[i, :len(b)] = b
    return arr


def parse_beats_file(filename: str, content: bytes) -> tuple[np.ndarray, np.ndarray | None]:
    """CSV / TXT / NPY -> (beats (n,187), optional true labels). One heartbeat per row,
    an optional 188th column holds the true class 0..4."""
    if len(content) > settings.max_upload_bytes:
        raise BeatFormatError("File is larger than 20 MB")
    name = (filename or "").lower()
    try:
        if name.endswith(".npy"):
            data = np.load(io.BytesIO(content), allow_pickle=False)
        elif name.endswith((".csv", ".txt")):
            text = content.decode("utf-8", errors="strict").replace(",", " ").replace(";", " ")
            try:
                data = np.loadtxt(io.StringIO(text), ndmin=2)
            except ValueError:                       # maybe the first line is a header
                data = np.loadtxt(io.StringIO(text), ndmin=2, skiprows=1)
        else:
            raise BeatFormatError("Unsupported file type. Use .csv, .txt or .npy")
    except BeatFormatError:
        raise
    except Exception:
        raise BeatFormatError("Could not read the file. Expected numbers, one heartbeat per row.")

    data = np.asarray(data, dtype=np.float64)
    if data.ndim == 1:
        data = data.reshape(1, -1)
    if data.ndim != 2 or data.shape[0] == 0:
        raise BeatFormatError("Expected a 2-D table: one heartbeat per row")
    if data.shape[0] > settings.max_beats:
        raise BeatFormatError(f"At most {settings.max_beats} beats per file")
    if not np.isfinite(data).all():
        raise BeatFormatError("File contains NaN or infinite values")

    labels = None
    if data.shape[1] == N_SAMPLES + 1:
        labels = data[:, N_SAMPLES]
        data = data[:, :N_SAMPLES]
        if not np.all(labels == np.round(labels)) or labels.min() < 0 or labels.max() >= N_CLASSES:
            raise BeatFormatError("The 188th column must contain class ids 0..4")
        labels = labels.astype(int)
    elif data.shape[1] > N_SAMPLES + 1:
        raise BeatFormatError(f"Too many columns ({data.shape[1]}); expected at most {N_SAMPLES + 1}")
    beats = np.zeros((data.shape[0], N_SAMPLES), dtype=np.float32)
    beats[:, :data.shape[1]] = data
    return beats, labels


def analyze(beats: np.ndarray, labels: np.ndarray | None, filename: str) -> dict:
    """Run the loaded model on (n,187) beats and build the PredictResponse dict."""
    if not state.ready:
        raise ModelNotReadyError("Model is not trained yet. Run: python -m pipeline.run_pipeline")
    beats = np.clip(beats, 0.0, 1.0)                 # training data was clipped to [0, 1] too
    t0 = time.perf_counter()
    proba = model_mod.predict_proba(state.model, feat_mod.transform(state.features, beats))
    ms = round((time.perf_counter() - t0) * 1000, 1)

    pred = proba.argmax(axis=1)
    top2 = np.sort(proba, axis=1)[:, -2:]
    conf, margin = top2[:, 1], top2[:, 1] - top2[:, 0]
    review = (conf < LOW_CONFIDENCE) | (margin < LOW_MARGIN)
    counts = np.bincount(pred, minlength=N_CLASSES)
    values = np.round(beats, 4).tolist()

    results = [{
        "index": i, "prediction": int(pred[i]), "confidence": round(float(conf[i]), 5),
        "margin": round(float(margin[i]), 5), "needs_review": bool(review[i]),
        "probabilities": [round(float(p), 5) for p in proba[i]],
        "true_label": int(labels[i]) if labels is not None else None,
        "values": values[i],
    } for i in range(len(beats))]

    summary = {
        "abnormal_beats": int((pred != 0).sum()),
        "abnormal_ratio": float((pred != 0).mean()),
        "review_beats": int(review.sum()),
        "mean_confidence": float(conf.mean()),
        "accuracy": float((pred == labels).mean()) if labels is not None else None,
        "labelled_beats": int(len(labels)) if labels is not None else 0,
        "dominant_class": int(counts.argmax()),
        "counts": counts.tolist(),
        "confusion_matrix": confusion_matrix(labels, pred, labels=list(range(N_CLASSES))).tolist()
        if labels is not None else None,
    }
    return {"filename": filename, "num_beats": len(beats), "inference_ms": ms,
            "model_version": state.meta.get("model_version", "unknown"),
            "importance": state.importance, "summary": summary, "results": results}
