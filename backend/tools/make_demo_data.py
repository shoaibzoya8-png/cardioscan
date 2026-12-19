"""DEMO DATA GENERATOR - only for quick smoke tests / automated tests.

Creates SYNTHETIC ECG-like beats in the same format as the Kaggle MIT-BIH files
(187 values scaled 0-1 + label, no header). It is NOT real patient data.
Never report metrics from this data - the project must use the real Kaggle dataset.

    python tools/make_demo_data.py --out data/demo --n-train 6000 --n-test 1500
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

N = 187
T = np.arange(N)
PROBS = np.array([0.83, 0.025, 0.066, 0.007, 0.072])   # same imbalance as MIT-BIH


def _g(center, width, amp):
    return amp * np.exp(-0.5 * ((T - center) / width) ** 2)


def make_beat(label: int, rng: np.random.Generator) -> np.ndarray:
    j = rng.normal(0, 1.5)
    if label == 0:    # normal: narrow QRS, upright T
        sig = _g(12 + j, 2.0, 1.0) + _g(55 + j, 7, 0.30) + _g(95 + j, 5, 0.10)
    elif label == 1:  # supraventricular: early beat, small T
        sig = _g(8 + j, 2.0, 1.0) + _g(35 + j, 5, 0.18) + _g(110 + j, 6, 0.12)
    elif label == 2:  # ventricular: wide QRS, inverted T
        sig = _g(14 + j, 6.0, 1.0) - _g(70 + j, 9, 0.25)
    elif label == 3:  # fusion: in-between
        sig = _g(13 + j, 4.0, 0.9) + _g(50 + j, 9, 0.12) - _g(85 + j, 6, 0.1)
    else:             # unknown / paced: odd spike pattern
        sig = _g(10 + j, 1.2, 0.7) + _g(40 + j, 1.5, 0.9) + _g(75 + j, 8, 0.2)
    sig = sig + rng.normal(0, 0.012, N)
    sig = (sig - sig.min()) / (sig.max() - sig.min() + 1e-9)
    end = int(rng.integers(120, N + 1))           # shorter beats are zero padded like in the real data
    sig[end:] = 0.0
    return sig


def make_frame(n: int, rng: np.random.Generator) -> pd.DataFrame:
    labels = rng.choice(5, size=n, p=PROBS)
    labels[:5] = np.arange(5)                      # make sure every class appears
    rows = [np.append(make_beat(int(k), rng), k) for k in labels]
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/demo")
    ap.add_argument("--n-train", type=int, default=6000)
    ap.add_argument("--n-test", type=int, default=1500)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(a.seed)
    make_frame(a.n_train, rng).to_csv(out / "mitbih_train.csv", header=False, index=False, float_format="%.5f")
    make_frame(a.n_test, rng).to_csv(out / "mitbih_test.csv", header=False, index=False, float_format="%.5f")
    print(f"wrote synthetic demo data to {out}/")
