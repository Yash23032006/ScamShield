from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from backend.core.reviewer_auth import require_reviewer
from backend.models.user import User
from backend.services.multilingual_review_service import (
    get_review_summary,
    get_review_messages,
    save_human_review,
)


router = APIRouter(
    prefix="/multilingual-review",
    tags=["Multilingual Human Review"],
    dependencies=[Depends(require_reviewer)],
)


class ReviewDecision(BaseModel):
    decision: Literal["scam", "legitimate", "rejected"]
    notes: str = Field(min_length=1, max_length=2000)


@router.get("/summary")
def read_review_summary():
    try:
        return get_review_summary()
    except (OSError, RuntimeError) as error:
        raise HTTPException(status_code=500, detail=str(error))


@router.get("/messages")
def read_review_messages(
    status: Literal["pending", "approved", "rejected", "all"] = "pending",
    language: str | None = Query(default=None, min_length=2, max_length=20),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    try:
        return get_review_messages(
            status=status,
            language=language,
            limit=limit,
            offset=offset,
        )
    except (OSError, RuntimeError) as error:
        raise HTTPException(status_code=500, detail=str(error))


@router.patch("/messages/{source_id}")
def update_review_message(
    source_id: str,
    payload: ReviewDecision,
    current_user: User = Depends(require_reviewer),
):
    try:
        return save_human_review(
            source_id=source_id,
            decision=payload.decision,
            notes=payload.notes,
            reviewer_email=current_user.email,
        )

    except KeyError:
        raise HTTPException(
            status_code=404,
            detail="Review record was not found.",
        )

    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    except (OSError, RuntimeError) as error:
        raise HTTPException(status_code=500, detail=str(error))
