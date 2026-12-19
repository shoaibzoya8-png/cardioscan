"""FastAPI dependencies (Dependency Injection): database, current user, admin-only guard."""
from __future__ import annotations

import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pymongo.database import Database

from . import db as db_module
from .security import decode_token

# tells Swagger UI / clients that tokens come from POST /token
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def get_database() -> Database:
    return db_module.get_db()


def get_current_user(token: str = Depends(oauth2_scheme), database: Database = Depends(get_database)) -> dict:
    """Decode + verify the JWT, then load the user. Missing / invalid / expired token -> 401."""
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
    except jwt.PyJWTError:
        raise credentials_error
    if not ObjectId.is_valid(payload["sub"]):
        raise credentials_error
    user = database.users.find_one({"_id": ObjectId(payload["sub"])})
    if not user or not user.get("is_active", True):
        raise credentials_error
    return user


def require_admin(user: dict = Depends(get_current_user)) -> dict:
    """Role-based access control: valid user but not an admin -> 403."""
    if user.get("role") != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin access required")
    return user
