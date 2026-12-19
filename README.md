# CardioScan — AI-Powered ECG Arrhythmia Detection

A secure full-stack AI web application: a **Next.js (App Router)** frontend talks to a **FastAPI** backend that runs a
five-stage **machine-learning pipeline (Random Forest)** and stores users, prediction logs and model metrics in **MongoDB**.
Semester project — Web Engineering & AI.

> For research and education only — not a medical device.

## Group members

| Name | Roll number | Main part |
|---|---|---|
| `[Member 1]` | `[Roll no.]` | |
| `[Member 2]` | `[Roll no.]` | |
| `[Member 3]` | `[Roll no.]` | |

## Problem

Classify a single ECG heartbeat (187 samples at 125 Hz) into one of five AAMI classes:
**N** Normal · **S** Supraventricular · **V** Ventricular · **F** Fusion · **Q** Unknown.
Data: [ECG Heartbeat Categorization Dataset (Kaggle)](https://www.kaggle.com/datasets/shayanfazeli/heartbeat) — the MIT-BIH part,
87,554 training and 21,892 test beats (an 80 / 20 split), 187 features each.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, Recharts, plain CSS (light + dark theme) |
| Backend | FastAPI, Pydantic v2, Uvicorn |
| ML | scikit-learn `RandomForestClassifier`, NumPy, pandas, joblib |
| Database | MongoDB (pymongo): `users`, `predictions`, `model_metrics` |
| Security | bcrypt (salted) password hashing, OAuth2 password flow, short-lived JWT (PyJWT), RBAC (`user` / `admin`), restricted CORS |

## Project structure

```
frontend/                 Next.js app
  app/                    pages (file-based routes)
  components/             reusable components (Navbar, FormInput, Loader, ChartCard, RocChart, ...)
  hooks/                  useAuth (custom hook + provider), useFetch (custom hook)
  lib/                    api.js (all backend calls), auth.js, validators.js, classes.js
backend/
  app/                    FastAPI: main.py, routes/, security.py, deps.py, schemas.py, db.py, ml_state.py
  pipeline/               gather.py  clean.py  features.py  model.py  evaluate.py  run_pipeline.py
  tests/                  pytest (pipeline + API + security)
  data/raw/               put mitbih_train.csv and mitbih_test.csv here
  artifacts/              trained model + metrics (created by the pipeline)
notebooks/                ECG_Arrhythmia_RandomForest.ipynb  (walks through the 5 stages)
docs/                     viva notes, screenshots
```

## Setup and run (Windows PowerShell; on macOS/Linux use `python3`, `source .venv/bin/activate`, `cp`, `npm`)

**Needs:** Python 3.10+, Node.js 20+, and MongoDB — either the local Community Server (`mongodb://localhost:27017`)
or a free [MongoDB Atlas](https://www.mongodb.com/atlas) cluster (put its connection string in `MONGO_URI`).

### 1. Get the dataset
Download the Kaggle dataset and copy **`mitbih_train.csv`** and **`mitbih_test.csv`** into `backend/data/raw/`
(or `pip install kaggle`, add your API token, and run `python -m pipeline.gather --kaggle` from `backend/`).

### 2. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
Copy-Item .env.example .env        # then open .env and set JWT_SECRET (see the comment inside)
.\.venv\Scripts\python -m pipeline.run_pipeline      # trains the model (a few minutes) -> artifacts/
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8001
```
API docs (Swagger): http://127.0.0.1:8001/docs . The first admin account is created from `ADMIN_EMAIL` / `ADMIN_PASSWORD` in `.env`.

You can also train in the notebook instead of the command line: open `notebooks/ECG_Arrhythmia_RandomForest.ipynb`
(`pip install -r requirements-dev.txt`, then `jupyter notebook`) and run all cells — it writes the same files to `backend/artifacts/`.

### 3. Frontend
```powershell
cd frontend
Copy-Item .env.example .env.local
npm.cmd install
npm.cmd run dev          # http://localhost:3000
```
Production build: `npm.cmd run build` then `npm.cmd start` (keep the backend running while building — the static
model-documentation page reads the accuracy numbers from the API at build time).

`start.bat` in the project root starts both servers after the one-time setup.

### 4. Tests
```powershell
cd backend
.\.venv\Scripts\pip install -r requirements-dev.txt
.\.venv\Scripts\python -m pytest -q
```
The tests use an in-memory fake MongoDB (`mongomock`) and a tiny synthetic dataset — only for testing. All reported
metrics come from the real Kaggle data.

## Rendering strategy (Next.js) and why

| Page | Strategy | Reason |
|---|---|---|
| `/` landing | **SSG** | static content, fastest load, SEO |
| `/model` model documentation | **SSG** | public, rarely changing; accuracy numbers are fetched once at build time |
| `/leaderboard` model versions | **ISR** (`revalidate = 60`) | public, but changes when an admin retrains — refreshes itself about once a minute without a rebuild |
| `/login`, `/register` | **CSR** | form driven, no SEO need |
| `/dashboard` AI workspace | **CSR** | per-user data, JWT, live inference states |
| `/metrics` | **CSR** | fetched after login with the JWT |
| `/history`, `/admin` | **CSR** | per-user / admin-only data |

Private pages are wrapped in `<RequireAuth>`: no token → redirect to `/login`; a normal user on `/admin` → redirected to the dashboard.
Server Components are the default (landing, model, leaderboard, layout); `"use client"` is only used where state, effects or browser APIs are needed.

## The five AI pipeline stages (`backend/pipeline/`)

| Stage | File | What it does |
|---|---|---|
| 1 Gather | `gather.py` | reads the Kaggle CSVs, validates **every row with a Pydantic model** (invalid rows are logged and rejected), writes `data/raw/manifest.json` with SHA-256 hashes |
| 2 Clean | `clean.py` | types + clipping to [0,1]; missing values (remove rows with > 20 % missing, fill the rest with 0); duplicates; flat lines; IQR outliers (Normal class of the training set only); prints a before/after summary |
| 3 Features | `features.py` | 3 transformations, fitted on **train only** and saved with joblib: band means (+23), beat statistics (+7), StandardScaler → 217 features |
| 4 Model | `model.py` | Random Forest, 100 trees, `class_weight="balanced_subsample"`; saved/loaded with joblib |
| 5 Evaluate | `evaluate.py` | accuracy, precision, recall, F1, specificity, confusion matrix, ROC (one-vs-rest) on the held-out test set; stored in MongoDB with model version + timestamp |

The API loads the model and the fitted feature pipeline **once at startup** (FastAPI `lifespan`) into global state.

## API overview

| Method | Path | Access | Purpose |
|---|---|---|---|
| POST | `/register` | public | create account (Pydantic validation, unique email, password strength, bcrypt) |
| POST | `/token` | public | OAuth2 password flow → short-lived JWT (user id, role, expiry) |
| GET | `/me` | JWT | current user |
| POST | `/predict` | JWT | JSON `{beats: [[187 numbers], ...]}` → predictions (saved to MongoDB) |
| POST | `/predict/file` | JWT | same, from an uploaded `.csv` / `.txt` / `.npy` |
| GET | `/samples`, `/samples/{name}/download`, `POST /predict/sample/{name}` | JWT | example test beats |
| GET | `/info` | JWT | loaded model info |
| GET | `/metrics` | JWT | full test-set metrics (confusion matrix, ROC, per-class) for the charts |
| GET | `/history?skip=&limit=` | JWT | the user's own prediction runs |
| GET | `/public/model-card`, `/public/leaderboard` | public | read-only aggregates for the SSG / ISR pages |
| GET/POST/PUT/DELETE | `/admin/users`, `/admin/users/{id}` | admin (403 otherwise) | **full CRUD** on the users collection |
| GET | `/admin/logs` | admin | prediction logs of all users |
| POST | `/admin/model/reload`, `/admin/model/retrain`; GET `/admin/model/status` | admin | reload or retrain the model |

Errors: 401 missing/invalid/expired token · 403 wrong role · 409 duplicate email · 422 validation (never echoes passwords) · 503 model not trained.
Failed logins always return the same generic message.

## Security notes
- Passwords: bcrypt with a random salt per password; never stored, logged or returned in plain text.
- JWT signed with `JWT_SECRET` from `.env` (never in source), expires after `ACCESS_TOKEN_MINUTES` (default 30).
- CORS allows only `FRONTEND_ORIGIN`. `.env` files are in `.gitignore`; `.env.example` files are provided.
- The token is kept in `localStorage` (simple; readable by scripts if the site had an XSS bug) — httpOnly cookies would be the next step.

## Requirements checklist
| Requirement | Where | Status |
|---|---|---|
| ≥ 4 pages, 5 reusable components, 1 custom hook | 9 pages; `components/`; `useAuth`, `useFetch` | implemented, browser-tested |
| Controlled form + validation, keyed lists | `login`, `register`, admin "Add user"; history / admin tables | implemented, browser-tested |
| Loading / empty / error states for API calls | `Loader`, `EmptyState`, `ErrorAlert` | implemented |
| SSG / SSR / CSR split + one ISR page | table above | implemented |
| Protected routes | `RequireAuth` | browser-tested |
| ≥ 3 live charts from the metrics API | confusion matrix, ROC (Recharts), accuracy/precision/recall/F1 bars (Recharts) | implemented, browser-tested |
| 5 pipeline stages as separate modules | `backend/pipeline/` | implemented, unit-tested |
| Pydantic validation of raw records | `gather.RawBeat` | unit-tested |
| Model loaded once at startup, protected `/predict`, predictions saved | `lifespan`, `routes/predict.py` | API-tested |
| Metrics on held-out test set, stored with version + timestamp, `GET /metrics` | `evaluate.py`, `metrics_store.py` | API-tested |
| CRUD, query/path params, custom exception handlers | `/admin/users…`, `/history`, `main.py` | API-tested |
| bcrypt, OAuth2 `/token`, short-lived JWT, `get_current_user`, 401 / 403, RBAC | `security.py`, `deps.py` | API-tested |
| CORS only for the frontend, secrets in `.env` | `main.py`, `.gitignore` | API-tested |
| Optional: refresh tokens | — | not implemented |

**To do by the group before submission:** fill in the member table, train on the real Kaggle data and add your **final metrics + 3 screenshots**
(`docs/screenshots/`), get the topic approved by the instructor, write the report (justify the rendering choices, acknowledge sources below).

## Acknowledgements
- Dataset: *ECG Heartbeat Categorization Dataset* by Shayan Fazeli (Kaggle), derived from the **MIT-BIH Arrhythmia Database** (Moody & Mark, 2001; PhysioNet).
- Libraries: FastAPI, Pydantic, scikit-learn, pandas, NumPy, pymongo, PyJWT, bcrypt, Next.js, React, Recharts.
- **AI assistance:** parts of this code were written with the help of an AI assistant (Claude). Every group member must be able to explain all of it — see `docs/VIVA_NOTES.md`.

## Screenshots
_Add your three final screenshots here (see `docs/screenshots/README.md`)._
