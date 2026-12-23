
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.schemas.social import (
    SocialAnalysisRequest,
    SocialAnalysisResponse
)
from backend.services.social_engineering import analyze_social_engineering
from backend.database.connection import get_db
from backend.models.user import User
from backend.routes.auth import get_current_user
from backend.services.scan_recorder import record_analysis
from backend.core.rate_limit import limiter


router = APIRouter(
    prefix="/social",
    tags=["Social Engineering Detection"]
)


@router.post("/analyze")
@limiter.limit("10/minute")
def analyze_social(
    request: Request,
    data: SocialAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        result = analyze_social_engineering(data.message)

        saved_scan = record_analysis(
            db=db,
            user_id=current_user.id,
            input_type="social",
            input_content=data.message,
            result=result,
            scam_type="Social Engineering Scam"
        )

        return {
            "analysis": result,
            "saved_scan_id": saved_scan.id
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Unable to analyze and save the message."
        )
