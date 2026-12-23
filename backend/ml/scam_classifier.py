import re

SCAM_CATEGORIES = {
    "OTP Theft": [
        r"\botp\b",
        r"\bone time password\b",
        r"\bverification code\b",
        r"\bshare.*(?:otp|code)\b",
        r"\bprovide.*(?:otp|code)\b",
    ],

    "KYC Fraud": [
        r"\bkyc\b",
        r"\bupdate.*(?:pan|aadhaar|aadhar|kyc)\b",
        r"\bpan card.*(?:block|expire|update)\b",
        r"\baadhaar.*(?:block|verify|update)\b",
    ],

    "UPI/Payment Fraud": [
        r"\bupi pin\b",
        r"\bscan.*qr\b",
        r"\bpayment.*(?:pending|failed|verify)\b",
        r"\bpay.*(?:processing fee|advance fee)\b",
        r"\bcollect request\b",
        r"\brefund.*(?:claim|process|receive)\b",
    ],

    "Investment Scam": [
        r"\bguaranteed returns?\b",
        r"\bdaily profit\b",
        r"\bdouble your money\b",
        r"\bcrypto(?:currency)? investment\b",
        r"\bhigh return.*investment\b",
        r"\binvest.*(?:profit|returns?)\b",
    ],

    "Lottery/Reward Scam": [
        r"\byou have won\b",
        r"\byou are selected.*prize\b",
        r"\bclaim your prize\b",
        r"\blottery winner\b",
        r"\bcongratulations.*(?:reward|prize|lottery)\b",
    ],

    "Job Scam": [
        r"\bwork from home.*(?:earn|income)\b",
        r"\bregistration fee.*job\b",
        r"\bjob offer.*(?:fee|payment)\b",
        r"\bearn.*per day.*(?:job|task)\b",
        r"\bpay.*(?:training|joining).*fee\b",
    ],

    "Remote-access Scam": [
        r"\binstall.*(?:anydesk|teamviewer)\b",
        r"\bremote access\b",
        r"\bscreen sharing\b",
        r"\bshare your screen\b",
        r"\bremote control.*(?:phone|device)\b",
    ],

    "Impersonation": [
        r"\bthis is.*(?:bank manager|police officer)\b",
        r"\bpretending to be.*bank\b",
        r"\baccount department.*verify\b",
        r"\bimpersonat(?:e|ing)\b",
        r"\bfrom the (?:bank|police|government) department\b",
    ],

    "Phishing": [
        r"\bclick.*(?:link|here)\b",
        r"\bverify your account\b",
        r"\bconfirm your password\b",
        r"\blogin.*(?:immediately|verify)\b",
        r"\baccount.*(?:suspend|blocked).*(?:link|click)\b",
    ],
}


def classify_scam_type(message: str) -> dict:
    """
    Identify a likely scam category using transparent
    keyword and phrase matching.

    This classifier does not independently establish
    whether a message is fraudulent.
    """

    if not isinstance(message, str) or not message.strip():
        return {
            "scam_type": "Unknown",
            "matched_indicators": []
        }

    text = message.lower()

    category_scores = {}

    for category, patterns in SCAM_CATEGORIES.items():

        matches = []

        for pattern in patterns:
            if re.search(pattern, text):
                matches.append(pattern)

        if matches:
            category_scores[category] = matches

    if not category_scores:
        return {
            "scam_type": "Other/Unknown Scam",
            "matched_indicators": []
        }

    # Select the category with the most matching patterns.
    # Ties follow the order in SCAM_CATEGORIES.
    best_category = max(
        category_scores,
        key=lambda category: len(category_scores[category])
    )

    return {
        "scam_type": best_category,
        "matched_indicators": category_scores[best_category]
    }