import re
from decimal import Decimal, InvalidOperation

UPI_ID_PATTERN = re.compile(
    r"^[A-Za-z0-9][A-Za-z0-9._-]{1,255}@[A-Za-z0-9]{2,64}$"
)

URGENT_KEYWORDS = {
    "urgent", "immediately", "immediate", "hurry",
    "today only", "within minutes", "last chance",
    "account blocked", "account suspended",
    "avoid cancellation", "act now"
}

CREDENTIAL_KEYWORDS = {
    "otp", "upi pin", "pin", "password",
    "cvv", "card number", "banking details",
    "verification code"
}

SCAM_KEYWORDS = {
    "refund", "cashback", "reward", "prize",
    "lottery", "free money", "processing fee",
    "registration fee", "advance fee",
    "claim money", "receive money",
    "kyc update", "account verification"
}

def contains_keyword(text: str, keyword: str) -> bool:
    pattern = r"(?<!\w)" + re.escape(keyword) + r"(?!\w)"
    return bool(re.search(pattern, text, re.IGNORECASE))

def analyze_transaction(
    recipient_upi_id: str,
    recipient_name: str,
    amount,
    purpose: str = "",
    payment_message: str = ""
) -> dict:

    if not isinstance(recipient_upi_id, str):
        raise ValueError("Recipient UPI ID must be text.")

    if not isinstance(recipient_name, str):
        raise ValueError("Recipient name must be text.")

    if not isinstance(purpose, str) or not isinstance(payment_message, str):
        raise ValueError("Payment purpose and message must be text.")

    recipient_upi_id = recipient_upi_id.strip()
    recipient_name = recipient_name.strip()
    purpose = purpose.strip()
    payment_message = payment_message.strip()

    if not recipient_upi_id:
        raise ValueError("Recipient UPI ID is required.")

    if len(recipient_upi_id) > 320:
        raise ValueError("Recipient UPI ID is too long.")

    if len(recipient_name) > 100:
        raise ValueError("Recipient name is too long.")

    if len(purpose) > 200:
        raise ValueError("Payment purpose is too long.")

    if len(payment_message) > 1000:
        raise ValueError("Payment message is too long.")

    try:
        payment_amount = Decimal(str(amount))

        if (
            not payment_amount.is_finite()
            or payment_amount <= 0
            or payment_amount.as_tuple().exponent < -2
        ):
            raise InvalidOperation

    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Enter a valid transaction amount.")

    score = 0
    indicators = []

    def add_risk(points: int, reason: str):
        nonlocal score

        score += points

        if reason not in indicators:
            indicators.append(reason)

    # 1. UPI ID format validation.
    if not UPI_ID_PATTERN.fullmatch(recipient_upi_id):
        add_risk(
            35,
            "Recipient UPI ID has an invalid or suspicious format."
        )

    # 2. Missing recipient name.
    if not recipient_name:
        add_risk(
            10,
            "Recipient display name was not provided."
        )

    # 3. Analyze payment purpose and message.
    searchable_text = (
        purpose + " " + payment_message
    ).casefold()

    found_urgent = sorted(
    keyword for keyword in URGENT_KEYWORDS
    if contains_keyword(searchable_text, keyword)
    )

    if found_urgent:
        add_risk(
            20,
            "Payment message contains urgency or pressure language: "
            + ", ".join(found_urgent)
        )

    found_credentials = sorted(
    keyword for keyword in CREDENTIAL_KEYWORDS
    if contains_keyword(searchable_text, keyword)
    )

    if found_credentials:
        add_risk(
            35,
            "Payment instructions mention sensitive credentials: "
            + ", ".join(found_credentials)
        )

    found_scam_terms = sorted(
    keyword for keyword in SCAM_KEYWORDS
    if contains_keyword(searchable_text, keyword)
    )

    if found_scam_terms:
        add_risk(
            min(30, len(found_scam_terms) * 10),
            "Payment description contains potentially suspicious terms: "
            + ", ".join(found_scam_terms)
        )

    # 4. Amount-related caution.
    # Amount alone does not prove that a transaction is fraudulent.
    if payment_amount >= Decimal("100000"):
        add_risk(
            10,
            "Transaction amount is unusually high and deserves additional verification."
        )

    elif payment_amount >= Decimal("50000"):
        add_risk(
            5,
            "Transaction amount is relatively high. Verify the recipient carefully."
        )

    # 5. Final risk score.
    score = min(score, 100)

    if score >= 60:
        risk_level = "High"
        recommendation = (
            "Do not proceed until the payment request is independently "
            "verified. Never share OTPs, UPI PINs or passwords."
        )

    elif score >= 30:
        risk_level = "Medium"
        recommendation = (
            "Verify the recipient, payment purpose and amount independently "
            "before authorizing the transaction."
        )

    else:
        risk_level = "Low"
        recommendation = (
            "No major configured warning patterns were detected. "
            "Confirm the recipient and amount in your UPI application."
        )

    if not indicators:
        indicators.append(
            "No configured suspicious transaction patterns were detected."
        )

    return {
        "content_type": "transaction",
        "recipient_upi_id": recipient_upi_id,
        "recipient_name": recipient_name or "Not provided",
        "amount": str(payment_amount),
        "currency": "INR",
        "purpose": purpose or "Not provided",
        "risk_score": score,
        "risk_level": risk_level,
        "indicators": indicators,
        "recommendation": recommendation
    }