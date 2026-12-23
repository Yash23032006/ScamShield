from pathlib import Path

import pandas as pd


BASE = Path(__file__).resolve().parents[1]

SOURCE = BASE / "datasets" / "multilingual_review_candidates.csv"
OUTPUT = BASE / "datasets" / "multilingual_human_review.csv"


def main():
    df = pd.read_csv(SOURCE, dtype=str, keep_default_na=False)

    report = pd.DataFrame({
        "source_id": df["source_id"],
        "message": df["text"],
        "language": df["language"],
        "source_label": df["label"].replace({
            "safe": "legitimate"
        }),
        "audit_action": df["audit_action"],
        "reviewer_label": "",
        "reviewer_status": "pending",
        "reviewer_notes": "",
    })

    report.to_csv(OUTPUT, index=False)

    print("Human review report created.")
    print("Location:", OUTPUT)
    print("Total messages:", len(report))

    print("\nLanguage distribution:")
    print(report["language"].value_counts().to_string())

    print("\nReview status:")
    print(report["reviewer_status"].value_counts().to_string())


if __name__ == "__main__":
    main()
