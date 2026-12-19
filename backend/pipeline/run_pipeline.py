"""Runs all five stages in order and saves the artifacts the API needs.

    python -m pipeline.run_pipeline                       # uses data/raw -> artifacts/
    python -m pipeline.run_pipeline --n-estimators 200

Artifacts written to artifacts/:
    model.joblib      trained Random Forest
    features.joblib   fitted feature pipeline (identical transformation at inference)
    model_meta.json   version, dataset, sizes, cleaning summaries
    metrics.json      all test-set metrics (read by the API -> MongoDB -> dashboard charts)
    samples.csv       a few test beats per class for the "Load random beat" button
"""
from __future__ import annotations

import argparse
import datetime as dt
import logging
import time
from pathlib import Path

import numpy as np
import pandas as pd

from . import clean, evaluate, features, gather, model
from .constants import DATASET_NAME, N_SAMPLES

log = logging.getLogger("pipeline.run")
SAMPLE_COLS = list(range(N_SAMPLES))


def split_xy(df: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    return df[SAMPLE_COLS].to_numpy(dtype=np.float32), df["label"].to_numpy(dtype=int)


def save_samples(test_df: pd.DataFrame, path: Path, per_class: int = 10, seed: int = 42) -> None:
    """Keep up to `per_class` random held-out beats of every class (row = 187 values + label)."""
    picks = [g.sample(min(per_class, len(g)), random_state=seed) for _, g in test_df.groupby("label")]
    out = pd.concat(picks).reset_index(drop=True)
    out.to_csv(path, header=False, index=False, float_format="%.5f")


def make_meta(n_train: int, n_test: int, n_estimators: int, train_seconds: float, summaries: list[dict]) -> dict:
    now = dt.datetime.now(dt.timezone.utc)
    return {
        "model_version": "rf-" + now.strftime("%Y%m%d-%H%M%S"),
        "model_name": "Random Forest",
        "dataset": DATASET_NAME,
        "created_at": now.isoformat(),
        "n_train": int(n_train),
        "n_test": int(n_test),
        "n_estimators": int(n_estimators),
        "n_features": features.N_FEATURES,
        "train_seconds": round(train_seconds, 1),
        "cleaning": summaries,
    }


def save_run(artifacts_dir: Path, mdl, feats, meta: dict, metrics: dict, test_df: pd.DataFrame) -> None:
    """Writes every artifact (shared by the CLI and the notebook so both produce the same files)."""
    artifacts_dir = Path(artifacts_dir)
    model.save_artifacts(mdl, feats, meta, artifacts_dir)
    evaluate.save_metrics({**meta, **metrics}, artifacts_dir / model.METRICS_FILE)
    save_samples(test_df, artifacts_dir / model.SAMPLES_FILE)


def run_all(raw_dir="data/raw", artifacts_dir="artifacts", n_estimators: int = 100,
            max_rows: int | None = None) -> dict:
    # 1. gather -------------------------------------------------------------------------------
    data = gather.gather(raw_dir, max_rows)
    # 2. clean (outliers only removed from the training set) -----------------------------------
    train, s_train = clean.clean_beats(data["train"], "train", remove_outliers=True)
    test, s_test = clean.clean_beats(data["test"], "test", remove_outliers=False)
    X_train, y_train = split_xy(train)
    X_test, y_test = split_xy(test)
    # 3. features (fit on train only) ----------------------------------------------------------
    feats, F_train = features.fit_transform_train(X_train)
    # 4. model ---------------------------------------------------------------------------------
    t0 = time.time()
    mdl = model.train_model(F_train, y_train, n_estimators=n_estimators)
    seconds = time.time() - t0
    log.info("trained %d trees in %.1fs", n_estimators, seconds)
    # 5. evaluate on the held-out test set ----------------------------------------------------
    metrics = evaluate.evaluate_model(mdl, feats, X_test, y_test)
    log.info("test accuracy %.4f | macro F1 %.4f", metrics["accuracy"], metrics["macro_f1"])

    meta = make_meta(len(train), len(test), n_estimators, seconds, [s_train, s_test])
    save_run(Path(artifacts_dir), mdl, feats, meta, metrics, test)
    return {**meta, **metrics}


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw-dir", default="data/raw")
    ap.add_argument("--artifacts-dir", default="artifacts")
    ap.add_argument("--n-estimators", type=int, default=100)
    ap.add_argument("--max-rows", type=int, default=None, help="only read the first N rows (quick test)")
    ap.add_argument("--kaggle", action="store_true", help="download the dataset with the Kaggle CLI first")
    args = ap.parse_args()
    if args.kaggle:
        gather.download_from_kaggle(Path(args.raw_dir))
    res = run_all(args.raw_dir, args.artifacts_dir, args.n_estimators, args.max_rows)
    print(f"\nDone. version={res['model_version']}  accuracy={res['accuracy']:.4f}  macro_f1={res['macro_f1']:.4f}")
