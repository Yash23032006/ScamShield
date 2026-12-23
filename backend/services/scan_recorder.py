from sqlalchemy.orm import Session
from backend.services.scan_history import save_scan

SAFE_HISTORY_LABELS = {
    "text": "Text message scan",
    "social": "Social engineering scan",
    "transaction": "Transaction analysis",
}


def record_analysis(
    db: Session,
    user_id: int | None,
    input_type: str,
    input_content: str,
    result: dict,
    scam_type: str = "Unknown"
):
    """
    Save an analysis result without retaining raw text or
    social-engineering messages in scan history.
    """

    safe_input_content = SAFE_HISTORY_LABELS.get(
        input_type.lower(),
        input_content
    )

    return save_scan(
        db=db,
        user_id=user_id,
        input_type=input_type,
        input_content=safe_input_content,
        risk_result=result,
        scam_type=scam_type
    )