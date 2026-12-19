"""AI routes - all protected: they reject missing / invalid / expired tokens with 401."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from fastapi.responses import PlainTextResponse
from pymongo.database import Database

from pipeline.constants import N_SAMPLES, SAMPLING_HZ

from ..config import settings
from ..deps import get_current_user, get_database
from ..ml_state import state
from ..schemas import PredictRequest, PredictResponse
from ..services import analyze, pad_beats, parse_beats_file
from ..errors import ModelNotReadyError

import numpy as np

router = APIRouter(tags=["predict"], dependencies=[Depends(get_current_user)])

MAX_INPUT_BEATS_STORED = 50      # bigger batches: only the first 50 input beats are kept in MongoDB


def log_prediction(database: Database, user: dict, result: dict, beats: np.ndarray) -> None:
    """Save every prediction request: user, input, output, timestamp."""
    keep = beats[:MAX_INPUT_BEATS_STORED]
    s = result["summary"]
    database.predictions.insert_one({
        "user_id": str(user["_id"]),
        "user_email": user["email"],
        "filename": result["filename"],
        "num_beats": result["num_beats"],
        "model_version": result["model_version"],
        "input": np.round(keep, 4).tolist(),
        "input_truncated": len(beats) > MAX_INPUT_BEATS_STORED,
        "output": {
            "predictions": [r["prediction"] for r in result["results"]],
            "confidences": [r["confidence"] for r in result["results"]],
            "summary": {k: s[k] for k in ("abnormal_beats", "abnormal_ratio", "review_beats",
                                          "mean_confidence", "dominant_class", "counts")},
        },
        "created_at": dt.datetime.now(dt.timezone.utc),
    })


@router.get("/info")
def info():
    if not state.ready:
        raise ModelNotReadyError("Model is not trained yet. Run: python -m pipeline.run_pipeline")
    return {"model_name": state.meta.get("model_name", "Random Forest"),
            "model_version": state.meta.get("model_version"),
            "n_estimators": state.meta.get("n_estimators"),
            "n_features": state.meta.get("n_features"),
            "input_length": N_SAMPLES, "sampling_rate_hz": SAMPLING_HZ}


@router.get("/samples")
def list_samples():
    return [{"name": n, "label": s["label"]} for n, s in state.samples.items()]


@router.get("/samples/{name}/download", response_class=PlainTextResponse)
def download_sample(name: str):
    s = state.samples.get(name)
    if s is None:
        raise HTTPException(404, "Sample not found")
    return ",".join(f"{v:.5f}" for v in s["values"])


@router.post("/predict/sample/{name}", response_model=PredictResponse)
def predict_sample(name: str, user: dict = Depends(get_current_user), database: Database = Depends(get_database)):
    s = state.samples.get(name)
    if s is None:
        raise HTTPException(404, "Sample not found")
    beats = s["values"].reshape(1, -1)
    result = analyze(beats, np.array([s["label"]]), name)
    log_prediction(database, user, result, beats)
    return result


@router.post("/predict", response_model=PredictResponse)
def predict(body: PredictRequest, user: dict = Depends(get_current_user), database: Database = Depends(get_database)):
    """JSON body {beats: [[...187 numbers], ...], true_labels?: [...]}."""
    if body.true_labels is not None and len(body.true_labels) != len(body.beats):
        raise HTTPException(422, "true_labels must have one entry per beat")
    beats = pad_beats(body.beats)
    labels = np.array(body.true_labels) if body.true_labels is not None else None
    result = analyze(beats, labels, body.filename)
    log_prediction(database, user, result, beats)
    return result


@router.post("/predict/file", response_model=PredictResponse)
async def predict_file(file: UploadFile = File(...), user: dict = Depends(get_current_user),
                       database: Database = Depends(get_database)):
    """Same as /predict but the beats come from an uploaded .csv / .txt / .npy file."""
    content = await file.read(settings.max_upload_bytes + 1)
    beats, labels = parse_beats_file(file.filename or "", content)
    result = analyze(beats, labels, file.filename or "upload")
    log_prediction(database, user, result, beats)
    return result


@router.get("/history")
def history(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100),
            user: dict = Depends(get_current_user), database: Database = Depends(get_database)):
    """The logged-in user's own prediction runs, newest first (query params: skip, limit)."""
    query = {"user_id": str(user["_id"])}
    cur = database.predictions.find(query, {"input": 0}).sort("created_at", -1).skip(skip).limit(limit)
    return {"total": database.predictions.count_documents(query),
            "items": [_history_item(d) for d in cur]}


def _history_item(d: dict) -> dict:
    return {"id": str(d["_id"]), "user_email": d.get("user_email"), "filename": d["filename"],
            "num_beats": d["num_beats"], "model_version": d["model_version"],
            "created_at": d["created_at"], "summary": d["output"]["summary"]}
