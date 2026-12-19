"""ML pipeline for CardioScan - the five stages of the AI lifecycle.

    gather.py    stage 1  collect + validate raw ECG beats
    clean.py     stage 2  missing values, duplicates, outliers, types
    features.py  stage 3  feature engineering (fit on train only)
    model.py     stage 4  train / save / load the Random Forest
    evaluate.py  stage 5  accuracy, precision, recall, F1, confusion matrix, ROC

run_pipeline.py wires the five stages together (CLI + used by the notebook and by
the admin "retrain" endpoint of the API).
"""
