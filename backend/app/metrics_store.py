"""Keeps the test-set metrics of every model version in MongoDB (collection model_metrics)."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

from pymongo.database import Database

from pipeline.model import METRICS_FILE


def sync_metrics(db: Database, artifacts_dir: Path) -> str | None:
    """Copy artifacts/metrics.json into MongoDB (once per model version). Returns the version or None."""
    path = Path(artifacts_dir) / METRICS_FILE
    if not path.exists():
        return None
    doc = json.loads(path.read_text())
    version = doc["model_version"]
    db.model_metrics.update_one(
        {"model_version": version},
        {"$setOnInsert": {**doc, "stored_at": dt.datetime.now(dt.timezone.utc)}},
        upsert=True,
    )
    return version


def latest_metrics(db: Database) -> dict | None:
    return db.model_metrics.find_one({}, {"_id": 0}, sort=[("stored_at", -1)])
