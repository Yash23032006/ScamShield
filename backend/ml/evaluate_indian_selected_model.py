from pathlib import Path

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
)

BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_PATH = (
    BASE_DIR / "backend/ml/datasets/"
    "indian_financial_scam_test.csv"
)

MODEL_PATH = (
    BASE_DIR / "backend/ml/saved_models/"
    "scam_detection_model_no_stopwords.joblib"
)

OUTPUT_PATH = (
    BASE_DIR / "backend/ml/reports/"
    "indian_final_selected_model_predictions.csv"
)

THRESHOLD = 0.70

df = pd.read_csv(DATASET_PATH)

X = df["message"].astype(str)

y = df["label"].str.strip().str.lower().map({
    "legitimate": 0,
    "scam": 1,
})

if y.isna().any():
    raise ValueError("Unknown labels found in final test dataset.")

model = joblib.load(MODEL_PATH)

classes = list(model.named_steps["classifier"].classes_)
scam_index = classes.index("scam")

probabilities = model.predict_proba(X)[:, scam_index]

predictions = (probabilities >= THRESHOLD).astype(int)

tn, fp, fn, tp = confusion_matrix(
    y,
    predictions,
    labels=[0, 1]
).ravel()

print("\n========== FINAL INDIAN TEST RESULTS ==========")
print("Model: No-stopwords")
print("Threshold:", THRESHOLD)
print("Total messages:", len(df))

print(f"Accuracy:  {accuracy_score(y, predictions) * 100:.2f}%")
print(f"Precision: {precision_score(y, predictions) * 100:.2f}%")
print(f"Recall:    {recall_score(y, predictions) * 100:.2f}%")
print(f"F1-score:  {f1_score(y, predictions) * 100:.2f}%")

print("\nConfusion Matrix:")
print(confusion_matrix(y, predictions, labels=[0, 1]))

print("\nTN:", tn)
print("FP:", fp)
print("FN:", fn)
print("TP:", tp)

print("\nClassification Report:")
print(classification_report(
    y,
    predictions,
    labels=[0, 1],
    target_names=["legitimate", "scam"],
    zero_division=0
))

df["actual"] = y.map({
    0: "legitimate",
    1: "scam",
})

df["scam_probability"] = probabilities
df["predicted"] = pd.Series(predictions).map({
    0: "legitimate",
    1: "scam",
}).values

df["correct"] = (
    df["actual"] == df["predicted"]
)

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT_PATH, index=False)

print("\nPredictions saved:", OUTPUT_PATH)
