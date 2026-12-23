from pathlib import Path

import pandas as pd


DATASET_PATH = (
    Path(__file__).resolve().parents[1]
    / "datasets"
    / "multilingual_messages.csv"
)

REQUIRED_COLUMNS = [
    "message",
    "label",
    "language",
    "source",
    "source_id",
    "review_status",
]

VALID_LABELS = {"scam", "legitimate"}

VALID_LANGUAGES = {
    "english",
    "hindi",
    "marathi",
    "hinglish",
}

VALID_REVIEW_STATUSES = {
    "verified",
    "pending",
    "rejected",
}


def validate_dataset():
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH}"
        )

    df = pd.read_csv(DATASET_PATH)

    print("=" * 55)
    print("MULTILINGUAL DATASET VALIDATION")
    print("=" * 55)

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        print("FAIL: Missing columns:", missing_columns)
        return False

    df = df[REQUIRED_COLUMNS].copy()

    print("Total records:", len(df))

    if df.empty:
        print("WARNING: Dataset has no records yet.")
        print("Add reviewed examples before training.")
        return False

    for col in REQUIRED_COLUMNS:
        df[col] = df[col].fillna("").astype(str).str.strip()

    missing_values = (
        df[REQUIRED_COLUMNS] == ""
    ).sum()

    print("\nMissing or empty values:")
    print(missing_values.to_string())

    duplicates = df["message"].str.casefold().duplicated().sum()

    print("\nDuplicate messages:", duplicates)

    invalid_labels = (
        set(df["label"].str.lower()) - VALID_LABELS
    )

    invalid_languages = (
        set(df["language"].str.lower()) - VALID_LANGUAGES
    )

    invalid_statuses = (
        set(df["review_status"].str.lower())
        - VALID_REVIEW_STATUSES
    )

    print("\nInvalid labels:", invalid_labels)
    print("Invalid languages:", invalid_languages)
    print("Invalid review statuses:", invalid_statuses)

    print("\nLanguage distribution:")
    print(df["language"].str.lower().value_counts().to_string())

    print("\nLabel distribution:")
    print(df["label"].str.lower().value_counts().to_string())

    print("\nReview status distribution:")
    print(
        df["review_status"]
        .str.lower()
        .value_counts()
        .to_string()
    )

    has_empty = (df[REQUIRED_COLUMNS] == "").any().any()

    errors = (
        has_empty
        or duplicates > 0
        or bool(invalid_labels)
        or bool(invalid_languages)
        or bool(invalid_statuses)
    )

    print("\n" + "=" * 55)

    if errors:
        print("VALIDATION FAILED")
        return False

    verified_count = (
        df["review_status"].str.lower() == "verified"
    ).sum()

    print("Structural validation: PASSED")
    print("Verified records:", verified_count)
    print("Pending records:", len(df) - verified_count)
    print("Note: Structural validation does not verify label accuracy.")

    return True


if __name__ == "__main__":
    validate_dataset()
