"""Shared constants. The class ids match what the frontend expects (frontend/lib/classes.js)."""

N_SAMPLES = 187          # samples per heartbeat (125 Hz  ->  1.496 s)
SAMPLING_HZ = 125
N_CLASSES = 5
N_BANDS = 23             # the beat is split into 23 bands of ~8 samples (~64 ms) for features + UI

# AAMI heartbeat classes of the MIT-BIH dataset
CLASS_CODES = ["N", "S", "V", "F", "Q"]
CLASS_NAMES = ["Normal", "Supraventricular", "Ventricular", "Fusion", "Unknown"]

DATASET_NAME = "MIT-BIH Arrhythmia (Kaggle: ECG Heartbeat Categorization)"
TRAIN_FILE = "mitbih_train.csv"
TEST_FILE = "mitbih_test.csv"
