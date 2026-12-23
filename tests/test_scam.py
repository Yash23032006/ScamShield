
import uuid
import pytest

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


@pytest.fixture
def authenticated_user():
    email = f"scamtest_{uuid.uuid4().hex[:10]}@example.com"
    password = "TestPassword@123"

    registration = client.post(
        "/api/auth/register",
        json={
            "full_name": "Scam Test User",
            "email": email,
            "password": password
        }
    )

    assert registration.status_code in [200, 201]

    login = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert login.status_code == 200

    token = login.json()["access_token"]

    return {
        "Authorization": f"Bearer {token}"
    }


def test_scam_detection(authenticated_user):
    response = client.post(
        "/api/scam/detect",
        headers=authenticated_user,
        json={
            "message": (
                "Your bank account will be blocked. "
                "Share your OTP immediately."
            )
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert "analysis" in data
    assert "saved_scan_id" in data
    assert data["saved_scan_id"] is not None


def test_empty_message_rejected(authenticated_user):
    response = client.post(
        "/api/scam/detect",
        headers=authenticated_user,
        json={"message": ""}
    )

    assert response.status_code == 422


def test_unauthorized_scam_detection():
    response = client.post(
        "/api/scam/detect",
        json={"message": "Synthetic test message"}
    )

    assert response.status_code in [401, 403]


def test_scan_saved_in_history(authenticated_user):
    scan_response = client.post(
        "/api/scam/detect",
        headers=authenticated_user,
        json={
            "message": "Your account is blocked. Send your OTP."
        }
    )

    assert scan_response.status_code == 200

    scan_id = scan_response.json()["saved_scan_id"]

    history_response = client.get(
        "/api/history/",
        headers=authenticated_user
    )

    assert history_response.status_code == 200

    scan_ids = [
        scan["id"] for scan in history_response.json()
    ]

    assert scan_id in scan_ids
