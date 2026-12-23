

import joblib
import pandas as pd

from pathlib import Path
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
)

BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = BASE_DIR / "backend/ml/saved_models/scam_detection_model_candidate.joblib"
DATASET_PATH = BASE_DIR / "backend/ml/datasets/indian_financial_scam_test.csv"
REPORT_DIR = BASE_DIR / "backend/ml/reports"
REPORT_PATH = REPORT_DIR / "indian_financial_scam_results.csv"


def main():
    print("Loading model...", flush=True)
    model = joblib.load(MODEL_PATH)

    print("Loading dataset...", flush=True)
    df = pd.read_csv(DATASET_PATH)

    if not {"message", "label"}.issubset(df.columns):
        raise ValueError("Dataset must contain message and label columns.")

    if df.empty or df.isnull().any().any():
        raise ValueError("Dataset is empty or contains missing values.")

    if not set(df["label"].unique()).issubset({"scam", "legitimate"}):
        raise ValueError("Unexpected labels found.")

    actual = df["label"].tolist()
    messages = df["message"].astype(str).tolist()

    print(f"Total messages: {len(df)}", flush=True)

    print("Predicting...", flush=True)
    predicted = model.predict(messages).tolist()

    accuracy = accuracy_score(actual, predicted)
    precision = precision_score(actual, predicted, pos_label="scam", zero_division=0)
    recall = recall_score(actual, predicted, pos_label="scam", zero_division=0)
    f1 = f1_score(actual, predicted, pos_label="scam", zero_division=0)

    print("\n========== EVALUATION RESULTS ==========")
    print(f"Accuracy:  {accuracy * 100:.2f}%")
    print(f"Precision: {precision * 100:.2f}%")
    print(f"Recall:    {recall * 100:.2f}%")
    print(f"F1-score:  {f1 * 100:.2f}%")

    print("\n========== CLASSIFICATION REPORT ==========")
    print(classification_report(
        actual,
        predicted,
        labels=["legitimate", "scam"],
        target_names=["Legitimate", "Scam"],
        zero_division=0,
    ))

    matrix = confusion_matrix(
        actual,
        predicted,
        labels=["legitimate", "scam"],
    )

    print("========== CONFUSION MATRIX ==========")
    print("                    Predicted")
    print("                 Legitimate    Scam")
    print(f"Actual Legitimate    {matrix[0][0]:4d}       {matrix[0][1]:4d}")
    print(f"Actual Scam         {matrix[1][0]:4d}       {matrix[1][1]:4d}")

    results = df.copy()
    results["predicted_label"] = predicted
    results["correct"] = results["label"] == results["predicted_label"]

    results["error_type"] = ""

    results.loc[
        (results["label"] == "legitimate") &
        (results["predicted_label"] == "scam"),
        "error_type"
    ] = "False Positive"

    results.loc[
        (results["label"] == "scam") &
        (results["predicted_label"] == "legitimate"),
        "error_type"
    ] = "False Negative"

    false_positives = results[results["error_type"] == "False Positive"]
    false_negatives = results[results["error_type"] == "False Negative"]

    print("\n========== ERROR ANALYSIS ==========")
    print(f"Correct predictions: {results['correct'].sum()}")
    print(f"Incorrect predictions: {(~results['correct']).sum()}")
    print(f"False positives: {len(false_positives)}")
    print(f"False negatives: {len(false_negatives)}")

    for _, row in false_positives.iterrows():
        print(f"\nFALSE POSITIVE: {row['message']}")

    for _, row in false_negatives.iterrows():
        print(f"\nFALSE NEGATIVE: {row['message']}")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    results.to_csv(REPORT_PATH, index=False)

    print(f"\nDetailed report saved to: {REPORT_PATH}")
    print("\nEvaluation completed successfully.")


if __name__ == "__main__":
    main()
