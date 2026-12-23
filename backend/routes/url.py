from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.schemas.url import URLAnalysisRequest
from backend.services.url_analyzer import analyze_url
from backend.database.connection import get_db
from backend.models.user import User
from backend.routes.auth import get_current_user
from backend.services.scan_recorder import record_analysis
from backend.utils.privacy import get_safe_url_history_content
from backend.core.rate_limit import limiter


router = APIRouter(
    prefix="/url",
    tags=["URL Phishing Detection"]
)


@router.post("/analyze")
@limiter.limit("10/minute")
def analyze_url_endpoint(
    request: Request,
    data: URLAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        submitted_url = str(data.url)

        result = analyze_url(submitted_url)

        saved_scan = record_analysis(
            db=db,
            user_id=current_user.id,
            input_type="url",
            input_content=get_safe_url_history_content(submitted_url),
            result=result,
            scam_type="Phishing URL"
        )

        return {
            "analysis": result,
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
            detail="Unable to analyze and save the URL."
        )