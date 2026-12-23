import pytest

from backend.ml import predict as prediction_module


def test_empty_message_is_rejected():
    with pytest.raises(ValueError, match="valid message"):
        prediction_module.predict_message("")


def test_whitespace_message_is_rejected():
    with pytest.raises(ValueError, match="valid message"):
        prediction_module.predict_message("   ")


def test_non_string_message_is_rejected():
    with pytest.raises(ValueError, match="valid message"):
        prediction_module.predict_message(None)


def test_high_probability_message_is_classified_as_scam(monkeypatch):
    class FakeModel:
        classes_ = ["legitimate", "scam"]

        def predict_proba(self, messages):
            return [[0.30, 0.70]]

    monkeypatch.setattr(prediction_module, "model", FakeModel())

    result = prediction_module.predict_message("Suspicious message")

    assert result["prediction"] == "scam"
    assert result["risk_level"] == "High"


def test_probability_below_threshold_is_not_flagged(monkeypatch):
    class FakeModel:
        classes_ = ["legitimate", "scam"]

        def predict_proba(self, messages):
            return [[0.31, 0.69]]

    monkeypatch.setattr(prediction_module, "model", FakeModel())

    result = prediction_module.predict_message("Ordinary message")

    assert result["prediction"] == "legitimate"
    assert result["risk_level"] == "Not flagged"


def test_legitimate_electricity_message():
    message = "Your monthly electricity bill payment was successful. Thank you."

    result = prediction_module.predict_message(message)

    assert result["prediction"] == "legitimate"
    assert result["risk_level"] == "Not flagged"


def test_salary_credit_message():
    message = "Your salary has been credited to your registered bank account."

    result = prediction_module.predict_message(message)

    assert result["prediction"] == "legitimate"
    assert result["risk_level"] == "Not flagged"


def test_otp_scam_message():
    message = "Your bank account will be blocked. Share your OTP immediately."

    result = prediction_module.predict_message(message)

    assert result["prediction"] == "scam"
    assert result["risk_level"] == "High"


def test_prize_processing_fee_scam():
    message = "Congratulations! Pay a processing fee to claim your prize."

    result = prediction_module.predict_message(message)

    assert result["prediction"] == "scam"
    assert result["risk_level"] == "High"


def test_response_format_remains_compatible():
    result = prediction_module.predict_message(
        "Hey, are we meeting for lunch tomorrow?"
    )

    assert set(result.keys()) == {
        "prediction",
        "risk_level",
        "message"
    }
