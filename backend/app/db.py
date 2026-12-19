"""MongoDB connection (pymongo). Collections:
   users          - accounts (hashed passwords, role)
   predictions    - one document per prediction request (user, input, output, timestamp)
   model_metrics  - test-set metrics for every trained model version
"""
from __future__ import annotations

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

from .config import Settings

_client = None
_db: Database | None = None


def connect(s: Settings) -> Database:
    global _client, _db
    if s.mongo_uri.startswith("mongomock://"):       # in-memory fake MongoDB, ONLY for automated tests
        import mongomock
        _client = mongomock.MongoClient(tz_aware=True)
    else:
        _client = MongoClient(s.mongo_uri, serverSelectionTimeoutMS=5000, tz_aware=True)
        _client.admin.command("ping")                 # fail fast if MongoDB is not reachable
    _db = _client[s.mongo_db]
    ensure_indexes(_db)
    return _db


def ensure_indexes(db: Database) -> None:
    db.users.create_index([("email", ASCENDING)], unique=True)       # unique email
    db.predictions.create_index([("user_id", ASCENDING), ("created_at", DESCENDING)])
    db.model_metrics.create_index([("model_version", ASCENDING)], unique=True)


def get_db() -> Database:
    if _db is None:
        raise RuntimeError("Database not connected")
    return _db


def close() -> None:
    global _client, _db
    if _client is not None:
        _client.close()
    _client, _db = None, None
