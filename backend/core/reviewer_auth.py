from fastapi import Depends, HTTPException, status

from backend.core.config import settings
from backend.models.user import User
from backend.routes.auth import get_current_user


def get_reviewer_emails() -> set[str]:
    """Return normalized reviewer email addresses from configuration."""
    return {
        email.strip().lower()
        for email in settings.REVIEWER_EMAILS.split(",")
        if email.strip()
    }


def require_reviewer(
    current_user: User = Depends(get_current_user),
) -> User:
    """Allow access only to authenticated users on the reviewer allowlist."""

    allowed_emails = get_reviewer_emails()

    if not allowed_emails:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Reviewer access is not configured.",
        )

    if current_user.email.strip().lower() not in allowed_emails:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access the review system.",
        )

    return current_user
