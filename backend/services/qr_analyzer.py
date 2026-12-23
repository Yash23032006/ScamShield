from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from decimal import Decimal, InvalidOperation
import re
import cv2
from PIL import Image, UnidentifiedImageError
# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

MAX_IMAGE_PIXELS = 20_000_000
UPI_ID_PATTERN = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]{1,255}@[A-Za-z0-9]{2,64}$"
)
QR_SUSPICIOUS_PATTERNS = {
    "credential_request": [
        "enter your otp",
        "share your otp",
        "provide your otp",
        "enter your pin",
        "share your pin",
        "enter password",
        "provide your password",
        "share your password",
    ],
    "payment_scam": [
        "claim your reward",
        "receive cashback",
        "claim your prize",
        "verify your bank account",
        "account will be blocked",
        "payment failed click",
        "send money to receive",
    ],
    "urgency": [
        "act immediately",
        "urgent payment",
        "immediate payment",
        "limited time",
        "expires today",
        "account suspended",
    ],
}

# --------------------------------------------------
# COMMON RISK RESPONSE
# --------------------------------------------------

def get_risk_level(score: int) -> str:
    if score >= 60:
        return "High"

    if score >= 30:
        return "Medium"

    return "Low"

# --------------------------------------------------
# PLAIN TEXT QR ANALYSIS
# --------------------------------------------------
def analyze_qr_text(content: str) -> dict:
    normalized = content.lower().strip()

    score = 0
    indicators = []

    for category, phrases in QR_SUSPICIOUS_PATTERNS.items():

        for phrase in phrases:

            if phrase not in normalized:
                continue

            if category == "credential_request":
                score += 40
                indicators.append(
                    f"Sensitive credential request detected: {phrase}"
                )

            elif category == "payment_scam":
                score += 30
                indicators.append(
                    f"Suspicious payment instruction detected: {phrase}"
                )

            elif category == "urgency":
                score += 15
                indicators.append(
                    f"Urgency-based wording detected: {phrase}"
                )

    score = min(score, 100)
    risk_level = get_risk_level(score)

    if risk_level == "High":
        recommendation = (
            "Do not follow these instructions. Never share OTPs, "
            "UPI PINs, passwords or banking credentials. "
            "Verify the source independently."
        )

    elif risk_level == "Medium":
        recommendation = (
            "Be cautious. Verify the sender and instructions "
            "before making payments or sharing information."
        )

    else:
        recommendation = (
            "No configured suspicious phrases were detected. "
            "This does not guarantee that the QR content is safe."
        )

    if not indicators:
        indicators.append(
            "No configured suspicious phrases detected."
        )

    return {
        "content_type": "text",
        "risk_score": score,
        "risk_level": risk_level,
        "indicators": indicators,
        "recommendation": recommendation,
    }

# --------------------------------------------------
# UPI PAYMENT QR ANALYSIS
# --------------------------------------------------
def analyze_upi_payment(content: str) -> dict:
    score = 0
    indicators = []
    def flag_invalid(message: str, points: int = 35):
        nonlocal score

        score = min(100, score + points)
        indicators.append(message)

    try:

        parsed = urlsplit(content)

        if parsed.scheme.lower() != "upi" or parsed.netloc.lower() != "pay":
            flag_invalid("Invalid UPI payment URI structure.", 60)

        params = parse_qs(
            parsed.query,
            keep_blank_values=True
        )

        # Duplicate payment parameters may create ambiguity.
        duplicate_params = [
            key for key, values in params.items()
            if len(values) != 1
        ]

        if duplicate_params:
            flag_invalid(
                "Duplicate UPI payment parameters detected.",
                35
            )

        def get_value(key):
            values = params.get(key, [])
            return values[0].strip() if len(values) == 1 else ""

        payee_address = get_value("pa")
        payee_name = get_value("pn")
        amount_text = get_value("am")
        currency = get_value("cu")

        # Validate recipient UPI ID.
        if not payee_address:
            flag_invalid("Recipient UPI ID is missing.", 60)

        elif not UPI_ID_PATTERN.fullmatch(payee_address):
            flag_invalid("Recipient UPI ID has an invalid format.", 60)

        # Merchant name is useful but not mandatory.
        if not payee_name:
            indicators.append(
                "Recipient display name is missing."
            )

        elif len(payee_name) > 100:
            flag_invalid("Recipient display name is too long.", 30)

        # Validate payment amount if provided.
        if amount_text:

            try:
                amount = Decimal(amount_text)

                if not amount.is_finite() or amount <= 0:
                    flag_invalid("Invalid UPI payment amount.", 40)

                elif amount.as_tuple().exponent < -2:
                    flag_invalid(
                        "UPI amount contains more than two decimal places.",
                        30
                    )

                elif amount > Decimal("10000000"):
                    flag_invalid(
                        "Unusually large payment amount detected.",
                        30
                    )

            except InvalidOperation:
                flag_invalid("UPI payment amount is invalid.", 40)

        # Validate currency.
        if currency and currency.upper() != "INR":
            flag_invalid(
                "Unexpected currency detected in UPI payment.",
                50
            )

        if not amount_text:
            indicators.append(
                "Payment amount is not specified in the QR code."
            )

        if score == 0:
            indicators.append(
                "UPI payment URI structure passed basic validation."
            )

            recommendation = (
                "Verify the recipient's name and UPI ID on your "
                "payment application before authorizing the payment. "
                "Never enter your UPI PIN to receive money."
            )

        elif score >= 60:
            recommendation = (
                "Do not authorize this payment. The QR code contains "
                "serious structural or payment-detail warnings."
            )

        else:
            recommendation = (
                "Verify all payment details carefully before "
                "authorizing the transaction."
            )

    except (ValueError, TypeError):
        flag_invalid("Unable to validate UPI payment details.", 60)

        recommendation = (
            "Do not authorize this payment until its details "
            "have been independently verified."
        )

    return {
        "content_type": "upi_payment",
        "risk_score": min(score, 100),
        "risk_level": get_risk_level(min(score, 100)),
        "indicators": indicators,
        "recommendation": recommendation,
    }


# --------------------------------------------------
# QR IMAGE VALIDATION
# --------------------------------------------------

def validate_qr_image(image_path: str) -> None:

    path = Path(image_path)

    if not path.exists() or not path.is_file():
        raise ValueError("Uploaded QR image was not found.")

    try:
        with Image.open(path) as image:

            if image.format not in ("PNG", "JPEG"):
                raise ValueError(
                    "Only PNG and JPEG images are supported."
                )

            width, height = image.size

            if width <= 0 or height <= 0:
                raise ValueError("Invalid image dimensions.")

            if width * height > MAX_IMAGE_PIXELS:
                raise ValueError("Image dimensions are too large.")

            image.verify()

    except (
        UnidentifiedImageError,
        OSError,
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
    ) as exc:

        raise ValueError(
            "The uploaded image is corrupt or invalid."
        ) from exc


# --------------------------------------------------
# QR DECODING WITH PREPROCESSING
# --------------------------------------------------

def decode_qr_image(image):

    detector = cv2.QRCodeDetector()

    grayscale = cv2.cvtColor(
        image,
        cv2.COLOR_BGR2GRAY
    )

    candidates = [
        image,
        grayscale,
    ]

    # Upscale small QR codes.
    height, width = grayscale.shape

    if max(height, width) < 1500:

        scale = min(
            3,
            max(1.5, 1500 / max(height, width))
        )

        enlarged = cv2.resize(
            grayscale,
            None,
            fx=scale,
            fy=scale,
            interpolation=cv2.INTER_CUBIC
        )

        candidates.append(enlarged)

    # Adaptive threshold can help with uneven lighting.
    thresholded = cv2.adaptiveThreshold(
        grayscale,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        5
    )

    candidates.append(thresholded)

    for candidate in candidates:

        try:
            decoded, points, _ = detector.detectAndDecode(candidate)

            if decoded:
                return decoded

        except cv2.error:
            continue

    return None


# --------------------------------------------------
# MAIN QR IMAGE ANALYSIS
# --------------------------------------------------

def analyze_qr_image(image_path: str) -> dict:

    validate_qr_image(image_path)

    image = cv2.imread(image_path)

    if image is None:
        raise ValueError(
            "Unable to read the uploaded QR image."
        )

    decoded_content = decode_qr_image(image)

    if not decoded_content:
        raise ValueError(
            "No readable QR code was detected. "
            "Try a clearer, brighter image."
        )

    decoded_content = decoded_content.strip()

    # Base response.
    result = {
        "decoded_content": decoded_content,
        "content_type": "text",
        "risk_score": 0,
        "risk_level": "Low",
        "indicators": [],
        "recommendation": "",
    }

    # --------------------------------------------------
    # URL QR
    # --------------------------------------------------

    parsed = urlsplit(decoded_content)

    if parsed.scheme.lower() in ("http", "https") and parsed.netloc:

        from backend.services.url_analyzer import analyze_url

        url_result = analyze_url(decoded_content)

        result.update({
            "content_type": "url",
            "risk_score": url_result["risk_score"],
            "risk_level": url_result["risk_level"],
            "indicators": url_result["indicators"],
            "recommendation": url_result["recommendation"],
        })

    # --------------------------------------------------
    # UPI QR
    # --------------------------------------------------

    elif decoded_content.lower().startswith("upi://"):

        upi_result = analyze_upi_payment(decoded_content)

        result.update(upi_result)
    # --------------------------------------------------
    # PLAIN TEXT QR
    # --------------------------------------------------
    else:
        text_result = analyze_qr_text(decoded_content)
        result.update(text_result)
    return result