
import joblib
import pandas as pd

from collections import Counter
from pathlib import Path
from datasets import load_dataset

from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score
)


# --------------------------------------------------
# PROJECT PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parents[2]

DATASET_ID = "rasheq/scam-shield-sms"

MODEL_DIR = BASE_DIR / "backend/ml/saved_models"

BASELINE_MODEL_PATH = (
    MODEL_DIR / "scam_detection_model.joblib"
)

CANDIDATE_MODEL_PATH = (
    MODEL_DIR / "scam_detection_model_no_stopwords.joblib"
)

MODEL_DIR.mkdir(parents=True, exist_ok=True)

LABEL_ORDER = ["legitimate", "scam"]

LABEL_MAPPING = {
    "safe": "legitimate",
    "scam": "scam"
}


# --------------------------------------------------
# DATASET PREPARATION
# --------------------------------------------------

def prepare_split(dataset_split, split_name):
    """
    Convert the original three-class dataset into
    the existing binary classification format.

    scam -> scam
    safe -> legitimate
    spam -> excluded
    """

    df = dataset_split.to_pandas()

    required_columns = {"text", "label"}

    if not required_columns.issubset(df.columns):
        raise ValueError(
            f"{split_name} is missing required columns."
        )

    df = df.dropna(subset=["text", "label"]).copy()

    df["text"] = df["text"].astype(str).str.strip()
    df["label"] = (
        df["label"].astype(str).str.strip().str.lower()
    )

    df = df[df["text"] != ""]

    original_counts = Counter(df["label"])

    print(f"\n{split_name.upper()} original labels:")
    print(dict(original_counts))

    # Keep only scam and safe.
    df = df[df["label"].isin(LABEL_MAPPING)].copy()

    df["label"] = df["label"].map(LABEL_MAPPING)

    if df["label"].nunique() != 2:
        raise ValueError(
            f"{split_name} must contain both binary classes."
        )

    print(f"{split_name} usable records: {len(df)}")
    print("Binary labels:", dict(Counter(df["label"])))

    return df.reset_index(drop=True)


# --------------------------------------------------
# EVALUATION
# --------------------------------------------------

def evaluate_model(model, X, y, model_name, split_name):
    predictions = model.predict(X)

    accuracy = accuracy_score(y, predictions)

    precision = precision_score(
        y,
        predictions,
        pos_label="scam",
        zero_division=0
    )

    recall = recall_score(
        y,
        predictions,
        pos_label="scam",
        zero_division=0
    )

    f1 = f1_score(
        y,
        predictions,
        pos_label="scam",
        zero_division=0
    )

    print("\n" + "=" * 60)
    print(f"{model_name} - {split_name} evaluation")
    print("=" * 60)

    print(f"Accuracy:  {accuracy * 100:.2f}%")
    print(f"Precision: {precision * 100:.2f}%")
    print(f"Recall:    {recall * 100:.2f}%")
    print(f"F1-score:  {f1 * 100:.2f}%")

    print("\nClassification Report:")

    print(
        classification_report(
            y,
            predictions,
            labels=LABEL_ORDER,
            zero_division=0
        )
    )

    print("Confusion Matrix:")
    print(
        confusion_matrix(
            y,
            predictions,
            labels=LABEL_ORDER
        )
    )

    return {
        "accuracy": accuracy,
        "precision": precision,
        "recall": recall,
        "f1_score": f1
    }


# --------------------------------------------------
# MAIN TRAINING PROCESS
# --------------------------------------------------

def main():

    print("\nLoading Hugging Face dataset...")
    print("Dataset:", DATASET_ID)

    dataset = load_dataset(DATASET_ID)

    required_splits = {"train", "validation", "test"}

    if not required_splits.issubset(dataset.keys()):
        raise ValueError(
            "Dataset must contain train, validation and test splits."
        )

    train_df = prepare_split(dataset["train"], "train")

    validation_df = prepare_split(
        dataset["validation"],
        "validation"
    )

    test_df = prepare_split(dataset["test"], "test")

    X_train = train_df["text"]
    y_train = train_df["label"]

    X_validation = validation_df["text"]
    y_validation = validation_df["label"]

    X_test = test_df["text"]
    y_test = test_df["label"]

    print("\nDataset preparation completed.")

    print("Training records:", len(train_df))
    print("Validation records:", len(validation_df))
    print("Testing records:", len(test_df))

    # ----------------------------------------------
    # EXISTING BASELINE EVALUATION
    # ----------------------------------------------

    print("\nLoading existing baseline model...")

    if not BASELINE_MODEL_PATH.exists():
        raise FileNotFoundError(
            "Existing model not found. "
            "Cannot perform baseline comparison."
        )

    baseline_model = joblib.load(BASELINE_MODEL_PATH)

    baseline_metrics = evaluate_model(
        baseline_model,
        X_test,
        y_test,
        "Existing baseline model",
        "Official test set"
    )

    # ----------------------------------------------
    # BUILD NEW MODEL
    # ----------------------------------------------

    model = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                ngram_range=(1, 2),
                stop_words=None
            )
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=1000,
                class_weight="balanced",
                random_state=42
            )
        )
    ])

    # ----------------------------------------------
    # TRAIN
    # ----------------------------------------------

    print("\nTraining candidate model...")

    model.fit(X_train, y_train)

    print("\nCandidate training completed.")

    # ----------------------------------------------
    # VALIDATION
    # ----------------------------------------------

    validation_metrics = evaluate_model(
        model,
        X_validation,
        y_validation,
        "New candidate model",
        "Validation set"
    )

    # ----------------------------------------------
    # FINAL TEST
    # ----------------------------------------------

    candidate_metrics = evaluate_model(
        model,
        X_test,
        y_test,
        "New candidate model",
        "Official test set"
    )

    # ----------------------------------------------
    # COMPARISON
    # ----------------------------------------------

    print("\n" + "=" * 60)
    print("BASELINE VS CANDIDATE")
    print("=" * 60)

    comparison = pd.DataFrame(
        {
            "Baseline": baseline_metrics,
            "Candidate": candidate_metrics
        }
    )

    print(comparison.round(4))

    # ----------------------------------------------
    # SAVE CANDIDATE ONLY
    # ----------------------------------------------

    joblib.dump(model, CANDIDATE_MODEL_PATH)

    print("\nNo-stopwords experimental model saved successfully.")

    print("Location:", CANDIDATE_MODEL_PATH)

    print(
        "\nIMPORTANT: The active application model "
        "has NOT been replaced."
    )


if __name__ == "__main__":
    main()
