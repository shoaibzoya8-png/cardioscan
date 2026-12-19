"""Model performance: a protected endpoint for the dashboard charts and two PUBLIC read-only
endpoints used by the statically generated pages (model documentation + ISR leaderboard)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from ..deps import get_current_user, get_database
from ..metrics_store import latest_metrics

router = APIRouter(tags=["metrics"])


@router.get("/metrics", dependencies=[Depends(get_current_user)])
def metrics(database: Database = Depends(get_database)):
    """Full test-set metrics of the latest model (confusion matrix, ROC curves, per-class table)."""
    doc = latest_metrics(database)
    if doc is None:
        raise HTTPException(404, "No metrics yet - train the model first")
    doc.pop("stored_at", None)
    return doc


@router.get("/public/model-card")
def model_card(database: Database = Depends(get_database)):
    doc = latest_metrics(database)
    if doc is None:
        raise HTTPException(404, "No metrics yet")
    keep = ("model_version", "model_name", "dataset", "created_at", "n_train", "n_test", "n_estimators",
            "n_features", "accuracy", "macro_f1", "weighted_f1", "macro_auc")
    card = {k: doc.get(k) for k in keep}
    card["per_class"] = [{k: c[k] for k in ("id", "name", "precision", "recall", "f1", "support")}
                         for c in doc["per_class"]]
    return card


@router.get("/public/leaderboard")
def leaderboard(limit: int = Query(10, ge=1, le=50), database: Database = Depends(get_database)):
    """Every trained model version, best macro-F1 first."""
    cur = database.model_metrics.find({}, {"_id": 0, "model_version": 1, "model_name": 1, "created_at": 1,
                                           "accuracy": 1, "macro_f1": 1, "macro_auc": 1, "n_train": 1,
                                           "n_estimators": 1}).sort("macro_f1", -1).limit(limit)
    return list(cur)
