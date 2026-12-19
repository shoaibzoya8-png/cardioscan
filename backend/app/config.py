"""Settings come from environment variables (.env file). Secrets are NEVER written in source code."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _path(env_name: str, default: str) -> Path:
    p = Path(os.getenv(env_name, default))
    return p if p.is_absolute() else BASE_DIR / p


@dataclass
class Settings:
    mongo_uri: str = field(default_factory=lambda: os.getenv("MONGO_URI", "mongodb://localhost:27017"))
    mongo_db: str = field(default_factory=lambda: os.getenv("MONGO_DB", "cardioscan"))
    jwt_secret: str = field(default_factory=lambda: os.getenv("JWT_SECRET", ""))
    jwt_algorithm: str = "HS256"
    access_token_minutes: int = field(default_factory=lambda: int(os.getenv("ACCESS_TOKEN_MINUTES", "30")))
    # comma separated list of allowed browser origins (CORS) - only the frontend
    frontend_origins: list[str] = field(default_factory=lambda: [
        o.strip() for o in os.getenv("FRONTEND_ORIGIN", "http://localhost:3000").split(",") if o.strip()])
    admin_email: str = field(default_factory=lambda: os.getenv("ADMIN_EMAIL", ""))
    admin_password: str = field(default_factory=lambda: os.getenv("ADMIN_PASSWORD", ""))
    artifacts_dir: Path = field(default_factory=lambda: _path("ARTIFACTS_DIR", "artifacts"))
    raw_dir: Path = field(default_factory=lambda: _path("RAW_DATA_DIR", "data/raw"))
    max_upload_bytes: int = 20 * 1024 * 1024
    max_beats: int = 5000

    def validate(self) -> None:
        if not self.jwt_secret:
            raise RuntimeError("JWT_SECRET is not set. Copy .env.example to .env and set a long random value.")


settings = Settings()
