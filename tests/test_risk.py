
import uuid
import pytest

from fastapi.testclient import TestClient
from main import app
from backend.services.risk_engine import calculate_unified_risk

client = TestClient(app)


def create_test_user():
    email = f"risk_{uuid.uuid4().hex[:10]}@example.com"
    password = "TestPassword@123"

    register = client.post(
        "/api/auth/register",
        json={
            "full_name": "Risk Test User",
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


def test_high_risk_assessment():
    headers = create_test_user()

    response = client.post(
        "/api/risk/assess",
        json={
            "url_result": {
                "risk_score": 70,
                "indicators": ["Suspicious URL"]
            },
            "social_result": {
                "risk_score": 80,
                "indicators": ["OTP request detected"]
            }
        },
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["risk_score"] == 80
    assert data["risk_level"] == "High"
    assert "url" in data["modules_analyzed"]
    assert "social_engineering" in data["modules_analyzed"]
    assert data["saved_scan_id"] > 0


def test_medium_risk_assessment():
    headers = create_test_user()

    response = client.post(
        "/api/risk/assess",
        json={
            "url_result": {"risk_score": 45}
        },
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["risk_score"] == 45
    assert response.json()["risk_level"] == "Medium"


def test_low_risk_assessment():
    headers = create_test_user()

    response = client.post(
        "/api/risk/assess",
        json={
            "text_result": {"risk_score": 10},
            "url_result": {"risk_score": 20}
        },
        headers=headers
    )

    assert response.status_code == 200
    assert response.json()["risk_score"] == 20
    assert response.json()["risk_level"] == "Low"


def test_highest_score_is_used_not_sum():
    result = calculate_unified_risk(
        text_result={"risk_score": 30},
        url_result={"risk_score": 40},
        social_result={"risk_score": 50}
    )

    assert result["risk_score"] == 50
    assert result["risk_level"] == "Medium"


def test_invalid_score_rejected():
    headers = create_test_user()

    response = client.post(
        "/api/risk/assess",
        json={
            "text_result": {"risk_score": 150}
        },
        headers=headers
    )

    assert response.status_code == 400


def test_no_valid_results_rejected():
    headers = create_test_user()

    response = client.post(
        "/api/risk/assess",
        json={},
        headers=headers
    )

    assert response.status_code == 400


def test_risk_response_contains_recommendation():
    headers = create_test_user()

    response = client.post(
        "/api/risk/assess",
        json={
            "social_result": {"risk_score": 85}
        },
        headers=headers
    )

    assert response.status_code == 200

    data = response.json()

    assert data["recommendation"]
    assert data["disclaimer"]


def test_risk_assessment_requires_authentication():
    response = client.post(
        "/api/risk/assess",
        json={
            "text_result": {"risk_score": 50}
        }
    )

    assert response.status_code == 401


def test_combined_assessment_saved_in_history():
    headers = create_test_user()

    response = client.post(
        "/api/risk/assess",
        json={
            "url_result": {"risk_score": 75},
            "social_result": {"risk_score": 80}
        },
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
    assert saved_scan["input_type"] == "combined"
    assert saved_scan["risk_score"] == 80


def test_boolean_risk_score_rejected():
    with pytest.raises(ValueError):
        calculate_unified_risk(
            text_result={"risk_score": True}
        )


def test_negative_risk_score_rejected():
    with pytest.raises(ValueError):
        calculate_unified_risk(
            text_result={"risk_score": -10}
        )


def test_duplicate_indicators_are_removed():
    result = calculate_unified_risk(
        text_result={
            "risk_score": 50,
            "indicators": ["OTP request detected"]
        },
        social_result={
            "risk_score": 60,
            "indicators": ["OTP request detected"]
        }
    )

    descriptions = [
        item["description"] for item in result["indicators"]
    ]

    assert descriptions.count("OTP request detected") == 1


def test_float_risk_score_supported():
    result = calculate_unified_risk(
        text_result={"risk_score": 45.5}
    )

    assert result["risk_score"] == 46
    assert result["risk_level"] == "Medium"


def test_all_four_modules_supported():
    result = calculate_unified_risk(
        text_result={"risk_score": 10},
        url_result={"risk_score": 20},
        qr_result={"risk_score": 30},
        social_result={"risk_score": 40}
    )

    assert result["risk_score"] == 40
    assert len(result["modules_analyzed"]) == 4
def test_invalid_indicators_rejected():
    with pytest.raises(ValueError):
        calculate_unified_risk(
            text_result={
                "risk_score": 80,
                "indicators": "Suspicious payment"
            }
        )

def test_missing_risk_score_rejected():
    with pytest.raises(ValueError):
        calculate_unified_risk(
            text_result={"prediction": "scam"}
        )


def test_missing_risk_score_rejected_even_with_another_valid_module():
    with pytest.raises(ValueError):
        calculate_unified_risk(
            text_result={"prediction": "scam"},
            url_result={"risk_score": 70}
        )


def test_modules_analyzed_contains_only_validated_modules():
    result = calculate_unified_risk(
        text_result={"risk_score": 40},
        url_result={"risk_score": 70}
    )

    assert result["modules_analyzed"] == ["text", "url"]


def test_empty_indicators_are_supported():
    result = calculate_unified_risk(
        text_result={
            "risk_score": 10,
            "indicators": []
        }
    )

    assert result["indicators"] == []


def test_invalid_indicator_dictionary_rejected():
    with pytest.raises(ValueError):
        calculate_unified_risk(
            text_result={
                "risk_score": 80,
                "indicators": [{"unexpected": "value"}]
            }
        )



def test_combined_history_does_not_store_sensitive_data():
    headers = create_test_user()

    sensitive_data = {
        "text_result": {
            "risk_score": 75,
            "message": "OTP secret-otp-123"
        },
        "url_result": {
            "risk_score": 80,
            "url": "https://example.com/?token=secret-token-456"
        },
        "qr_result": {
            "risk_score": 65,
            "decoded_content": "upi://pay?pa=private@upi"
        },
        "social_result": {
            "risk_score": 70,
            "message": "Phone number 9876543210"
        }
    }

    response = client.post(
        "/api/risk/assess",
        json=sensitive_data,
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
    assert saved_scan["input_type"] == "combined"

    stored_content = saved_scan["input_content"]

    assert stored_content == (
        "Combined risk assessment: TEXT, URL, QR, SOCIAL"
    )

    sensitive_values = [
        "secret-otp-123",
        "secret-token-456",
        "private@upi",
        "9876543210",
        "example.com",
        "OTP"
    ]

    for value in sensitive_values:
        assert value not in stored_content
