from pathlib import Path

import pandas as pd


BASE = Path(__file__).resolve().parents[1]

CANDIDATES = BASE / "datasets" / "multilingual_review_candidates.csv"
REPORT = BASE / "datasets" / "multilingual_human_review.csv"

VALID_LABELS = {"scam", "legitimate"}
VALID_STATUSES = {"pending", "approved", "rejected"}


def main():
    candidates = pd.read_csv(
        CANDIDATES, dtype=str, keep_default_na=False
    )

    reviews = pd.read_csv(
        REPORT, dtype=str, keep_default_na=False
    )

    required = {
        "source_id",
        "reviewer_label",
        "reviewer_status",
        "reviewer_notes",
    }

    missing = required - set(reviews.columns)

    if missing:
        raise ValueError(f"Missing review columns: {missing}")

    if candidates["source_id"].duplicated().any():
        raise ValueError("Duplicate candidate IDs found.")

    if reviews["source_id"].duplicated().any():
        raise ValueError("Duplicate review IDs found.")

    candidate_ids = set(candidates["source_id"])
    review_ids = set(reviews["source_id"])

    if candidate_ids != review_ids:
        raise ValueError(
            "Candidate and review source IDs do not match."
        )

    # Remove old review fields before importing the latest report.
    candidates = candidates.drop(
        columns=[
            "reviewer_label",
            "reviewer_notes",
            "human_review_status",
            "dataset_split",
        ],
        errors="ignore",
    )

    merged = candidates.merge(
        reviews[
            [
                "source_id",
                "reviewer_label",
                "reviewer_status",
                "reviewer_notes",
            ]
        ],
        on="source_id",
        how="left",
        validate="one_to_one",
    )

    for index, row in merged.iterrows():
        status = row["reviewer_status"].strip().lower()
        label = row["reviewer_label"].strip().lower()
        notes = row["reviewer_notes"].strip()

        if status not in VALID_STATUSES:
            raise ValueError(
                f"Invalid status at row {index}: {status}"
            )

        if status == "approved":
            if label not in VALID_LABELS:
                raise ValueError(
                    f"Approved row {index} needs a valid label."
                )

            if not notes:
                raise ValueError(
                    f"Approved row {index} needs reviewer notes."
                )

        elif label:
            raise ValueError(
                f"Unapproved row {index} cannot have a label."
            )

        if status == "rejected" and not notes:
            raise ValueError(
                f"Rejected row {index} needs reviewer notes."
            )

    merged["reviewer_label"] = (
        merged["reviewer_label"].str.lower().str.strip()
    )

    merged["human_review_status"] = (
        merged["reviewer_status"].str.lower().str.strip()
    )

    merged["reviewer_notes"] = (
        merged["reviewer_notes"].str.strip()
    )

    merged["dataset_split"] = "unassigned"

    merged = merged.drop(columns=["reviewer_status"])

    merged.to_csv(CANDIDATES, index=False)

    print("=" * 50)
    print("HUMAN REVIEW IMPORT COMPLETED")
    print("=" * 50)

    print("Total records:", len(merged))

    print("\nReview status:")
    print(
        merged["human_review_status"]
        .value_counts()
        .to_string()
    )

    print("\nApproved labels:")
    print(
        merged.loc[
            merged["human_review_status"] == "approved",
            "reviewer_label",
        ].value_counts().to_string()
    )

    print("\nAll records remain unassigned to dataset splits.")


if __name__ == "__main__":
    main()
