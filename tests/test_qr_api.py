import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from main import app


client = TestClient(app)

email = f"qr_api_{uuid.uuid4().hex[:10]}@example.com"
password = "TestPassword@123"

AUTH_HEADERS = None

SAMPLES = Path("tests/qr_samples")


def get_auth_headers():
    global AUTH_HEADERS

    if AUTH_HEADERS is not None:
        return AUTH_HEADERS

    register_response = client.post(
        "/api/auth/register",
        json={
            "full_name": "QR API Test User",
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


def test_successful_qr_upload():
    headers = get_auth_headers()

    image_path = SAMPLES / "test_url_qr.png"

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

    assert response.status_code == 200

    data = response.json()

    assert data["analysis"]["content_type"] == "url"
    assert data["analysis"]["risk_score"] == 55
    assert data["saved_scan_id"] is not None


def test_qr_upload_requires_authentication():
    image_path = SAMPLES / "test_url_qr.png"

    with image_path.open("rb") as image:
        response = client.post(
            "/api/qr/analyze",
            files={
                "file": (
                    "test_url_qr.png",
                    image,
                    "image/png"
                )
            }
        )

    assert response.status_code == 401


def test_qr_upload_rejects_invalid_mime_type():
    headers = get_auth_headers()

    response = client.post(
        "/api/qr/analyze",
        files={
            "file": (
                "test.txt",
                b"not an image",
                "text/plain"
            )
        },
        headers=headers
    )

    assert response.status_code == 400
    assert "Only PNG and JPEG" in response.json()["detail"]


def test_qr_upload_rejects_oversized_file():
    headers = get_auth_headers()

    oversized_content = b"x" * (5 * 1024 * 1024 + 1)

    response = client.post(
        "/api/qr/analyze",
        files={
            "file": (
                "large.png",
                oversized_content,
                "image/png"
            )
        },
        headers=headers
    )

    assert response.status_code == 413
    assert "5 MB" in response.json()["detail"]


def test_qr_upload_rejects_corrupted_image():
    headers = get_auth_headers()

    response = client.post(
        "/api/qr/analyze",
        files={
            "file": (
                "corrupted.png",
                b"this is not a valid PNG image",
                "image/png"
            )
        },
        headers=headers
    )

    assert response.status_code == 400
    assert "Invalid or corrupted image" in response.json()["detail"]


def test_qr_upload_rejects_empty_file():
    headers = get_auth_headers()

    response = client.post(
        "/api/qr/analyze",
        files={
            "file": (
                "empty.png",
                b"",
                "image/png"
            )
        },
        headers=headers
    )

    assert response.status_code == 400
    assert "empty" in response.json()["detail"].lower()
def test_temp_file_deleted_after_successful_analysis(monkeypatch):
    import os
    import tempfile

    headers = get_auth_headers()
    created_paths = []
    original_temp_file = tempfile.NamedTemporaryFile

    def tracking_temp_file(*args, **kwargs):
        temp_file = original_temp_file(*args, **kwargs)
        created_paths.append(temp_file.name)
        return temp_file

    monkeypatch.setattr(
        "backend.routes.qr.tempfile.NamedTemporaryFile",
        tracking_temp_file
    )

    image_path = SAMPLES / "test_url_qr.png"

    with image_path.open("rb") as image:
        response = client.post(
            "/api/qr/analyze",
            files={"file": ("test.png", image, "image/png")},
            headers=headers
        )

    assert response.status_code == 200
    assert len(created_paths) == 1
    assert not os.path.exists(created_paths[0])


def test_temp_file_deleted_after_failed_analysis(monkeypatch):
    import os
    import tempfile

    headers = get_auth_headers()
    created_paths = []
    original_temp_file = tempfile.NamedTemporaryFile

    def tracking_temp_file(*args, **kwargs):
        temp_file = original_temp_file(*args, **kwargs)
        created_paths.append(temp_file.name)
        return temp_file

    monkeypatch.setattr(
        "backend.routes.qr.tempfile.NamedTemporaryFile",
        tracking_temp_file
    )

    def fake_analyzer(image_path):
        raise ValueError("Test analysis failure")

    monkeypatch.setattr(
        "backend.routes.qr.analyze_qr_image",
        fake_analyzer
    )

    image_path = SAMPLES / "test_url_qr.png"

    with image_path.open("rb") as image:
        response = client.post(
            "/api/qr/analyze",
            files={"file": ("test.png", image, "image/png")},
            headers=headers
        )

    assert response.status_code == 400
    assert len(created_paths) == 1
    assert not os.path.exists(created_paths[0])

def test_upi_qr_history_does_not_store_payment_details(monkeypatch):
    headers = get_auth_headers()

    upi_content = (
        "upi://pay?pa=privateuser@upi"
        "&pn=PrivateMerchant&am=500&cu=INR"
    )

    class FakeQRDetector:
        def detectAndDecode(self, image):
            return upi_content, None, None

    monkeypatch.setattr(
        "backend.services.qr_analyzer.cv2.QRCodeDetector",
        FakeQRDetector
    )

    image_path = SAMPLES / "test_upi_qr.png"

    with image_path.open("rb") as image:
        response = client.post(
            "/api/qr/analyze",
            files={"file": ("upi.png", image, "image/png")},
            headers=headers
        )

    assert response.status_code == 200

    # Analysis still returns the original decoded content.
    assert response.json()["analysis"]["decoded_content"] == upi_content

    history_response = client.get(
        "/api/history/",
        headers=headers
    )

    assert history_response.status_code == 200

    saved_scan = next(
        item for item in history_response.json()
        if item["id"] == response.json()["saved_scan_id"]
    )

    assert saved_scan["input_content"] == "UPI payment QR code"
    assert "privateuser@upi" not in saved_scan["input_content"]
    assert "500" not in saved_scan["input_content"]


def test_url_qr_history_does_not_store_query_parameters(monkeypatch):
    headers = get_auth_headers()

    original_url = "https://example.com/verify?token=private123"

    class FakeQRDetector:
        def detectAndDecode(self, image):
            return original_url, None, None

    monkeypatch.setattr(
        "backend.services.qr_analyzer.cv2.QRCodeDetector",
        FakeQRDetector
    )

    image_path = SAMPLES / "test_url_qr.png"

    with image_path.open("rb") as image:
        response = client.post(
            "/api/qr/analyze",
            files={"file": ("url.png", image, "image/png")},
            headers=headers
        )

    assert response.status_code == 200
    assert response.json()["analysis"]["decoded_content"] == original_url

    history_response = client.get(
        "/api/history/",
        headers=headers
    )

    saved_scan = next(
        item for item in history_response.json()
        if item["id"] == response.json()["saved_scan_id"]
    )

    assert saved_scan["input_content"] == "URL QR code: example.com"
    assert "private123" not in saved_scan["input_content"]


def test_plain_text_qr_history_is_redacted(monkeypatch):
    headers = get_auth_headers()

    private_text = "My private account reference 987654"

    class FakeQRDetector:
        def detectAndDecode(self, image):
            return private_text, None, None

    monkeypatch.setattr(
        "backend.services.qr_analyzer.cv2.QRCodeDetector",
        FakeQRDetector
    )

    image_path = SAMPLES / "test_text_qr.png"

    with image_path.open("rb") as image:
        response = client.post(
            "/api/qr/analyze",
            files={"file": ("text.png", image, "image/png")},
            headers=headers
        )

    assert response.status_code == 200
    assert response.json()["analysis"]["decoded_content"] == private_text

    history_response = client.get(
        "/api/history/",
        headers=headers
    )

    saved_scan = next(
        item for item in history_response.json()
        if item["id"] == response.json()["saved_scan_id"]
    )

    assert saved_scan["input_content"] == "QR text content"
    assert "987654" not in saved_scan["input_content"]

def test_global_request_limit_rejects_oversized_multipart():
    headers = get_auth_headers()

    oversized_content = b"x" * (6 * 1024 * 1024)

    response = client.post(
        "/api/qr/analyze",
        files={
            "file": (
                "large.png",
                oversized_content,
                "image/png"
            )
        },
        headers=headers
    )

    assert response.status_code == 413
    assert "6 MB" in response.json()["detail"]
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"