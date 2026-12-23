
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.models.user import User
from backend.routes.auth import get_current_user

from backend.services.dashboard_service import (
    get_dashboard_statistics,
    get_recent_activity
)

from backend.schemas.dashboard import DashboardResponse
from backend.schemas.history import ScanHistoryItem


router = APIRouter(
    prefix="/dashboard",
    tags=["Dashboard"]
)


@router.get("/stats", response_model=DashboardResponse)
def dashboard_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return get_dashboard_statistics(
        db=db,
        user_id=current_user.id
    )


@router.get("/recent", response_model=list[ScanHistoryItem])
def dashboard_recent_activity(
    limit: int = Query(default=10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    try:
        return get_recent_activity(
            db=db,
            user_id=current_user.id,
            limit=limit
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )
