import csv
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from main import app
from backend.core import reviewer_auth
from backend.routes.auth import get_current_user
from backend.services import multilingual_review_service


REVIEWER_EMAIL = "reviewer@example.com"

CSV_COLUMNS = [
    "source_id",
    "message",
    "language",
    "source_label",
    "audit_action",
    "reviewer_label",
    "reviewer_status",
    "reviewer_notes",
    "reviewer_email",
    "reviewed_at",
]


@pytest.fixture
def review_client(tmp_path, monkeypatch):
    # Use a temporary CSV instead of the real review dataset.
    review_file = tmp_path / "test_multilingual_review.csv"

    records = [
        {
            "source_id": "TEST-001",
            "message": "Your bank account will be blocked. Verify now.",
            "language": "en",
            "source_label": "scam",
            "audit_action": "keep",
            "reviewer_label": "",
            "reviewer_status": "pending",
            "reviewer_notes": "",
            "reviewer_email": "",
            "reviewed_at": "",
        },
        {
            "source_id": "TEST-002",
            "message": "Thank you for using our service.",
            "language": "en",
            "source_label": "legitimate",
            "audit_action": "keep",
            "reviewer_label": "",
            "reviewer_status": "pending",
            "reviewer_notes": "",
            "reviewer_email": "",
            "reviewed_at": "",
        },
    ]

    with review_file.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(records)

    monkeypatch.setattr(
        multilingual_review_service,
        "REVIEW_FILE",
        review_file,
    )

    monkeypatch.setattr(
        reviewer_auth.settings,
        "REVIEWER_EMAILS",
        REVIEWER_EMAIL,
    )

    reviewer = SimpleNamespace(
        id=1,
        email=REVIEWER_EMAIL,
        is_active=True,
    )

    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        lambda: reviewer,
    )

    with TestClient(app) as client:
        yield client

    # Verify that the temporary file was used.
    assert review_file.exists()


def test_review_summary(review_client):
    response = review_client.get(
        "/api/multilingual-review/summary"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert data["pending"] == 2
    assert data["approved"] == 0
    assert data["rejected"] == 0
    assert data["languages"]["en"] == 2


def test_list_pending_messages(review_client):
    response = review_client.get(
        "/api/multilingual-review/messages"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert len(data["items"]) == 2
    assert data["items"][0]["source_id"] == "TEST-001"
    assert data["items"][0]["reviewer_status"] == "pending"

    # Reviewer identity must not be exposed in message responses.
    assert "reviewer_email" not in data["items"][0]


def test_message_filter_and_pagination(review_client):
    response = review_client.get(
        "/api/multilingual-review/messages",
        params={
            "status": "pending",
            "language": "en",
            "limit": 1,
            "offset": 1,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 2
    assert data["limit"] == 1
    assert data["offset"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["source_id"] == "TEST-002"


def test_approve_message(review_client):
    response = review_client.patch(
        "/api/multilingual-review/messages/TEST-001",
        json={
            "decision": "scam",
            "notes": "Contains an urgent account verification request.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["source_id"] == "TEST-001"
    assert data["reviewer_label"] == "scam"
    assert data["reviewer_status"] == "approved"
    assert data["reviewer_notes"] == (
        "Contains an urgent account verification request."
    )
    assert data["reviewed_at"]

    # Verify original source fields were preserved.
    records = multilingual_review_service._read_records()[0]
    record = next(
        row for row in records
        if row["source_id"] == "TEST-001"
    )

    assert record["message"] == (
        "Your bank account will be blocked. Verify now."
    )
    assert record["source_label"] == "scam"
    assert record["audit_action"] == "keep"
    assert record["reviewer_email"] == REVIEWER_EMAIL


def test_reject_message(review_client):
    response = review_client.patch(
        "/api/multilingual-review/messages/TEST-002",
        json={
            "decision": "rejected",
            "notes": "Insufficient context to retain this sample.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["reviewer_label"] == ""
    assert data["reviewer_status"] == "rejected"

    summary = review_client.get(
        "/api/multilingual-review/summary"
    ).json()

    assert summary["pending"] == 1
    assert summary["rejected"] == 1


def test_missing_source_id_returns_404(review_client):
    response = review_client.patch(
        "/api/multilingual-review/messages/UNKNOWN-ID",
        json={
            "decision": "scam",
            "notes": "Test missing source ID.",
        },
    )

    assert response.status_code == 404


def test_invalid_decision_returns_422(review_client):
    response = review_client.patch(
        "/api/multilingual-review/messages/TEST-001",
        json={
            "decision": "maybe",
            "notes": "Invalid decision test.",
        },
    )

    assert response.status_code == 422


def test_blank_notes_returns_422(review_client):
    response = review_client.patch(
        "/api/multilingual-review/messages/TEST-001",
        json={
            "decision": "scam",
            "notes": "   ",
        },
    )

    assert response.status_code == 422


def test_unauthorized_user_is_rejected(
    review_client,
    monkeypatch,
):
    ordinary_user = SimpleNamespace(
        id=2,
        email="ordinary@example.com",
        is_active=True,
    )

    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        lambda: ordinary_user,
    )

    response = review_client.get(
        "/api/multilingual-review/summary"
    )

    assert response.status_code == 403
    assert "not authorized" in response.json()["detail"].lower()


def test_invalid_pagination_returns_422(review_client):
    response = review_client.get(
        "/api/multilingual-review/messages",
        params={"limit": 500},
    )

    assert response.status_code == 422
