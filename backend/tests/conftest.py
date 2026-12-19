"""Test setup: in-memory MongoDB (mongomock) + a tiny model trained on SYNTHETIC demo data."""
import os
import tempfile
from pathlib import Path

import numpy as np
import pytest

TMP = Path(tempfile.mkdtemp(prefix="cardioscan_test_"))
os.environ.update({
    "JWT_SECRET": "test-secret-test-secret-test-secret-123456",
    "MONGO_URI": "mongomock://",
    "ARTIFACTS_DIR": str(TMP / "artifacts"),
    "RAW_DATA_DIR": str(TMP / "raw"),
    "ADMIN_EMAIL": "admin@example.com",
    "ADMIN_PASSWORD": "AdminPass123",
    "FRONTEND_ORIGIN": "http://localhost:3000",
})

from tools.make_demo_data import make_frame  # noqa: E402
from pipeline.run_pipeline import run_all  # noqa: E402


@pytest.fixture(scope="session")
def demo_dir():
    raw = TMP / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(1)
    make_frame(2500, rng).to_csv(raw / "mitbih_train.csv", header=False, index=False, float_format="%.5f")
    make_frame(800, rng).to_csv(raw / "mitbih_test.csv", header=False, index=False, float_format="%.5f")
    run_all(raw, TMP / "artifacts", n_estimators=20)
    return raw


@pytest.fixture(scope="session")
def client(demo_dir):
    from fastapi.testclient import TestClient
    from app.main import app
    with TestClient(app) as c:        # `with` runs the lifespan (DB connect + model load)
        yield c


def _login(client, email, password):
    r = client.post("/token", data={"username": email, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def admin_headers(client):
    return _login(client, "admin@example.com", "AdminPass123")


@pytest.fixture(scope="session")
def user_headers(client):
    r = client.post("/register", json={"email": "user1@example.com", "full_name": "User One", "password": "UserPass123"})
    assert r.status_code == 201, r.text
    return _login(client, "user1@example.com", "UserPass123")
