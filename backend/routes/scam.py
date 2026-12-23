from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from backend.schemas.scam import (
    ScamDetectionRequest,
    ScamDetectionResponse
)
from backend.ml.predict import predict_message
from backend.database.connection import get_db
from backend.routes.auth import get_current_user
from backend.models.user import User
from backend.services.scan_recorder import record_analysis
from backend.core.rate_limit import limiter

router = APIRouter(
    prefix="/scam",
    tags=["Text Scam Detection"]
)

# Category-specific recommendations
RECOMMENDATIONS = {
    "OTP Theft": (
        "Never share OTPs or verification codes. "
        "Contact your bank through its official channel "
        "if you have already shared one."
    ),
    "KYC Fraud": (
        "Do not submit personal documents through "
        "unverified links. Contact your bank through "
        "its official website or application."
    ),
    "UPI/Payment Fraud": (
        "Never share your UPI PIN. Verify payment requests "
        "before approving them. Remember that receiving "
        "money does not require entering your UPI PIN."
    ),
    "Investment Scam": (
        "Do not transfer money based on guaranteed-return "
        "claims. Verify the investment and the provider "
        "before making any payment."
    ),
    "Lottery/Reward Scam": (
        "Do not pay fees to claim unexpected prizes. "
        "Verify the offer independently."
    ),
    "Job Scam": (
        "Do not pay registration or recruitment fees "
        "without independently verifying the employer."
    ),
    "Remote-access Scam": (
        "Do not install remote-access applications or "
        "share your screen with unknown callers."
    ),
    "Impersonation": (
        "Verify the person's identity using an official "
        "contact number. Do not disclose confidential "
        "banking information."
    ),
    "Phishing": (
        "Do not click suspicious links or enter credentials "
        "on unverified websites. Visit the official website "
        "directly."
    ),
    "Other/Unknown Scam": (
        "Treat this message cautiously. Do not share "
        "personal information, credentials or money "
        "until the request is independently verified."
    )
}

@router.post(
    "/detect",
    response_model=ScamDetectionResponse
)
@limiter.limit("10/minute")
def detect_scam(
    request: Request,
    data: ScamDetectionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        result = predict_message(data.message)
        prediction = result["prediction"]
        scam_type = result["scam_type"]
        scam_probability = result["scam_probability"]
        # Convert probability into a consistent risk score.
        risk_score = round(scam_probability * 100)
        if prediction == "scam":
            risk_level = "High"
            recommendation = RECOMMENDATIONS.get(
                scam_type,
                RECOMMENDATIONS["Other/Unknown Scam"]
            )
            saved_scam_type = scam_type
        else:
            risk_level = "Low"
            recommendation = (
                "No scam was detected by the current model. "
                "Still verify unexpected requests independently."
            )
            saved_scam_type = "Legitimate"
        risk_result = {
            "risk_score": risk_score,
            "risk_level": risk_level,

            "indicators": [
                {
                    "source": "text",
                    "description": result["message"]
                }
            ] + [
                {
                    "source": "text",
                    "description": indicator
                }
                for indicator in result["matched_indicators"]
            ],

            "scam_type": saved_scam_type,
            "confidence": result["confidence"],
            "recommendation": recommendation
        }

        saved_scan = record_analysis(
            db=db,
            user_id=current_user.id,
            input_type="text",
            input_content=data.message,
            result=risk_result,
            scam_type=saved_scam_type
        )
        return {
            "analysis": result,
            "risk_score": risk_score,
            "risk_level": risk_level,
            "scam_type": saved_scam_type,
            "confidence": result["confidence"],
            "indicators": risk_result["indicators"],
            "recommendation": recommendation,
            "saved_scan_id": saved_scan.id
        }
    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to analyze and save the message."
        )