import csv
import os
import tempfile

from datetime import datetime, timezone
from pathlib import Path
from threading import RLock


DATASET_DIR = (
    Path(__file__).resolve().parents[1]
    / "ml"
    / "datasets"
)

REVIEW_FILE = DATASET_DIR / "multilingual_human_review.csv"

REQUIRED_COLUMNS = {
    "source_id",
    "message",
    "language",
    "source_label",
    "audit_action",
    "reviewer_label",
    "reviewer_status",
    "reviewer_notes",
}

EXTRA_COLUMNS = {
    "reviewer_email",
    "reviewed_at",
}

VALID_DECISIONS = {"scam", "legitimate", "rejected"}

_file_lock = RLock()


def _read_records():
    if not REVIEW_FILE.is_file():
        raise RuntimeError("Multilingual review dataset was not found.")

    with REVIEW_FILE.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise RuntimeError("Review dataset has no header.")

        missing = REQUIRED_COLUMNS - set(reader.fieldnames)

        if missing:
            raise RuntimeError(
                f"Review dataset is missing columns: {sorted(missing)}"
            )

        fieldnames = list(reader.fieldnames)

        for column in EXTRA_COLUMNS:
            if column not in fieldnames:
                fieldnames.append(column)

        records = list(reader)

    source_ids = [row["source_id"].strip() for row in records]

    if any(not source_id for source_id in source_ids):
        raise RuntimeError("Review dataset contains an empty source ID.")

    if len(source_ids) != len(set(source_ids)):
        raise RuntimeError("Review dataset contains duplicate source IDs.")

    for row in records:
        if row["reviewer_status"] not in {
            "pending",
            "approved",
            "rejected",
        }:
            raise RuntimeError(
                f"Invalid review status for source ID {row['source_id']}."
            )

    return records, fieldnames


def _write_records(records, fieldnames):
    """Atomically replace the report after writing the complete CSV."""
    temporary_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=REVIEW_FILE.parent,
            suffix=".tmp",
            delete=False,
        ) as temporary_file:
            temporary_path = Path(temporary_file.name)

            writer = csv.DictWriter(
                temporary_file,
                fieldnames=fieldnames,
                extrasaction="ignore",
            )

            writer.writeheader()
            writer.writerows(records)

            temporary_file.flush()
            os.fsync(temporary_file.fileno())

        os.replace(temporary_path, REVIEW_FILE)
        temporary_path = None

    finally:
        if temporary_path and temporary_path.exists():
            temporary_path.unlink()


def get_review_summary():
    with _file_lock:
        records, _ = _read_records()

    summary = {
        "total": len(records),
        "pending": 0,
        "approved": 0,
        "rejected": 0,
        "languages": {},
    }

    for row in records:
        status = row["reviewer_status"]
        language = row["language"]

        summary[status] += 1
        summary["languages"][language] = (
            summary["languages"].get(language, 0) + 1
        )

    return summary


def get_review_messages(
    status="pending",
    language=None,
    limit=20,
    offset=0,
):
    with _file_lock:
        records, _ = _read_records()

    if status != "all":
        records = [
            row for row in records
            if row["reviewer_status"] == status
        ]

    if language:
        records = [
            row for row in records
            if row["language"] == language
        ]

    total = len(records)
    page = records[offset:offset + limit]

    # Do not expose reviewer identity metadata in the message list.
    public_fields = [
        "source_id",
        "message",
        "language",
        "source_label",
        "audit_action",
        "reviewer_label",
        "reviewer_status",
        "reviewer_notes",
    ]

    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "items": [
            {key: row.get(key, "") for key in public_fields}
            for row in page
        ],
    }


def save_human_review(
    source_id,
    decision,
    notes,
    reviewer_email,
):
    source_id = source_id.strip()
    decision = decision.strip().lower()
    notes = notes.strip()
    reviewer_email = reviewer_email.strip().lower()

    if not source_id:
        raise ValueError("Source ID is required.")

    if decision not in VALID_DECISIONS:
        raise ValueError("Invalid review decision.")

    if not notes:
        raise ValueError("Reviewer notes are required.")

    if len(notes) > 2000:
        raise ValueError("Reviewer notes cannot exceed 2000 characters.")

    if not reviewer_email:
        raise ValueError("Reviewer identity is required.")

    with _file_lock:
        records, fieldnames = _read_records()

        selected_record = next(
            (
                row for row in records
                if row["source_id"].strip() == source_id
            ),
            None,
        )

        if selected_record is None:
            raise KeyError("Review record was not found.")

        if decision == "rejected":
            selected_record["reviewer_label"] = ""
            selected_record["reviewer_status"] = "rejected"
        else:
            selected_record["reviewer_label"] = decision
            selected_record["reviewer_status"] = "approved"

        selected_record["reviewer_notes"] = notes
        selected_record["reviewer_email"] = reviewer_email
        selected_record["reviewed_at"] = (
            datetime.now(timezone.utc).isoformat()
        )

        _write_records(records, fieldnames)

        return {
            "source_id": source_id,
            "reviewer_label": selected_record["reviewer_label"],
            "reviewer_status": selected_record["reviewer_status"],
            "reviewer_notes": selected_record["reviewer_notes"],
            "reviewed_at": selected_record["reviewed_at"],
        }
