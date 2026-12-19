import numpy as np
import pandas as pd

from pipeline import clean, evaluate, features, gather
from pipeline.constants import N_SAMPLES
from tools.make_demo_data import make_frame


def _frame(n=300, seed=0):
    df = make_frame(n, np.random.default_rng(seed))
    df.columns = list(range(N_SAMPLES)) + ["label"]
    df["label"] = df["label"].astype(int)
    return df


def test_gather_rejects_invalid_rows(tmp_path):
    df = make_frame(50, np.random.default_rng(0))
    df.loc[3, N_SAMPLES] = 9            # impossible class id
    df.loc[7, N_SAMPLES] = 2.5          # not an integer
    path = tmp_path / "x.csv"
    df.to_csv(path, header=False, index=False)
    out, report = gather.load_raw_csv(path)
    assert report["rows_rejected"] == 2 and len(out) == 48 and len(report["sha256"]) == 64


def test_clean_handles_every_defect():
    df = _frame()
    df.loc[0, 5] = np.nan                                  # a few missing samples -> filled
    df.loc[1, list(range(100))] = np.nan                   # > 20% missing -> row removed
    df.loc[2, "label"] = np.nan                            # missing label -> row removed
    df.loc[10] = df.loc[11]                                # duplicate row
    df.loc[20, list(range(N_SAMPLES))] = 0.0               # flat line
    df.loc[21, list(range(N_SAMPLES))] = 0.0
    df.loc[21, list(range(150))] = 1.0                     # huge energy (not flat), class Normal
    df.loc[21, "label"] = 0
    df.loc[30, 3] = 1.7                                    # out of range -> clipped
    out, s = clean.clean_beats(df, "train")
    assert s["null_rows_removed"] == 2 and s["null_values_filled"] == 1
    assert s["duplicates_removed"] >= 1 and s["flatline_removed"] >= 1
    assert s["outliers_removed"] >= 1 and s["values_clipped"] >= 1
    assert out.isna().sum().sum() == 0 and s["rows_after"] == len(out) < s["rows_before"]
    assert out[list(range(N_SAMPLES))].to_numpy().max() <= 1.0


def test_clean_never_removes_outliers_from_rare_classes_or_test():
    df = _frame()
    df.loc[5, list(range(N_SAMPLES))] = 0.0
    df.loc[5, list(range(150))] = 1.0
    df.loc[5, "label"] = 2                                  # abnormal beat that "looks" extreme
    out, _ = clean.clean_beats(df, "train")
    assert (out["label"] == 2).sum() == (df["label"] == 2).sum()      # rare class untouched
    out_test, s = clean.clean_beats(df, "test", remove_outliers=False)
    assert s["outliers_removed"] == 0


def test_features_fit_on_train_only_and_shape():
    tr, te = _frame(200, 1), _frame(100, 2)
    Xtr = tr[list(range(N_SAMPLES))].to_numpy(np.float32)
    Xte = te[list(range(N_SAMPLES))].to_numpy(np.float32)
    pipe, Ftr = features.fit_transform_train(Xtr)
    Fte = features.transform(pipe, Xte)
    assert Ftr.shape == (200, features.N_FEATURES) == (200, 217) and Fte.shape[1] == 217
    assert np.allclose(Ftr.mean(axis=0)[:187], 0, atol=1e-5)        # train is centred
    assert not np.allclose(Fte.mean(axis=0), 0, atol=1e-3)           # test is NOT re-fitted


def test_evaluate_perfect_predictions():
    y = np.array([0, 0, 1, 2, 3, 4, 0, 1])
    proba = np.eye(5)[y]
    m = evaluate.evaluate_predictions(y, proba)
    assert m["accuracy"] == 1.0 and m["macro_f1"] == 1.0
    assert np.trace(np.array(m["confusion_matrix"])) == len(y)
    assert len(m["roc"]["curves"]) == 5 and len(m["roc"]["fpr"]) == 101
