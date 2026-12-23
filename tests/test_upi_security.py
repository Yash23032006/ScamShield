import pytest

from backend.services.qr_analyzer import analyze_upi_payment


def test_valid_upi_payment():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&pn=TestMerchant&am=100&cu=INR"
    )

    assert result["risk_score"] == 0
    assert result["risk_level"] == "Low"


def test_malformed_upi_id():
    result = analyze_upi_payment(
        "upi://pay?pa=invalidupi&pn=TestMerchant&am=100&cu=INR"
    )

    assert result["risk_score"] == 50
    assert any("malformed payee ID" in item for item in result["indicators"])


@pytest.mark.parametrize("amount", ["0", "-100", "abc", "10.999"])
def test_invalid_payment_amount(amount):
    result = analyze_upi_payment(
        f"upi://pay?pa=testmerchant@upi&pn=TestMerchant&am={amount}&cu=INR"
    )

    assert result["risk_score"] == 50
    assert any("invalid amount" in item for item in result["indicators"])


def test_duplicate_payee_parameter():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&pa=anothermerchant@upi"
        "&pn=TestMerchant&am=100&cu=INR"
    )

    assert result["risk_score"] == 50
    assert any("duplicate parameters" in item for item in result["indicators"])


def test_unsupported_currency():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&pn=TestMerchant&am=100&cu=USD"
    )

    assert result["risk_score"] == 50
    assert any("unsupported currency" in item for item in result["indicators"])


def test_missing_merchant_name():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&am=100&cu=INR"
    )

    assert result["risk_score"] == 0
    assert any("display name is missing" in item for item in result["indicators"])


def test_invalid_uri_scheme():
    result = analyze_upi_payment(
        "https://example.com/payment"
    )

    assert result["risk_score"] == 50
    assert result["risk_level"] == "Medium"
