from pathlib import Path

import pandas as pd


BASE = Path(__file__).resolve().parents[1]

INPUT = BASE / "datasets" / "multilingual_review_candidates.csv"
OUTPUT = BASE / "datasets" / "multilingual_messages.csv"

VALID_LABELS = {"scam", "legitimate"}

VALID_LANGUAGES = {
    "en", "hi", "hinglish", "mr_en",
    "bn_en", "ta_en", "te_en"
}

VALID_SPLITS = {"train", "validation", "test"}

VALID_STATUSES = {"pending", "approved", "rejected"}


def validate_reviews():
    df = pd.read_csv(INPUT, dtype=str, keep_default_na=False)

    required = {
        "text", "label", "language", "source", "source_id",
        "human_review_status", "reviewer_label",
        "reviewer_notes", "dataset_split"
    }

    errors = []

    missing_columns = required - set(df.columns)

    if missing_columns:
        raise ValueError(f"Missing columns: {missing_columns}")

    for col in required:
        df[col] = df[col].str.strip()

    # Required source information
    for col in ["text", "source", "source_id"]:
        if (df[col] == "").any():
            errors.append(f"Empty values found in {col}")

    # Duplicate messages and source IDs
    if df["text"].str.casefold().duplicated().any():
        errors.append("Duplicate messages found")

    if df["source_id"].duplicated().any():
        errors.append("Duplicate source IDs found")

    # Source dataset labels
    invalid_source_labels = set(df["label"]) - {"scam", "safe"}

    if invalid_source_labels:
        errors.append(
            f"Invalid source labels: {invalid_source_labels}"
        )

    # Language validation
    invalid_languages = set(df["language"]) - VALID_LANGUAGES

    if invalid_languages:
        errors.append(
            f"Invalid languages: {invalid_languages}"
        )

    # Review validation
    for index, row in df.iterrows():
        status = row["human_review_status"].lower()
        label = row["reviewer_label"].lower()
        split = row["dataset_split"].lower()

        if status not in VALID_STATUSES:
            errors.append(f"Row {index}: invalid review status")
            continue

        if status == "approved":
            if label not in VALID_LABELS:
                errors.append(
                    f"Row {index}: invalid reviewer label"
                )

            if split not in VALID_SPLITS:
                errors.append(
                    f"Row {index}: invalid dataset split"
                )

            if not row["reviewer_notes"]:
                errors.append(
                    f"Row {index}: reviewer notes are required"
                )

        else:
            if label or split != "unassigned":
                errors.append(
                    f"Row {index}: unapproved record has label or split"
                )

    # Leakage check: a source ID must not occur in multiple splits.
    approved = df[
        df["human_review_status"].str.lower() == "approved"
    ]

    source_split_counts = approved.groupby(
        "source_id"
    )["dataset_split"].nunique()

    if (source_split_counts > 1).any():
        errors.append("Source leakage detected between splits")

    print("=" * 55)
    print("MULTILINGUAL REVIEW VALIDATION")
    print("=" * 55)

    print("Total records:", len(df))
    print("\nReview status:")
    print(df["human_review_status"].value_counts().to_string())

    print("\nLanguage distribution:")
    print(df["language"].value_counts().to_string())

    if errors:
        print("\nVALIDATION FAILED")

        for error in errors[:30]:
            print("-", error)

        return False

    print("\nVALIDATION PASSED")

    if approved.empty:
        print("No approved records available for training.")
        return True

    approved = approved.copy()
    approved["label"] = approved["reviewer_label"].str.lower()
    approved = approved.rename(columns={"text": "message"})

    approved.to_csv(OUTPUT, index=False)

    print("\nApproved records exported:", len(approved))
    print("Output:", OUTPUT)

    return True


if __name__ == "__main__":
    validate_reviews()
