
import uuid

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

email = f"url_test_{uuid.uuid4().hex[:10]}@example.com"
password = "TestPassword@123"

AUTH_HEADERS = None


def get_auth_headers():
    global AUTH_HEADERS

    if AUTH_HEADERS is not None:
        return AUTH_HEADERS

    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "URL Test User",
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


def test_suspicious_url_analysis():
    headers = get_auth_headers()

    response = client.post(
        "/api/url/analyze",
        json={"url": "http://secure-bank-verify.example.com/login"},
        headers=headers
    )

    assert response.status_code == 200
    data = response.json()
    assert "analysis" in data
    assert "saved_scan_id" in data
    assert data["analysis"]["risk_level"] in ["Low", "Medium", "High"]


def test_normal_url_analysis():
    headers = get_auth_headers()

    response = client.post(
        "/api/url/analyze",
        json={"url": "https://www.wikipedia.org"},
        headers=headers
    )

    assert response.status_code == 200
    data = response.json()
    assert "analysis" in data
    assert "risk_score" in data["analysis"]


def test_unauthorized_url_analysis():
    response = client.post(
        "/api/url/analyze",
        json={"url": "https://www.wikipedia.org"}
    )

    assert response.status_code == 401


def test_url_scan_saved_in_history():
    headers = get_auth_headers()

    response = client.post(
        "/api/url/analyze",
        json={"url": "http://secure-bank-verify.example.com/login"},
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["saved_scan_id"] is not None
def test_empty_url_rejected():
    headers = get_auth_headers()

    response = client.post(
        "/api/url/analyze",
        json={"url": ""},
        headers=headers
    )

    assert response.status_code == 422


def test_whitespace_only_url_rejected():
    headers = get_auth_headers()

    response = client.post(
        "/api/url/analyze",
        json={"url": "     "},
        headers=headers
    )

    assert response.status_code == 422

   


def test_url_history_does_not_store_sensitive_url_data():
    headers = get_auth_headers()

    sensitive_url = (
        "https://example.com/login"
        "?email=private@example.com"
        "&token=secret-token-123"
        "#session-secret"
    )

    response = client.post(
        "/api/url/analyze",
        json={"url": sensitive_url},
        headers=headers
    )

    assert response.status_code == 200

    saved_id = response.json()["saved_scan_id"]

    history_response = client.get(
        "/api/history/",
        headers=headers
    )

    assert history_response.status_code == 200

    scans = history_response.json()

    saved_scan = next(
        (scan for scan in scans if scan["id"] == saved_id),
        None
    )

    assert saved_scan is not None
    assert saved_scan["input_content"] == "URL scan: example.com"

    assert "private@example.com" not in saved_scan["input_content"]
    assert "secret-token-123" not in saved_scan["input_content"]
    assert "session-secret" not in saved_scan["input_content"]
    assert "/login" not in saved_scan["input_content"]
