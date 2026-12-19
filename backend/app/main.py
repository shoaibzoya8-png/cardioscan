"""CardioScan API - FastAPI app: CORS, startup (lifespan), exception handlers, routers.

Run:  uvicorn app.main:app --reload --port 8001
Docs: http://127.0.0.1:8001/docs
"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import db as db_module
from .config import settings
from .errors import BeatFormatError, ModelNotReadyError
from .metrics_store import sync_metrics
from .ml_state import state
from .routes import admin, auth, metrics, predict
from .routes.auth import new_user_doc

log = logging.getLogger("app")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


def seed_admin(database) -> None:
    """Create the first admin from ADMIN_EMAIL / ADMIN_PASSWORD (.env) if it does not exist yet."""
    if not (settings.admin_email and settings.admin_password):
        return
    if database.users.find_one({"email": settings.admin_email.lower()}) is None:
        database.users.insert_one(new_user_doc(settings.admin_email, "Administrator", settings.admin_password, "admin"))
        log.info("Seeded admin account %s", settings.admin_email)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs ONCE when the server starts: connect to MongoDB, load the model into global state."""
    settings.validate()
    database = db_module.connect(settings)
    seed_admin(database)
    if state.load(settings.artifacts_dir):
        sync_metrics(database, settings.artifacts_dir)
    yield
    db_module.close()


app = FastAPI(title="CardioScan API", version="1.0.0", lifespan=lifespan,
              description="ECG arrhythmia classification - FastAPI + MongoDB + JWT")

# CORS: only the frontend origin(s) may call the API from a browser
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.frontend_origins,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

for r in (auth.router, predict.router, metrics.router, admin.router):
    app.include_router(r)


# ------------------------------------------------------------------ exception handlers --------
@app.exception_handler(ModelNotReadyError)
async def model_not_ready(_: Request, exc: ModelNotReadyError):
    return JSONResponse(status_code=503, content={"detail": str(exc) or "Model not ready"})


@app.exception_handler(BeatFormatError)
async def bad_beats(_: Request, exc: BeatFormatError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(RequestValidationError)
async def validation_error(_: Request, exc: RequestValidationError):
    """Return only field + message. The default handler also echoes the submitted value,
    which would send a rejected PASSWORD back to the client."""
    errors = [{"loc": e["loc"], "msg": e["msg"].removeprefix("Value error, ")} for e in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})


@app.exception_handler(Exception)
async def unexpected(_: Request, exc: Exception):
    log.exception("Unhandled error")
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/", tags=["health"])
def health():
    return {"status": "ok", "model_loaded": state.ready}
