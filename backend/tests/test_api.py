import datetime as dt

import jwt
import numpy as np

from app.config import settings


def beat_csv(n=3):
    rng = np.random.default_rng(0)
    rows = rng.random((n, 187)).round(4)
    return "\n".join(",".join(map(str, r)) for r in rows)


# ---------------------------------------------------------------- register / login -------------
def test_register_hashes_password_and_never_returns_it(client):
    r = client.post("/register", json={"email": "Reg@Example.com", "full_name": "Reg", "password": "GoodPass123"})
    assert r.status_code == 201
    body = r.json()
    assert body["role"] == "user" and "password" not in str(body).lower().replace("password_hash", "x")
    from app import db
    stored = db.get_db().users.find_one({"email": "reg@example.com"})
    assert stored["password_hash"].startswith("$2") and "GoodPass123" not in str(stored)


def test_register_duplicate_and_weak_password(client):
    ok = {"email": "dup@example.com", "full_name": "Dup", "password": "GoodPass123"}
    assert client.post("/register", json=ok).status_code == 201
    assert client.post("/register", json=ok).status_code == 409
    weak = client.post("/register", json={**ok, "email": "weak@example.com", "password": "weakpass"})
    assert weak.status_code == 422
    assert "weakpass" not in weak.text                      # rejected password is not echoed back


def test_login_generic_error_and_jwt_contents(client, user_headers):
    bad_pw = client.post("/token", data={"username": "user1@example.com", "password": "Wrong12345"})
    no_user = client.post("/token", data={"username": "nobody@example.com", "password": "Wrong12345"})
    assert bad_pw.status_code == no_user.status_code == 401
    assert bad_pw.json() == no_user.json()                  # identical generic message
    token = user_headers["Authorization"].split()[1]
    payload = jwt.decode(token, settings.jwt_secret, algorithms=["HS256"])
    assert payload["role"] == "user" and payload["sub"] and payload["exp"] > payload["iat"]
    assert payload["exp"] - payload["iat"] <= 30 * 60       # short lived


# ---------------------------------------------------------------- 401 on protected routes ------
def test_protected_routes_reject_missing_invalid_and_expired_tokens(client):
    for path, method in [("/predict/file", "post"), ("/metrics", "get"), ("/history", "get"), ("/info", "get")]:
        assert getattr(client, method)(path).status_code == 401
    assert client.get("/metrics", headers={"Authorization": "Bearer garbage"}).status_code == 401
    expired = jwt.encode({"sub": "x", "role": "user", "exp": dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=1)},
                         settings.jwt_secret, algorithm="HS256")
    assert client.get("/metrics", headers={"Authorization": f"Bearer {expired}"}).status_code == 401


# ---------------------------------------------------------------- predict / metrics ------------
def test_predict_json_file_sample_and_history(client, user_headers):
    beats = np.random.default_rng(1).random((2, 187)).round(4).tolist()
    r = client.post("/predict", json={"beats": beats, "true_labels": [0, 1]}, headers=user_headers)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["num_beats"] == 2 and len(d["results"]) == 2 and len(d["importance"]) == 23
    assert len(d["results"][0]["probabilities"]) == 5 and d["summary"]["labelled_beats"] == 2

    f = client.post("/predict/file", files={"file": ("b.csv", beat_csv(3), "text/csv")}, headers=user_headers)
    assert f.status_code == 200 and f.json()["num_beats"] == 3

    samples = client.get("/samples", headers=user_headers).json()
    assert samples
    name = samples[0]["name"]
    assert len(client.get(f"/samples/{name}/download", headers=user_headers).text.split(",")) == 187
    s = client.post(f"/predict/sample/{name}", headers=user_headers)
    assert s.status_code == 200 and s.json()["results"][0]["true_label"] == samples[0]["label"]

    h = client.get("/history?limit=2", headers=user_headers).json()       # query params
    assert h["total"] >= 3 and len(h["items"]) == 2


def test_predict_validation_errors(client, user_headers):
    assert client.post("/predict", json={"beats": [[0.1] * 200]}, headers=user_headers).status_code == 422
    bad = client.post("/predict/file", files={"file": ("b.csv", "abc,def\nx,y", "text/csv")}, headers=user_headers)
    assert bad.status_code == 422
    exe = client.post("/predict/file", files={"file": ("b.exe", b"123", "application/octet-stream")}, headers=user_headers)
    assert exe.status_code == 422


def test_metrics_endpoint_and_public_pages(client, user_headers):
    m = client.get("/metrics", headers=user_headers).json()
    assert {"accuracy", "macro_f1", "confusion_matrix", "roc", "per_class", "model_version"} <= m.keys()
    assert len(m["confusion_matrix"]) == 5 and len(m["roc"]["curves"]) == 5
    card = client.get("/public/model-card")                     # no token needed
    board = client.get("/public/leaderboard")
    assert card.status_code == 200 and board.status_code == 200 and len(board.json()) >= 1


# ---------------------------------------------------------------- RBAC + CRUD ------------------
def test_user_gets_403_on_admin_routes(client, user_headers):
    assert client.get("/admin/users", headers=user_headers).status_code == 403
    assert client.get("/admin/logs", headers=user_headers).status_code == 403
    assert client.post("/admin/model/reload", headers=user_headers).status_code == 403
    assert client.get("/admin/users").status_code == 401


def test_admin_user_crud(client, admin_headers):
    new = {"email": "crud@example.com", "full_name": "Crud User", "password": "CrudPass123", "role": "user"}
    created = client.post("/admin/users", json=new, headers=admin_headers)             # C
    assert created.status_code == 201
    uid = created.json()["id"]
    assert client.get(f"/admin/users/{uid}", headers=admin_headers).json()["email"] == "crud@example.com"   # R
    assert any(u["id"] == uid for u in client.get("/admin/users?role=user", headers=admin_headers).json())
    upd = client.put(f"/admin/users/{uid}", json={"role": "admin", "full_name": "Renamed"}, headers=admin_headers)  # U
    assert upd.status_code == 200 and upd.json()["role"] == "admin"
    assert client.delete(f"/admin/users/{uid}", headers=admin_headers).status_code == 204       # D
    assert client.get(f"/admin/users/{uid}", headers=admin_headers).status_code == 404
    assert client.get("/admin/users/not-an-id", headers=admin_headers).status_code == 404


def test_admin_cannot_delete_self_and_sees_all_logs(client, admin_headers, user_headers):
    me = client.get("/me", headers=admin_headers).json()
    assert client.delete(f"/admin/users/{me['id']}", headers=admin_headers).status_code == 400
    logs = client.get("/admin/logs", headers=admin_headers).json()
    assert logs["total"] >= 1 and any(i["user_email"] == "user1@example.com" for i in logs["items"])


def test_admin_reload_and_status(client, admin_headers):
    assert client.post("/admin/model/reload", headers=admin_headers).status_code == 200
    st = client.get("/admin/model/status", headers=admin_headers).json()
    assert st["loaded"] is True and st["model_version"]


# ---------------------------------------------------------------- CORS -------------------------
def test_cors_only_allows_frontend_origin(client):
    ok = client.options("/token", headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "POST"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:3000"
    evil = client.options("/token", headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in evil.headers
