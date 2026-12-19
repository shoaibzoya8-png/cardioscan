"""Registration, OAuth2 password-flow login (JWT) and 'who am I'."""
from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from ..deps import get_current_user, get_database
from ..schemas import RegisterRequest, Token, UserPublic
from ..security import create_access_token, hash_password, verify_password

router = APIRouter(tags=["auth"])


def user_to_public(u: dict) -> UserPublic:
    return UserPublic(id=str(u["_id"]), email=u["email"], full_name=u["full_name"], role=u["role"],
                      is_active=u.get("is_active", True), created_at=u["created_at"])


def new_user_doc(email: str, full_name: str, password: str, role: str = "user") -> dict:
    return {"email": email.lower(), "full_name": full_name, "password_hash": hash_password(password),
            "role": role, "is_active": True, "created_at": dt.datetime.now(dt.timezone.utc)}


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, database: Database = Depends(get_database)):
    """Everyone who registers here becomes a normal 'user' (admins are created by an admin)."""
    doc = new_user_doc(body.email, body.full_name, body.password)
    try:
        doc["_id"] = database.users.insert_one(doc).inserted_id
    except DuplicateKeyError:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="An account with this email already exists")
    return user_to_public(doc)


@router.post("/token", response_model=Token)
def login(form: OAuth2PasswordRequestForm = Depends(), database: Database = Depends(get_database)):
    """OAuth2 password flow: form fields `username` (= email) and `password`.
    Failed logins always return the SAME generic message (no hint whether the email exists)."""
    user = database.users.find_one({"email": form.username.lower()})
    ok = verify_password(form.password, user["password_hash"] if user else None)
    if not user or not ok or not user.get("is_active", True):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password",
                            headers={"WWW-Authenticate": "Bearer"})
    token, expires_in = create_access_token(str(user["_id"]), user["role"])
    return Token(access_token=token, expires_in=expires_in)


@router.get("/me", response_model=UserPublic)
def me(user: dict = Depends(get_current_user)):
    return user_to_public(user)
