import re
PATTERNS = {
    "urgency": {
        "keywords": [
            "immediately", "urgent", "right now", "within 10 minutes",
            "today only", "act now", "expires today"
        ],
        "points": 15,
        "description": "Uses urgency or time pressure."
    },
    "fear_or_threat": {
        "keywords": [
            "account will be blocked", "police action", "legal action",
            "arrest warrant", "account suspended", "electricity disconnected",
            "penalty will be charged"
        ],
        "points": 20,
        "description": "Uses fear, threats or consequences."
    },
    "otp_or_pin_request": {
        "keywords": [
            "share your otp", "share the otp", "send your otp",
            "tell me your otp", "share your pin", "share the pin",
            "tell me your pin", "share your password",
            "enter your upi pin", "enter your pin",
            "provide your otp", "send the otp",
            "needs your otp", "requires your otp",
            "otp to release"
        ],
        "points": 30,
        "description": "Requests confidential authentication information."
    },
    "authority_impersonation": {
        "keywords": [
            "calling from your bank", "bank officer", "rbi officer",
            "police officer", "government official", "customer care executive",
            "government officer", "bank representative"
        ],
        "points": 20,
        "description": "May be impersonating an authority or trusted organization."
    },
    "financial_temptation": {
        "keywords": [
            "guaranteed returns", "double your money", "free prize",
            "won a lottery", "claim your reward", "easy money",
            "investment guaranteed", "guarantees huge profits",
            "30% monthly returns"
        ],
        "points": 20,
        "description": "Uses unrealistic financial rewards or offers."
    },
    "payment_pressure": {
        "keywords": [
            "pay immediately", "transfer money now", "send money",
            "pay processing fee", "click here to pay",
            "make payment immediately", "joining fee"
        ],
        "points": 15,
        "description": "Pressures the recipient to make a payment."
    }
}


NEGATION_PATTERNS = [
    r"\bnever\s+share\b",
    r"\bdo\s+not\s+share\b",
    r"\bdon't\s+share\b",
    r"\bshould\s+not\s+share\b",
    r"\bmust\s+not\s+share\b",
    r"\bnever\s+provide\b",
    r"\bdo\s+not\s+provide\b",
    r"\bdon't\s+provide\b",
    r"\bnever\s+enter\b",
    r"\bdo\s+not\s+enter\b",
    r"\bdon't\s+enter\b",
    r"\bavoid\s+sharing\b",
]


def is_negated_request(text: str, keyword: str) -> bool:
    """
    Detect protective warnings where suspicious phrases are negated.
    Example: Never share your OTP or PIN with anyone.
    """

    negations = (
        "never",
        "don't",
        "do not",
        "should not",
        "must not",
        "avoid",
    )

    for match in re.finditer(re.escape(keyword), text):
        preceding_text = text[max(0, match.start() - 40):match.start()]
        preceding_text = preceding_text.rstrip()

        if any(preceding_text.endswith(word) for word in negations):
            return True

    return False


def add_indicator(
    indicators: list,
    detected_techniques: list,
    technique: str,
    description: str,
    matched_patterns: list
):
    if technique in detected_techniques:
        return

    detected_techniques.append(technique)

    indicators.append({
        "technique": technique,
        "description": description,
        "matched_patterns": matched_patterns
    })


def analyze_social_engineering(message: str) -> dict:
    if not isinstance(message, str) or not message.strip():
        raise ValueError("Please provide a valid message.")

    if len(message) > 5000:
        raise ValueError("Message is too long. Maximum 5000 characters.")

    text = re.sub(r"\s+", " ", message.lower()).strip()

    score = 0
    indicators = []
    detected_techniques = []

    # 1. Existing social-engineering techniques
    for technique, details in PATTERNS.items():
        matched_keywords = []

        for keyword in details["keywords"]:
            if keyword in text and not is_negated_request(text, keyword):
                matched_keywords.append(keyword)

        if matched_keywords:
            score += details["points"]

            add_indicator(
                indicators,
                detected_techniques,
                technique,
                details["description"],
                matched_keywords
            )

    # 2. Screen-sharing pressure
    screen_sharing_patterns = [
        "share your screen",
        "allow screen sharing",
        "install remote access",
        "install anydesk",
        "install teamviewer",
        "give remote access",
        "enable screen sharing",
        "share your mobile screen"
    ]

    matched_screen_patterns = [
        pattern for pattern in screen_sharing_patterns
        if pattern in text
    ]

    if matched_screen_patterns and any(
        word in text
        for word in ["bank", "upi", "payment", "account", "refund", "money"]
    ):
        score += 40

        add_indicator(
            indicators,
            detected_techniques,
            "screen_sharing_pressure",
            "Requests screen sharing or remote access in a financial context.",
            matched_screen_patterns
        )

    # 3. QR-code and payment credential misuse
    has_qr = any(
        word in text
        for word in ["qr code", "qr scan", "scan this qr", "attached qr"]
    )

    has_pin_request = any(
        phrase in text
        for phrase in [
            "enter your pin",
            "enter your upi pin",
            "share your pin",
            "provide your pin"
        ]
    )

    has_qr_action = any(
        word in text
        for word in ["scan", "enter", "receive", "cashback", "reversal", "refund"]
    )

    if has_qr and has_pin_request and has_qr_action:
        score += 30

        add_indicator(
            indicators,
            detected_techniques,
            "qr_payment_misuse",
            "Combines QR-code activity with a request for a payment PIN.",
            ["QR code combined with PIN request"]
        )

    # 4. Suspicious investment and joining-fee requests
    has_guaranteed_profit = any(
        phrase in text
        for phrase in [
            "guaranteed returns",
            "guaranteed profit",
            "guarantees huge profits",
            "guaranteed income",
            "risk free profit",
            "double your money",
            "30% monthly returns",
            "guaranteed monthly returns"
        ]
    )

    has_investment_fee = any(
        phrase in text
        for phrase in [
            "joining fee",
            "registration fee",
            "investment fee",
            "processing fee",
            "transfer the fee",
            "pay the fee",
            "upi id",
            "pay registration fee",
            "pay a registration fee"
        ]
    )

    if has_guaranteed_profit and has_investment_fee:
        score += 40

        add_indicator(
            indicators,
            detected_techniques,
            "investment_fee_scam",
            "Combines unrealistic investment promises with an upfront fee or payment.",
            ["Guaranteed profit combined with an upfront fee or payment"]
        )

    score = min(score, 100)

    # Risk classification
    if score >= 60:
        risk_level = "High"
        recommendation = (
            "Do not share OTPs, passwords or banking details. "
            "Do not transfer money without independent verification."
        )

    elif score >= 30:
        risk_level = "Medium"
        recommendation = (
            "Be cautious. Verify the sender using an official "
            "contact channel before taking action."
        )

    else:
        risk_level = "Low"
        recommendation = (
            "No configured social-engineering patterns were detected. "
            "This does not guarantee that the message is safe."
        )

    if not indicators:
        indicators.append({
            "technique": "none_detected",
            "description": "No configured warning patterns detected.",
            "matched_patterns": []
        })

    return {
        "risk_score": score,
        "risk_level": risk_level,
        "detected_techniques": detected_techniques,
        "indicators": indicators,
        "recommendation": recommendation
    }