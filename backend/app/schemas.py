"""Pydantic request / response models (validation happens automatically)."""
from __future__ import annotations

import datetime as dt
import re
from typing import Literal

from pydantic import BaseModel, EmailStr, Field, field_validator

from pipeline.constants import N_CLASSES, N_SAMPLES


# ---------------------------------------------------------------- users / auth --------------
def check_password_strength(pw: str) -> str:
    if len(pw) < 8:
        raise ValueError("Password must be at least 8 characters")
    if len(pw.encode("utf-8")) > 72:
        raise ValueError("Password must be at most 72 bytes")
    if not re.search(r"[a-z]", pw) or not re.search(r"[A-Z]", pw) or not re.search(r"\d", pw):
        raise ValueError("Password needs an uppercase letter, a lowercase letter and a digit")
    return pw


class RegisterRequest(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=80)
    password: str

    @field_validator("full_name")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Name is required")
        return v

    @field_validator("password")
    @classmethod
    def _strong(cls, v: str) -> str:
        return check_password_strength(v)


class UserPublic(BaseModel):
    """What the API returns about a user - NEVER the password hash."""
    id: str
    email: EmailStr
    full_name: str
    role: Literal["user", "admin"]
    is_active: bool
    created_at: dt.datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


class AdminUserCreate(RegisterRequest):
    role: Literal["user", "admin"] = "user"


class AdminUserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=80)
    role: Literal["user", "admin"] | None = None
    is_active: bool | None = None
    password: str | None = None

    @field_validator("password")
    @classmethod
    def _strong(cls, v: str | None) -> str | None:
        return check_password_strength(v) if v is not None else v


# ---------------------------------------------------------------- prediction ----------------
class PredictRequest(BaseModel):
    """JSON body for POST /predict: one or more heartbeats (<= 187 samples each, zero padded)."""
    beats: list[list[float]] = Field(min_length=1, max_length=5000)
    true_labels: list[int] | None = Field(default=None, description="optional ground truth 0..4")
    filename: str = Field(default="beats.json", max_length=120)

    @field_validator("beats")
    @classmethod
    def _lengths(cls, beats: list[list[float]]) -> list[list[float]]:
        for i, b in enumerate(beats):
            if not 1 <= len(b) <= N_SAMPLES:
                raise ValueError(f"beat {i} has {len(b)} samples; expected 1..{N_SAMPLES}")
        return beats

    @field_validator("true_labels")
    @classmethod
    def _labels(cls, v: list[int] | None) -> list[int] | None:
        if v is not None and any(not 0 <= k < N_CLASSES for k in v):
            raise ValueError("true_labels must be integers 0..4")
        return v


class BeatResult(BaseModel):
    index: int
    prediction: int
    confidence: float
    margin: float
    needs_review: bool
    probabilities: list[float]
    true_label: int | None = None
    values: list[float]


class PredictSummary(BaseModel):
    abnormal_beats: int
    abnormal_ratio: float
    review_beats: int
    mean_confidence: float
    accuracy: float | None = None
    labelled_beats: int = 0
    dominant_class: int
    counts: list[int]
    confusion_matrix: list[list[int]] | None = None


class PredictResponse(BaseModel):
    filename: str
    num_beats: int
    inference_ms: float
    model_version: str
    importance: list[float]          # 23 numbers: how much the model relies on each ~64 ms band
    summary: PredictSummary
    results: list[BeatResult]
