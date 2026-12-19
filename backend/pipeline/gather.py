"""STAGE 1 - DATA GATHERING

What it does
------------
* Reads the approved Kaggle dataset "ECG Heartbeat Categorization" (MIT-BIH part):
  data/raw/mitbih_train.csv and data/raw/mitbih_test.csv
  (each row = 187 ECG samples scaled 0-1 + 1 label column, no header).
* Every row is validated with a Pydantic model (RawBeat). Invalid rows are LOGGED
  and REJECTED - they never reach the cleaning stage.
* The raw files stay in the versioned data/raw/ folder; a manifest.json records
  the SHA-256 hash, row counts and timestamp so we always know which data a model came from.

Run alone:  python -m pipeline.gather --raw-dir data/raw
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import logging
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field, ValidationError

from .constants import N_CLASSES, N_SAMPLES, TEST_FILE, TRAIN_FILE

log = logging.getLogger("pipeline.gather")

KAGGLE_SLUG = "shayanfazeli/heartbeat"   # https://www.kaggle.com/datasets/shayanfazeli/heartbeat


class RawBeat(BaseModel):
    """Structure of ONE raw record: exactly 187 floats and a label 0..4."""

    values: list[float] = Field(min_length=N_SAMPLES, max_length=N_SAMPLES)
    label: int = Field(ge=0, lt=N_CLASSES)


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_rows(arr: np.ndarray) -> tuple[np.ndarray, int]:
    """Validate every row with Pydantic. Returns (boolean mask of valid rows, n_rejected)."""
    ok = np.ones(len(arr), dtype=bool)
    shown = 0
    for i in range(len(arr)):
        try:
            RawBeat(values=arr[i, :N_SAMPLES].tolist(), label=arr[i, N_SAMPLES])
        except ValidationError as e:
            ok[i] = False
            if shown < 5:  # do not flood the log
                log.warning("Rejected row %d: %s", i, e.errors()[0]["msg"])
                shown += 1
    return ok, int((~ok).sum())


def load_raw_csv(path: Path, max_rows: int | None = None) -> tuple[pd.DataFrame, dict]:
    """Read one CSV, validate it, return (DataFrame with columns 0..186 + 'label', report)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Download the dataset from Kaggle "
            f"(https://www.kaggle.com/datasets/{KAGGLE_SLUG}) and put the CSV files in {path.parent}/, "
            f"or run:  python -m pipeline.gather --kaggle"
        )
    df = pd.read_csv(path, header=None, nrows=max_rows)
    if df.shape[1] != N_SAMPLES + 1:
        raise ValueError(f"{path.name}: expected {N_SAMPLES + 1} columns, found {df.shape[1]}")

    ok, rejected = validate_rows(df.to_numpy(dtype=float))
    df = df[ok].reset_index(drop=True)
    df.columns = list(range(N_SAMPLES)) + ["label"]
    df["label"] = df["label"].astype(int)       # every remaining label was validated as an integer 0..4

    report = {
        "file": path.name,
        "sha256": sha256_of(path),
        "rows_read": int(len(ok)),
        "rows_valid": int(ok.sum()),
        "rows_rejected": rejected,
        "gathered_at": dt.datetime.now(dt.timezone.utc).isoformat(),
    }
    log.info("%s: %d rows read, %d valid, %d rejected", path.name, report["rows_read"],
             report["rows_valid"], rejected)
    return df, report


def download_from_kaggle(raw_dir: Path) -> None:
    """Optional helper: needs `pip install kaggle` and a ~/.kaggle/kaggle.json API token."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    subprocess.run(["kaggle", "datasets", "download", "-d", KAGGLE_SLUG, "-p", str(raw_dir), "--unzip"],
                   check=True)


def gather(raw_dir: str | Path, max_rows: int | None = None) -> dict:
    """Stage 1 entry point. Returns {'train': df, 'test': df, 'reports': [...]} and writes manifest.json."""
    raw_dir = Path(raw_dir)
    train, r_train = load_raw_csv(raw_dir / TRAIN_FILE, max_rows)
    test, r_test = load_raw_csv(raw_dir / TEST_FILE, max_rows)
    (raw_dir / "manifest.json").write_text(json.dumps([r_train, r_test], indent=2))
    return {"train": train, "test": test, "reports": [r_train, r_test]}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw-dir", default="data/raw")
    ap.add_argument("--kaggle", action="store_true", help="download the dataset with the Kaggle CLI first")
    args = ap.parse_args()
    if args.kaggle:
        download_from_kaggle(Path(args.raw_dir))
    out = gather(args.raw_dir)
    print(json.dumps(out["reports"], indent=2))
