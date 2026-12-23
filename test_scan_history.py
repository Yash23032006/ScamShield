
from backend.database.connection import SessionLocal
from backend.services.scan_history import save_scan
from backend.models.scan import Scan

db = SessionLocal()

try:
    result = {
        "risk_score": 80,
        "risk_level": "High",
        "indicators": [
            {
                "source": "url",
                "description": "URL does not use HTTPS"
            },
            {
                "source": "social_engineering",
                "description": "Message asks for OTP"
            }
        ],
        "recommendation": (
            "Do not share OTPs, PINs or passwords."
        )
    }

    saved_scan = save_scan(
        db=db,
        user_id=None,
        input_type="combined",
        input_content="Demo scam detection test",
        risk_result=result,
        scam_type="Phishing / OTP Scam"
    )

    print("Scan saved successfully!")
    print("Scan ID:", saved_scan.id)
    print("Risk Score:", saved_scan.risk_score)
    print("Risk Level:", saved_scan.risk_level)

finally:
    db.close()
