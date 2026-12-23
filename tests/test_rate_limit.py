from fastapi.testclient import TestClient

from main import app


def test_login_rate_limit():

    # Use a separate IP address for this test.
    client = TestClient(
        app,
        client=("198.51.100.10", 12345)
    )

    payload = {
        "email": "unknown_user@example.com",
        "password": "WrongPassword@123"
    }

    # First five attempts should reach the login endpoint.
    for attempt in range(5):
        response = client.post(
            "/api/auth/login",
            json=payload
        )

        assert response.status_code == 401, (
            f"Attempt {attempt + 1} returned "
            f"{response.status_code}, expected 401"
        )

    # Sixth attempt should be blocked.
    response = client.post(
        "/api/auth/login",
        json=payload
    )

    assert response.status_code == 429

    client.close()
import uuid


def test_registration_rate_limit():

    client = TestClient(
        app,
        client=("198.51.100.20", 12346)
    )

    email = f"ratelimit_{uuid.uuid4().hex}@example.com"

    payload = {
        "full_name": "Rate Limit Test",
        "email": email,
        "password": "TestPassword@123"
    }

    # First three attempts should reach registration.
    for attempt in range(3):
        response = client.post(
            "/api/auth/register",
            json=payload
        )

        assert response.status_code in (201, 409), (
            f"Attempt {attempt + 1} returned "
            f"{response.status_code}"
        )

    # Fourth attempt should be blocked.
    response = client.post(
        "/api/auth/register",
        json=payload
    )

    assert response.status_code == 429

    client.close()

# Each endpoint test uses a unique target IP so its counter is isolated.
import uuid
from pathlib import Path


def create_rate_limit_auth_headers(ip, port):
    """Create a user from a separate client IP and return its token."""
    auth_client = TestClient(
        app,
        client=(ip, port)
    )

    email = f"rate_limit_{uuid.uuid4().hex}@example.com"
    password = "TestPassword@123"

    registration = auth_client.post(
        "/api/auth/register",
        json={
            "full_name": "Rate Limit User",
            "email": email,
            "password": password
        }
    )
    assert registration.status_code == 201

    login = auth_client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password
        }
    )
    assert login.status_code == 200

    headers = {
        "Authorization": f"Bearer {login.json()['access_token']}"
    }

    auth_client.close()
    return headers


def test_text_scan_rate_limit():
    headers = create_rate_limit_auth_headers("198.51.100.31", 12351)
    client = TestClient(app, client=("203.0.113.31", 12351))

    payload = {
        "message": "Your bank account is blocked. Share your OTP immediately."
    }

    for attempt in range(10):
        response = client.post(
            "/api/scam/detect",
            json=payload,
            headers=headers
        )
        assert response.status_code == 200, (
            f"Text scan attempt {attempt + 1}: "
            f"expected 200, got {response.status_code}"
        )

    response = client.post(
        "/api/scam/detect",
        json=payload,
        headers=headers
    )
    assert response.status_code == 429

    client.close()


def test_url_scan_rate_limit():
    headers = create_rate_limit_auth_headers("198.51.100.32", 12352)
    client = TestClient(app, client=("203.0.113.32", 12352))

    payload = {"url": "https://www.wikipedia.org"}

    for attempt in range(10):
        response = client.post(
            "/api/url/analyze",
            json=payload,
            headers=headers
        )
        assert response.status_code == 200, (
            f"URL scan attempt {attempt + 1}: "
            f"expected 200, got {response.status_code}"
        )

    response = client.post(
        "/api/url/analyze",
        json=payload,
        headers=headers
    )
    assert response.status_code == 429

    client.close()


def test_social_scan_rate_limit():
    headers = create_rate_limit_auth_headers("198.51.100.33", 12353)
    client = TestClient(app, client=("203.0.113.33", 12353))

    payload = {
        "message": "Hello, how are you? Let's meet tomorrow."
    }

    for attempt in range(10):
        response = client.post(
            "/api/social/analyze",
            json=payload,
            headers=headers
        )
        assert response.status_code == 200, (
            f"Social scan attempt {attempt + 1}: "
            f"expected 200, got {response.status_code}"
        )

    response = client.post(
        "/api/social/analyze",
        json=payload,
        headers=headers
    )
    assert response.status_code == 429

    client.close()


def test_qr_scan_rate_limit():
    headers = create_rate_limit_auth_headers("198.51.100.34", 12354)
    client = TestClient(app, client=("203.0.113.34", 12354))

    image_path = Path("tests/qr_samples/test_url_qr.png")

    for attempt in range(5):
        with image_path.open("rb") as image:
            response = client.post(
                "/api/qr/analyze",
                files={
                    "file": (
                        "test_url_qr.png",
                        image,
                        "image/png"
                    )
                },
                headers=headers
            )

        assert response.status_code == 200, (
            f"QR scan attempt {attempt + 1}: "
            f"expected 200, got {response.status_code}"
        )

    with image_path.open("rb") as image:
        response = client.post(
            "/api/qr/analyze",
            files={
                "file": (
                    "test_url_qr.png",
                    image,
                    "image/png"
                )
            },
            headers=headers
        )

    assert response.status_code == 429

    client.close()


def test_combined_risk_rate_limit():
    headers = create_rate_limit_auth_headers("198.51.100.35", 12355)
    client = TestClient(app, client=("203.0.113.35", 12355))

    payload = {
        "social_result": {
            "risk_score": 60,
            "indicators": ["Suspicious request"]
        }
    }

    for attempt in range(10):
        response = client.post(
            "/api/risk/assess",
            json=payload,
            headers=headers
        )
        assert response.status_code == 200, (
            f"Combined risk attempt {attempt + 1}: "
            f"expected 200, got {response.status_code}"
        )

    response = client.post(
        "/api/risk/assess",
        json=payload,
        headers=headers
    )
    assert response.status_code == 429

    client.close()
