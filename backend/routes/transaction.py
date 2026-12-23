from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.models.user import User
from backend.routes.auth import get_current_user
from backend.schemas.transaction import TransactionAnalysisRequest
from backend.services.transaction_analyzer import analyze_transaction
from backend.services.scan_recorder import record_analysis
from backend.core.rate_limit import limiter

router = APIRouter(
    prefix="/transaction",
    tags=["Suspicious Transaction Analysis"]
)


@router.post("/analyze")
@limiter.limit("10/minute")
def analyze_transaction_endpoint(
    request: Request,
    data: TransactionAnalysisRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        result = analyze_transaction(
            recipient_upi_id=data.recipient_upi_id,
            recipient_name=data.recipient_name,
            amount=data.amount,
            purpose=data.purpose,
            payment_message=data.payment_message
        )

        # Do not save the complete payment message in history.
        safe_history_content = (
            f"Transaction analysis: "
            f"{result['recipient_upi_id']} | "
            f"INR {result['amount']}"
        )

        saved_scan = record_analysis(
            db=db,
            user_id=current_user.id,
            input_type="transaction",
            input_content=safe_history_content,
            result=result,
            scam_type="Suspicious Transaction Analysis"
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
            detail="Unable to analyze the transaction."
        )