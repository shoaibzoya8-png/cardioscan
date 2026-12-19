"""STAGE 2 - DATA CLEANING

Steps (in this order) and WHY:
1. Normalise types      - values -> float32, label -> int, values clipped to [0, 1]
                          (the dataset is already scaled 0-1, anything outside is a glitch).
2. Missing values       - rows with a missing label, or with more than 20% missing samples, are REMOVED
                          (too little signal left to trust). Remaining gaps are FILLED with 0.0, because
                          ECG beats are zero-padded at the end, so 0 is the natural "no signal" value.
3. Duplicate rows       - exact duplicates are removed (keeps the first) so the model cannot just memorise them.
4. Flat-line beats      - beats with no signal at all (max == min) are removed.
5. Outliers (IQR)       - beat ENERGY (sum of squares) outside  Q1 - k*IQR  ..  Q3 + k*IQR  is removed,
                          but ONLY inside the Normal class and ONLY for the training set.
                          Reason: arrhythmia beats are rare and "look abnormal" by definition - removing them
                          as outliers would delete exactly what we want to detect. We also never touch the
                          test set, otherwise the test would become artificially easy.

A before/after summary is logged and returned (see format_summary).
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from .constants import CLASS_NAMES, N_SAMPLES

log = logging.getLogger("pipeline.clean")


def _class_counts(df: pd.DataFrame) -> dict:
    counts = df["label"].value_counts().to_dict()
    return {CLASS_NAMES[int(k)]: int(v) for k, v in sorted(counts.items())}


def clean_beats(df: pd.DataFrame, name: str = "train", remove_outliers: bool = True,
                iqr_k: float = 3.0, max_missing_frac: float = 0.2) -> tuple[pd.DataFrame, dict]:
    """Clean one dataframe (columns 0..186 + 'label'). Returns (clean_df, summary)."""
    summary: dict = {"name": name, "rows_before": int(len(df)), "class_counts_before": _class_counts(df)}
    df = df.copy()
    sample_cols = list(range(N_SAMPLES))

    # 1. types ---------------------------------------------------------------------------------
    df[sample_cols] = df[sample_cols].astype("float32")
    before_clip = df[sample_cols].to_numpy()
    clipped = int(((before_clip < 0) | (before_clip > 1)).sum())
    df[sample_cols] = df[sample_cols].clip(0.0, 1.0)
    summary["values_clipped"] = clipped

    # 2. missing values ------------------------------------------------------------------------
    bad_label = df["label"].isna()
    missing_frac = df[sample_cols].isna().mean(axis=1)
    drop = bad_label | (missing_frac > max_missing_frac)
    summary["null_rows_removed"] = int(drop.sum())
    df = df[~drop]
    summary["null_values_filled"] = int(df[sample_cols].isna().sum().sum())
    df[sample_cols] = df[sample_cols].fillna(0.0)
    df["label"] = df["label"].astype(int)

    # 3. duplicates ----------------------------------------------------------------------------
    n = len(df)
    df = df.drop_duplicates()
    summary["duplicates_removed"] = n - len(df)

    # 4. flat-line beats -----------------------------------------------------------------------
    x = df[sample_cols].to_numpy()
    flat = (x.max(axis=1) - x.min(axis=1)) < 1e-6
    summary["flatline_removed"] = int(flat.sum())
    df = df[~flat]

    # 5. outliers (IQR on beat energy, Normal class of the training set only) -----------------
    summary["outliers_removed"] = 0
    if remove_outliers:
        energy = (df[sample_cols].to_numpy() ** 2).sum(axis=1)
        normal = (df["label"] == 0).to_numpy()
        q1, q3 = np.percentile(energy[normal], [25, 75])
        iqr = q3 - q1
        outlier = normal & ((energy < q1 - iqr_k * iqr) | (energy > q3 + iqr_k * iqr))
        summary["outliers_removed"] = int(outlier.sum())
        df = df[~outlier]

    df = df.reset_index(drop=True)
    summary["rows_after"] = int(len(df))
    summary["class_counts_after"] = _class_counts(df)
    log.info(format_summary(summary))
    return df, summary


def format_summary(s: dict) -> str:
    """Human readable before/after summary (printed in the notebook, logged by the pipeline)."""
    return (
        f"[clean:{s['name']}] rows {s['rows_before']} -> {s['rows_after']} | "
        f"null rows removed {s['null_rows_removed']}, null values filled {s['null_values_filled']}, "
        f"duplicates removed {s['duplicates_removed']}, flat-line removed {s['flatline_removed']}, "
        f"outliers removed {s['outliers_removed']}, values clipped {s['values_clipped']}"
    )
