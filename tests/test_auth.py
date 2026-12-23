
import uuid

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

email = f"test_{uuid.uuid4().hex[:10]}@example.com"
password = "TestPassword@123"


def test_user_registration():
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": email,
            "password": password
        }
    )

    assert response.status_code in [200, 201]


def test_duplicate_registration():
    response = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test User",
            "email": email,
            "password": password
        }
    )

    assert response.status_code == 409


def test_successful_login():
    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


def test_wrong_password():
    response = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": "WrongPassword@123"
        }
    )

    assert response.status_code == 401


def test_protected_profile():
    login = client.post(
        "/api/auth/login",
        json={
            "email": email,
            "password": password
        }
    )

    token = login.json()["access_token"]

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200


def test_invalid_token():
    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": "Bearer invalid_token"
        }
    )

    assert response.status_code == 401
