from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from backend.database.connection import get_db
from backend.routes.auth import get_current_user
from backend.schemas.risk import (
    UnifiedRiskRequest,
    UnifiedRiskResponse
)
from backend.services.risk_engine import calculate_unified_risk
from backend.services.scan_recorder import record_analysis
from backend.utils.privacy import get_safe_combined_history_content
from backend.core.rate_limit import limiter

router = APIRouter(
    prefix="/risk",
    tags=["Unified Risk Assessment"]
)

@router.post(
    "/assess",
    response_model=UnifiedRiskResponse
)
@limiter.limit("10/minute")
def assess_unified_risk(
    request: Request,
    data: UnifiedRiskRequest,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    try:
        result = calculate_unified_risk(
            text_result=data.text_result,
            url_result=data.url_result,
            qr_result=data.qr_result,
            social_result=data.social_result,
            transaction_result=data.transaction_result
        )

        input_content = get_safe_combined_history_content(
            data.model_dump(exclude_none=True)
        )

        saved_scan = record_analysis(
            db=db,
            user_id=current_user.id,
            input_type="combined",
            input_content=input_content,
            result=result,
            scam_type="Combined Risk Assessment"
        )

        return {
            **result,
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
            detail="Unable to calculate unified risk."
        )