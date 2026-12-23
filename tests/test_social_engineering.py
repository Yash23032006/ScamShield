import pytest

from backend.services.social_engineering import analyze_social_engineering


@pytest.mark.parametrize(
    "message, expected_technique",
    [
        (
            "A bank representative will help reverse your failed UPI payment. "
            "Share your screen and open your banking app.",
            "screen_sharing_pressure"
        ),
        (
            "Your QR code cashback is ready. Scan this code and enter your UPI PIN to receive Rs 750.",
            "qr_payment_misuse"
        ),
        (
            "Your FASTag balance has been credited incorrectly. "
            "Scan the attached QR code and enter your PIN for reversal.",
            "qr_payment_misuse"
        ),
        (
            "Our trading group guarantees huge profits. "
            "Transfer the joining fee to this UPI ID.",
            "investment_fee_scam"
        ),
        (
            "A government officer will verify your subsidy. "
            "Share the OTP received on your registered mobile number.",
            "otp_or_pin_request"
        ),
    ]
)
def test_indian_scam_patterns_detected(message, expected_technique):
    result = analyze_social_engineering(message)

    assert expected_technique in result["detected_techniques"]
    assert result["risk_score"] > 0


@pytest.mark.parametrize(
    "message",
    [
        "Your bank account statement is available for download.",
        "Your UPI payment of Rs 750 was successful.",
        "Never share your OTP or PIN with anyone.",
        "Your FASTag recharge was successful. Thank you.",
    ]
)
def test_legitimate_messages_not_flagged(message):
    result = analyze_social_engineering(message)

    assert result["risk_score"] == 0
    assert result["detected_techniques"] == []


def test_empty_message_rejected():
    with pytest.raises(ValueError):
        analyze_social_engineering("")


def test_whitespace_message_rejected():
    with pytest.raises(ValueError):
        analyze_social_engineering("     ")


def test_oversized_message_rejected():
    with pytest.raises(ValueError):
        analyze_social_engineering("A" * 5001)


@pytest.mark.parametrize(
    "message",
    [
        (
            "Our investment group guarantees 30% monthly returns. "
            "Pay registration fee."
        ),
        (
            "Our trading group guarantees huge profits. "
            "Transfer the joining fee to this UPI ID."
        ),
        (
            "Invest now for guaranteed returns. Pay processing fee."
        ),
    ]
)
def test_investment_fee_scams_detected(message):
    result = analyze_social_engineering(message)

    assert "investment_fee_scam" in result["detected_techniques"]
    assert result["risk_level"] == "High"
    assert result["risk_score"] >= 60


def test_legitimate_investment_information_not_flagged():
    message = (
        "The stock market involves risk. "
        "Please read our investment report."
    )

    result = analyze_social_engineering(message)

    assert result["risk_score"] == 0
    assert result["detected_techniques"] == []
