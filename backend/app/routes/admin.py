"""Admin-only routes (role = admin, otherwise 403):
   - full CRUD on the users collection
   - view ALL users' prediction logs
   - reload / retrain the model
"""
from __future__ import annotations

import datetime as dt
import logging
import threading

from bson import ObjectId
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from pipeline.run_pipeline import run_all

from ..config import settings
from ..deps import get_database, require_admin
from ..metrics_store import sync_metrics
from ..ml_state import state
from ..schemas import AdminUserCreate, AdminUserUpdate, UserPublic
from ..security import hash_password
from .auth import new_user_doc, user_to_public
from .predict import _history_item

log = logging.getLogger("app.admin")
router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _oid(user_id: str) -> ObjectId:
    if not ObjectId.is_valid(user_id):
        raise HTTPException(404, "User not found")
    return ObjectId(user_id)


# ------------------------------------------------------------------ users CRUD ----------------
@router.get("/users", response_model=list[UserPublic])
def list_users(skip: int = Query(0, ge=0), limit: int = Query(50, ge=1, le=200),
               role: str | None = Query(None, pattern="^(user|admin)$"),
               database: Database = Depends(get_database)):                      # READ (list)
    query = {"role": role} if role else {}
    return [user_to_public(u) for u in database.users.find(query).sort("created_at", -1).skip(skip).limit(limit)]


@router.get("/users/{user_id}", response_model=UserPublic)
def get_user(user_id: str, database: Database = Depends(get_database)):          # READ (one, path param)
    u = database.users.find_one({"_id": _oid(user_id)})
    if not u:
        raise HTTPException(404, "User not found")
    return user_to_public(u)


@router.post("/users", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def create_user(body: AdminUserCreate, database: Database = Depends(get_database)):   # CREATE
    doc = new_user_doc(body.email, body.full_name, body.password, body.role)
    try:
        doc["_id"] = database.users.insert_one(doc).inserted_id
    except DuplicateKeyError:
        raise HTTPException(409, "An account with this email already exists")
    return user_to_public(doc)


@router.put("/users/{user_id}", response_model=UserPublic)
def update_user(user_id: str, body: AdminUserUpdate, admin: dict = Depends(require_admin),
                database: Database = Depends(get_database)):                      # UPDATE
    changes = body.model_dump(exclude_none=True)
    if "password" in changes:
        changes["password_hash"] = hash_password(changes.pop("password"))
    if not changes:
        raise HTTPException(422, "Nothing to update")
    oid = _oid(user_id)
    if oid == admin["_id"] and (changes.get("role") == "user" or changes.get("is_active") is False):
        raise HTTPException(400, "You cannot demote or deactivate your own account")
    u = database.users.find_one_and_update({"_id": oid}, {"$set": changes}, return_document=True)
    if not u:
        raise HTTPException(404, "User not found")
    return user_to_public(u)


@router.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(user_id: str, admin: dict = Depends(require_admin),
                database: Database = Depends(get_database)):                      # DELETE
    oid = _oid(user_id)
    if oid == admin["_id"]:
        raise HTTPException(400, "You cannot delete your own account")
    if database.users.delete_one({"_id": oid}).deleted_count == 0:
        raise HTTPException(404, "User not found")


# ------------------------------------------------------------------ logs ----------------------
@router.get("/logs")
def all_logs(skip: int = Query(0, ge=0), limit: int = Query(30, ge=1, le=200),
             user_email: str | None = Query(None), database: Database = Depends(get_database)):
    """Prediction logs of ALL users (optionally filtered by e-mail)."""
    query = {"user_email": user_email.lower()} if user_email else {}
    cur = database.predictions.find(query, {"input": 0}).sort("created_at", -1).skip(skip).limit(limit)
    return {"total": database.predictions.count_documents(query), "items": [_history_item(d) for d in cur]}


# ------------------------------------------------------------------ model management -----------
_retrain = {"state": "idle", "message": "", "started_at": None, "finished_at": None}
_retrain_lock = threading.Lock()


@router.get("/model/status")
def model_status():
    return {"loaded": state.ready, "model_version": state.meta.get("model_version"),
            "n_estimators": state.meta.get("n_estimators"), "retrain": dict(_retrain)}


@router.post("/model/reload")
def reload_model(database: Database = Depends(get_database)):
    """Re-read the model files from disk into memory (e.g. after training in the notebook)."""
    if not state.load(settings.artifacts_dir):
        raise HTTPException(404, "No trained model found in the artifacts folder")
    sync_metrics(database, settings.artifacts_dir)
    return {"model_version": state.meta.get("model_version")}


def _retrain_job(database: Database, n_estimators: int) -> None:
    try:
        run_all(settings.raw_dir, settings.artifacts_dir, n_estimators=n_estimators)
        state.load(settings.artifacts_dir)
        sync_metrics(database, settings.artifacts_dir)
        _retrain.update(state="done", message=f"New model {state.meta.get('model_version')} is live")
    except Exception as e:                                   # report the problem, keep the old model
        log.exception("retrain failed")
        _retrain.update(state="error", message=str(e)[:300])
    finally:
        _retrain["finished_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        _retrain_lock.release()


@router.post("/model/retrain", status_code=status.HTTP_202_ACCEPTED)
def retrain_model(background: BackgroundTasks, n_estimators: int = Query(100, ge=10, le=500),
                  database: Database = Depends(get_database)):
    """Re-run the whole pipeline in the background (takes a few minutes on the full dataset)."""
    if not _retrain_lock.acquire(blocking=False):
        raise HTTPException(409, "A retraining job is already running")
    _retrain.update(state="running", message="Training started", finished_at=None,
                    started_at=dt.datetime.now(dt.timezone.utc).isoformat())
    background.add_task(_retrain_job, database, n_estimators)
    return {"detail": "Retraining started", "state": "running"}
