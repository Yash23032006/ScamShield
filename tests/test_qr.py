from pathlib import Path

import pytest
from PIL import Image

from backend.services.qr_analyzer import (
    analyze_qr_image,
    analyze_upi_payment
)


SAMPLES = Path("tests/qr_samples")


def test_url_qr_detection():
    result = analyze_qr_image(str(SAMPLES / "test_url_qr.png"))

    assert result["content_type"] == "url"
    assert result["risk_score"] == 55
    assert result["risk_level"] == "Medium"
    assert any("HTTPS" in item for item in result["indicators"])


def test_upi_qr_detection():
    result = analyze_qr_image(str(SAMPLES / "test_upi_qr.png"))

    assert result["content_type"] == "upi_payment"
    assert result["risk_level"] == "Low"
    assert any("UPI payment request" in item for item in result["indicators"])


def test_text_qr_detection():
    result = analyze_qr_image(str(SAMPLES / "test_text_qr.png"))

    assert result["content_type"] == "text"
    assert result["decoded_content"] == "FT-02 QR Scanner Test"


def test_missing_image():
    with pytest.raises(ValueError, match="QR code image not found"):
        analyze_qr_image("tests/qr_samples/missing.png")


def test_corrupted_image(tmp_path):
    image_path = tmp_path / "corrupted.png"
    image_path.write_bytes(b"this is not a valid image")

    with pytest.raises(ValueError, match="Invalid or corrupted image"):
        analyze_qr_image(str(image_path))


def test_unsupported_image_format(tmp_path):
    image_path = tmp_path / "test.gif"
    Image.new("RGB", (100, 100)).save(image_path, format="GIF")

    with pytest.raises(ValueError, match="Only PNG and JPEG"):
        analyze_qr_image(str(image_path))


def test_invalid_upi_payment_details(tmp_path, monkeypatch):
    image_path = tmp_path / "valid.png"
    Image.new("RGB", (100, 100)).save(image_path, format="PNG")

    class FakeQRDetector:
        def detectAndDecode(self, image):
            return "upi://pay?pn=TestMerchant&am=100", None, None

    monkeypatch.setattr(
        "backend.services.qr_analyzer.cv2.QRCodeDetector",
        FakeQRDetector
    )

    result = analyze_qr_image(str(image_path))

    assert result["content_type"] == "upi_payment"
    assert result["risk_score"] == 50
    assert result["risk_level"] == "Medium"
    assert any("invalid payment details" in item for item in result["indicators"])


def test_invalid_upi_amount(tmp_path, monkeypatch):
    image_path = tmp_path / "valid.png"
    Image.new("RGB", (100, 100)).save(image_path, format="PNG")

    class FakeQRDetector:
        def detectAndDecode(self, image):
            return "upi://pay?pa=testmerchant@upi&am=-100", None, None

    monkeypatch.setattr(
        "backend.services.qr_analyzer.cv2.QRCodeDetector",
        FakeQRDetector
    )

    result = analyze_qr_image(str(image_path))

    assert result["risk_score"] == 50
    assert result["risk_level"] == "Medium"

def test_duplicate_upi_payee_parameter():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&pa=anothermerchant@upi&am=100"
    )

    assert result["risk_score"] == 50
    assert result["risk_level"] == "Medium"
    assert any("duplicate parameters" in item for item in result["indicators"])


def test_zero_upi_amount():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&am=0&cu=INR"
    )

    assert result["risk_score"] == 50
    assert any("invalid amount" in item for item in result["indicators"])


def test_malformed_upi_amount():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&am=abc&cu=INR"
    )

    assert result["risk_score"] == 50
    assert any("invalid amount" in item for item in result["indicators"])


def test_upi_amount_with_more_than_two_decimal_places():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&am=100.123&cu=INR"
    )

    assert result["risk_score"] == 50
    assert any("invalid amount" in item for item in result["indicators"])


def test_unsupported_upi_currency():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&am=100&cu=USD"
    )

    assert result["risk_score"] == 50
    assert any("unsupported currency" in item for item in result["indicators"])


def test_missing_upi_merchant_name():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&am=100&cu=INR"
    )

    assert result["risk_score"] == 0
    assert result["risk_level"] == "Low"
    assert any("display name is missing" in item for item in result["indicators"])


def test_valid_upi_payment():
    result = analyze_upi_payment(
        "upi://pay?pa=testmerchant@upi&pn=TestMerchant&am=100&cu=INR"
    )

    assert result["risk_score"] == 0
    assert result["risk_level"] == "Low"
    assert any("UPI payment request detected" in item for item in result["indicators"])


def test_image_exceeding_pixel_limit_is_rejected(tmp_path, monkeypatch):
    image_path = tmp_path / "large_dimensions.png"
    Image.new("RGB", (11, 10)).save(image_path, format="PNG")

    monkeypatch.setattr(
        "backend.services.qr_analyzer.MAX_IMAGE_PIXELS",
        100
    )

    with pytest.raises(ValueError, match="Image dimensions are too large"):
        analyze_qr_image(str(image_path))
