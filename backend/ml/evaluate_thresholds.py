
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

MODEL_PATH = (
    BASE_DIR
    / "backend/ml/saved_models/scam_detection_model_candidate.joblib"
)

DATASET_PATH = (
    BASE_DIR
    / "backend/ml/datasets/indian_financial_scam_validation.csv"
)

REPORT_DIR = BASE_DIR / "backend/ml/reports"

THRESHOLDS = [0.50, 0.55, 0.60, 0.65, 0.70]


def main():
    print("\nLoading candidate model...")

    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model not found: {MODEL_PATH}")

    if not DATASET_PATH.exists():
        raise FileNotFoundError(f"Dataset not found: {DATASET_PATH}")

    model = joblib.load(MODEL_PATH)

    if "scam" not in model.classes_:
        raise ValueError("Model does not contain the 'scam' class.")

    print("Model loaded successfully.")
    print("Model classes:", model.classes_)

    print("\nLoading validation dataset...")

    df = pd.read_csv(DATASET_PATH)

    required_columns = {"message", "label"}

    if not required_columns.issubset(df.columns):
        raise ValueError("Dataset must contain message and label columns.")

    if df.isnull().any().any():
        raise ValueError("Dataset contains missing values.")

    if set(df["label"].unique()) != {"scam", "legitimate"}:
        raise ValueError("Dataset must contain scam and legitimate labels.")

    if len(df) != 100:
        raise ValueError(f"Expected 100 messages, found {len(df)}.")

    if df["label"].value_counts().to_dict() != {
        "scam": 50,
        "legitimate": 50,
    }:
        raise ValueError("Expected exactly 50 scam and 50 legitimate messages.")

    messages = df["message"].astype(str).str.strip().tolist()

    if any(not message for message in messages):
        raise ValueError("Dataset contains blank messages.")

    y_true = df["label"].tolist()

    print("Validation messages:", len(df))
    print(df["label"].value_counts().to_string())

    print("\nCalculating scam probabilities...")

    scam_index = list(model.classes_).index("scam")
    probabilities = model.predict_proba(messages)[:, scam_index]

    results = []

    detailed_results = df.copy()
    detailed_results["scam_probability"] = probabilities

    for threshold in THRESHOLDS:
        predictions = [
            "scam" if probability >= threshold else "legitimate"
            for probability in probabilities
        ]

        accuracy = accuracy_score(y_true, predictions)
        precision = precision_score(
            y_true, predictions, pos_label="scam", zero_division=0
        )
        recall = recall_score(
            y_true, predictions, pos_label="scam", zero_division=0
        )
        f1 = f1_score(
            y_true, predictions, pos_label="scam", zero_division=0
        )

        tn, fp, fn, tp = confusion_matrix(
            y_true,
            predictions,
            labels=["legitimate", "scam"],
        ).ravel()

        results.append({
            "threshold": threshold,
            "accuracy": round(accuracy * 100, 2),
            "precision": round(precision * 100, 2),
            "recall": round(recall * 100, 2),
            "f1_score": round(f1 * 100, 2),
            "true_negatives": int(tn),
            "false_positives": int(fp),
            "false_negatives": int(fn),
            "true_positives": int(tp),
        })

        detailed_results[f"prediction_{threshold:.2f}"] = predictions

    results_df = pd.DataFrame(results)

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    summary_path = REPORT_DIR / "threshold_comparison.csv"
    details_path = REPORT_DIR / "threshold_validation_predictions.csv"

    results_df.to_csv(summary_path, index=False)
    detailed_results.to_csv(details_path, index=False)

    print("\n========== THRESHOLD COMPARISON ==========\n")
    print(results_df.to_string(index=False))

    print("\n========== SAVED REPORTS ==========")
    print(summary_path)
    print(details_path)

    print("\nEvaluation completed.")
    print("No model files were modified.")


if __name__ == "__main__":
    main()


