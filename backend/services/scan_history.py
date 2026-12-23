import math
from sqlalchemy.orm import Session
from backend.models.scan import Scan

MAX_INPUT_LENGTH = 20000
MAX_SCAM_TYPE_LENGTH = 100
MAX_INDICATORS = 100
MAX_RECOMMENDATION_LENGTH = 2000

VALID_INPUT_TYPES = {
    "text",
    "url",
    "qr",
    "social",
    "transaction",
    "combined"
}

VALID_RISK_LEVELS = {
    "Low",
    "Medium",
    "High"
}


def save_scan(
    db: Session,
    user_id: int | None,
    input_type: str,
    input_content: str,
    risk_result: dict,
    scam_type: str = "Unknown"
):
    """
    Validate and save one scam analysis result.
    """

    # Validate user ID while preserving anonymous scan support.
    if user_id is not None:
        if (
            isinstance(user_id, bool)
            or not isinstance(user_id, int)
            or user_id <= 0
        ):
            raise ValueError("Invalid user ID.")

    # Validate input type.
    if input_type not in VALID_INPUT_TYPES:
        raise ValueError("Invalid input type.")

    # Validate scan content.
    if not isinstance(input_content, str):
        raise ValueError("Scan input must be a string.")

    if not input_content.strip():
        raise ValueError("Scan input cannot be empty.")

    if len(input_content) > MAX_INPUT_LENGTH:
        raise ValueError("Scan input exceeds the maximum length.")

    # Validate scam type.
    if not isinstance(scam_type, str):
        raise ValueError("Invalid scam type.")

    if not scam_type.strip():
        raise ValueError("Scam type cannot be empty.")

    if len(scam_type) > MAX_SCAM_TYPE_LENGTH:
        raise ValueError("Scam type exceeds the maximum length.")

    # Validate analysis result.
    if not isinstance(risk_result, dict):
        raise ValueError("Invalid risk result.")

    risk_score = risk_result.get("risk_score")
    risk_level = risk_result.get("risk_level")

    if (
        isinstance(risk_score, bool)
        or not isinstance(risk_score, (int, float))
        or not math.isfinite(risk_score)
        or not 0 <= risk_score <= 100
    ):
        raise ValueError("Invalid risk score.")

    if risk_level not in VALID_RISK_LEVELS:
        raise ValueError("Invalid risk level.")

    # Validate indicators.
    indicators = risk_result.get("indicators", [])

    if not isinstance(indicators, list):
        raise ValueError("Invalid indicators.")

    if len(indicators) > MAX_INDICATORS:
        raise ValueError("Too many risk indicators.")

    for indicator in indicators:
        if not isinstance(indicator, (str, dict)):
            raise ValueError("Invalid risk indicator.")

    # Validate recommendation.
    recommendation = risk_result.get("recommendation", "")

    if not isinstance(recommendation, str):
        raise ValueError("Invalid recommendation.")

    if len(recommendation) > MAX_RECOMMENDATION_LENGTH:
        raise ValueError("Recommendation exceeds the maximum length.")

    scan = Scan(
        user_id=user_id,
        input_type=input_type,
        input_content=input_content,
        scam_type=scam_type,
        risk_score=risk_score,
        risk_level=risk_level,
        explanation=str(indicators),
        recommended_actions=[recommendation] if recommendation else []
    )

    try:
        db.add(scan)
        db.commit()
        db.refresh(scan)

    except Exception:
        db.rollback()
        raise

    return scan


def get_user_scan_history(
    db: Session,
    user_id: int,
    limit: int = 50
):
    """
    Return the latest scans belonging to one user.
    """

    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or limit < 1
        or limit > 100
    ):
        raise ValueError("Limit must be between 1 and 100.")

    return (
        db.query(Scan)
        .filter(Scan.user_id == user_id)
        .order_by(Scan.created_at.desc())
        .limit(limit)
        .all()
    )