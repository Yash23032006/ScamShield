from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    BASE_DIR / "backend/ml/datasets/"
    "indian_financial_scam_validation.csv"
)

MODEL_PATHS = {
    "Existing candidate": (
        BASE_DIR / "backend/ml/saved_models/"
        "scam_detection_model_candidate.joblib"
    ),
    "No-stopwords": (
        BASE_DIR / "backend/ml/saved_models/"
        "scam_detection_model_no_stopwords.joblib"
    ),
}

df = pd.read_csv(DATASET_PATH)

X = df["message"].astype(str)
y = df["label"].str.strip().str.lower().map({
    "legitimate": 0,
    "scam": 1,
})

if y.isna().any():
    raise ValueError("Unknown labels found in validation dataset.")

thresholds = [0.50, 0.60, 0.65, 0.70]

results = []

for model_name, model_path in MODEL_PATHS.items():

    model = joblib.load(model_path)

    classes = list(model.named_steps["classifier"].classes_)
    scam_index = classes.index("scam")

    probabilities = model.predict_proba(X)[:, scam_index]

    for threshold in thresholds:

        predictions = (
            probabilities >= threshold
        ).astype(int)

        tn, fp, fn, tp = confusion_matrix(
            y,
            predictions,
            labels=[0, 1]
        ).ravel()

        results.append({
            "model": model_name,
            "threshold": threshold,
            "accuracy": round(
                accuracy_score(y, predictions) * 100, 2
            ),
            "precision": round(
                precision_score(y, predictions) * 100, 2
            ),
            "recall": round(
                recall_score(y, predictions) * 100, 2
            ),
            "f1_score": round(
                f1_score(y, predictions) * 100, 2
            ),
            "TN": tn,
            "FP": fp,
            "FN": fn,
            "TP": tp,
        })

result_df = pd.DataFrame(results)

output_path = (
    BASE_DIR / "backend/ml/reports/"
    "indian_model_comparison.csv"
)

output_path.parent.mkdir(parents=True, exist_ok=True)
result_df.to_csv(output_path, index=False)

print("\n========== INDIAN MODEL COMPARISON ==========")
print(result_df.to_string(index=False))

print("\nReport saved:", output_path)