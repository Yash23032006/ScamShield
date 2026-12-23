
import uuid

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def create_test_user():
    email = f"history_{uuid.uuid4().hex[:10]}@example.com"
    password = "TestPassword@123"

    register = client.post(
        "/api/auth/register",
        json={
            "full_name": "History Test User",
            "email": email,
            "password": password
        }
    )

    assert register.status_code in [200, 201]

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


def create_social_scan(headers, message=None):
    if message is None:
        message = (
            "URGENT! Share your OTP and PIN immediately "
            "to avoid bank account suspension."
        )

    response = client.post(
        "/api/social/analyze",
        json={"message": message},
        headers=headers
    )

    assert response.status_code == 200
    return response.json()

def test_history_returns_user_scans():
    headers = create_test_user()
    create_social_scan(headers)

    response = client.get(
        "/api/history/",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) >= 1
    assert response.json()[0]["input_type"] == "social"


def test_history_requires_authentication():
    response = client.get("/api/history/")

    assert response.status_code == 401


def test_history_limit_validation():
    headers = create_test_user()

    response = client.get(
        "/api/history/?limit=101",
        headers=headers
    )

    assert response.status_code == 422


def test_dashboard_statistics():
    headers = create_test_user()
    create_social_scan(headers)

    response = client.get(
        "/api/dashboard/stats",
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_scans"] >= 1
    assert "high_risk_scans" in data
    assert "medium_risk_scans" in data
    assert "low_risk_scans" in data

    assert "risk_distribution" in data

    distribution = data["risk_distribution"]

    assert "high" in distribution
    assert "medium" in distribution
    assert "low" in distribution


def test_dashboard_requires_authentication():
    response = client.get("/api/dashboard/stats")

    assert response.status_code == 401


def test_dashboard_recent_activity():
    headers = create_test_user()
    create_social_scan(headers)

    response = client.get(
        "/api/dashboard/recent?limit=5",
        headers=headers
    )

    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_dashboard_recent_limit_validation():
    headers = create_test_user()

    response = client.get(
        "/api/dashboard/recent?limit=51",
        headers=headers
    )

    assert response.status_code == 422


def test_users_only_see_their_own_history():
    user_one = create_test_user()
    user_two = create_test_user()

    message_one = "URGENT! Share your OTP immediately. USER_ONE_PRIVATE_TEST"
    message_two = "URGENT! Share your OTP immediately. USER_TWO_PRIVATE_TEST"

    create_social_scan(user_one, message_one)
    create_social_scan(user_two, message_two)

    history_one = client.get(
        "/api/history/",
        headers=user_one
    )

    history_two = client.get(
        "/api/history/",
        headers=user_two
    )

    assert history_one.status_code == 200
    assert history_two.status_code == 200

    user_one_contents = [
        item["input_content"] for item in history_one.json()
    ]

    user_two_contents = [
        item["input_content"] for item in history_two.json()
    ]

    assert "Social engineering scan" in user_one_contents
    assert message_one not in user_one_contents
    assert "Social engineering scan" in user_two_contents
    assert message_two not in user_two_contents

    assert message_two not in user_one_contents
    assert message_one not in user_two_contents

def test_dashboard_and_recent_activity_are_user_isolated():
    user_one = create_test_user()
    user_two = create_test_user()

    message_one = (
        "URGENT! Share your OTP immediately. "
        "DASHBOARD_USER_ONE_PRIVATE"
    )

    message_two = (
        "URGENT! Share your OTP immediately. "
        "DASHBOARD_USER_TWO_PRIVATE"
    )

    create_social_scan(user_one, message_one)
    create_social_scan(user_two, message_two)

    # Check dashboard statistics.
    stats_one = client.get(
        "/api/dashboard/stats",
        headers=user_one
    )

    stats_two = client.get(
        "/api/dashboard/stats",
        headers=user_two
    )

    assert stats_one.status_code == 200
    assert stats_two.status_code == 200

    assert stats_one.json()["total_scans"] == 1
    assert stats_two.json()["total_scans"] == 1

    # Check recent activity.
    recent_one = client.get(
        "/api/dashboard/recent",
        headers=user_one
    )

    recent_two = client.get(
        "/api/dashboard/recent",
        headers=user_two
    )

    assert recent_one.status_code == 200
    assert recent_two.status_code == 200

    contents_one = [
        item["input_content"] for item in recent_one.json()
    ]

    contents_two = [
        item["input_content"] for item in recent_two.json()
    ]

    assert "Social engineering scan" in contents_one
    assert message_one not in contents_one
    assert message_two not in contents_one

    assert "Social engineering scan" in contents_two
    assert message_two not in contents_two
    assert message_one not in contents_two
