
import uuid

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

email = f"social_test_{uuid.uuid4().hex[:10]}@example.com"
password = "TestPassword@123"

AUTH_HEADERS = None


def get_auth_headers():
    global AUTH_HEADERS

    if AUTH_HEADERS is not None:
        return AUTH_HEADERS

    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Social Test User",
            "email": email,
            "password": password
        }
    )

    assert register_response.status_code in [200, 201]

    login_response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    AUTH_HEADERS = {
        "Authorization": f"Bearer {token}"
    }

    return AUTH_HEADERS


def test_suspicious_social_message():
    headers = get_auth_headers()

    response = client.post(
        "/api/social/analyze",
        json={
            "message": (
                "URGENT! Your bank account will be blocked. "
                "Share your OTP and PIN immediately to avoid suspension."
            )
        },
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert "analysis" in data
    assert "saved_scan_id" in data

    analysis = data["analysis"]

    assert analysis["risk_level"] in ["Low", "Medium", "High"]
    assert analysis["risk_score"] >= 0
    assert analysis["risk_score"] <= 100
    assert len(analysis["indicators"]) > 0


def test_normal_social_message():
    headers = get_auth_headers()

    response = client.post(
        "/api/social/analyze",
        json={
            "message": "Hello, how are you? Let's meet tomorrow."
        },
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert "analysis" in data
    assert data["analysis"]["risk_level"] in ["Low", "Medium", "High"]


def test_unauthorized_social_analysis():
    response = client.post(
        "/api/social/analyze",
        json={
            "message": "Please share your OTP immediately."
        }
    )

    assert response.status_code == 401


def test_empty_social_message_rejected():
    headers = get_auth_headers()

    response = client.post(
        "/api/social/analyze",
        json={
            "message": ""
        },
        headers=headers
    )

    assert response.status_code == 422


def test_social_scan_saved_in_history():
    headers = get_auth_headers()

    response = client.post(
        "/api/social/analyze",
        json={
            "message": (
                "Congratulations! You won a prize. "
                "Pay a processing fee immediately to claim it."
            )
        },
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["saved_scan_id"] is not None
def test_whitespace_only_social_message_rejected():
    headers = get_auth_headers()

    response = client.post(
        "/api/social/analyze",
        json={"message": "       "},
        headers=headers
    )

    assert response.status_code == 422