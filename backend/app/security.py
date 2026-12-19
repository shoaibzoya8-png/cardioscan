"""Password hashing (bcrypt, salted) and JWT creation / verification."""
from __future__ import annotations

import datetime as dt

import bcrypt
import jwt

from .config import settings

# a valid hash used to keep login timing similar when the e-mail does not exist
_DUMMY_HASH = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt()).decode()


def hash_password(plain: str) -> str:
    """bcrypt adds a random salt for every password and stores it inside the hash."""
    return bcrypt.hashpw(plain.encode("utf-8"), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str | None) -> bool:
    try:
        return bcrypt.checkpw(plain.encode("utf-8"), (hashed or _DUMMY_HASH).encode()) and hashed is not None
    except ValueError:
        return False


def create_access_token(user_id: str, role: str) -> tuple[str, int]:
    """Short-lived JWT carrying user id (sub), role and expiry. Returns (token, seconds_valid)."""
    now = dt.datetime.now(dt.timezone.utc)
    exp = now + dt.timedelta(minutes=settings.access_token_minutes)
    payload = {"sub": user_id, "role": role, "iat": now, "exp": exp}
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm), settings.access_token_minutes * 60


def decode_token(token: str) -> dict:
    """Raises jwt.PyJWTError (expired, bad signature, malformed) - callers turn that into HTTP 401."""
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm],
                      options={"require": ["exp", "sub"]})
