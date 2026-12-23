
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.models.user import User
from backend.routes.auth import get_current_user
from backend.services.scan_history import get_user_scan_history
from backend.schemas.history import ScanHistoryItem


router = APIRouter(
    prefix="/history",
    tags=["Scan History"]
)


@router.get("/", response_model=list[ScanHistoryItem])
def read_scan_history(
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        scans = get_user_scan_history(
            db=db,
            user_id=current_user.id,
            limit=limit
        )

        return scans

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
