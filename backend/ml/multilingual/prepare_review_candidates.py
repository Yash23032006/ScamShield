from pathlib import Path

import pandas as pd


BASE = Path(__file__).resolve().parents[1]

SOURCE = BASE / "datasets" / "raw" / "synthetic_audited.csv"
OUTPUT = BASE / "datasets" / "multilingual_review_candidates.csv"


def main():
    df = pd.read_csv(SOURCE)

    candidates = df[
        df["audit_action"].isin(["keep", "flip"])
    ].copy()

    candidates["source"] = (
        "indian-scam-sms-synthetic-audited"
    )

    candidates["source_id"] = candidates["row_id"].astype(str)

    candidates["human_review_status"] = "pending"
    candidates["reviewer_label"] = ""
    candidates["reviewer_notes"] = ""
    candidates["dataset_split"] = "unassigned"

    columns = [
        "text",
        "label",
        "original_label",
        "language",
        "scam_type",
        "source",
        "source_id",
        "generator",
        "topic",
        "audit_action",
        "human_review_status",
        "reviewer_label",
        "reviewer_notes",
        "dataset_split",
    ]

    candidates = candidates[columns]

    candidates.to_csv(OUTPUT, index=False)

    print("Review candidate file created.")
    print("File:", OUTPUT)
    print("Total candidates:", len(candidates))

    print("\nLanguage distribution:")
    print(candidates["language"].value_counts().to_string())

    print("\nLabel distribution:")
    print(
        pd.crosstab(
            candidates["language"],
            candidates["label"]
        ).to_string()
    )

    print("\nHuman review status:")
    print(candidates["human_review_status"].value_counts())

    print("\nDataset split:")
    print(candidates["dataset_split"].value_counts())


if __name__ == "__main__":
    main()
