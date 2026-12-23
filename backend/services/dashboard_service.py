from sqlalchemy.orm import Session
from sqlalchemy import func, case

from backend.models.scan import Scan


def validate_user_id(user_id: int):
    if (
        isinstance(user_id, bool)
        or not isinstance(user_id, int)
        or user_id <= 0
    ):
        raise ValueError("Invalid user ID.")


def validate_limit(limit: int):
    if (
        isinstance(limit, bool)
        or not isinstance(limit, int)
        or limit < 1
        or limit > 50
    ):
        raise ValueError("Limit must be between 1 and 50.")


def get_dashboard_statistics(db: Session, user_id: int):

    validate_user_id(user_id)

    # Calculate all risk statistics in one SQL query.
    statistics = (
        db.query(
            func.count(Scan.id).label("total_scans"),

            func.coalesce(
                func.sum(
                    case(
                        (Scan.risk_level == "High", 1),
                        else_=0
                    )
                ),
                0
            ).label("high_risk"),

            func.coalesce(
                func.sum(
                    case(
                        (Scan.risk_level == "Medium", 1),
                        else_=0
                    )
                ),
                0
            ).label("medium_risk"),

            func.coalesce(
                func.sum(
                    case(
                        (Scan.risk_level == "Low", 1),
                        else_=0
                    )
                ),
                0
            ).label("low_risk")
        )
        .filter(Scan.user_id == user_id)
        .one()
    )

    total_scans = statistics.total_scans
    high_risk = statistics.high_risk
    medium_risk = statistics.medium_risk
    low_risk = statistics.low_risk

    # Retrieve the five most recent scans.
    recent_scans = (
        db.query(Scan)
        .filter(Scan.user_id == user_id)
        .order_by(Scan.created_at.desc())
        .limit(5)
        .all()
    )

    # Calculate risk percentages.
    if total_scans > 0:

        high_percentage = round(
            high_risk / total_scans * 100, 2
        )

        medium_percentage = round(
            medium_risk / total_scans * 100, 2
        )

        low_percentage = round(
            low_risk / total_scans * 100, 2
        )

    else:
        high_percentage = 0
        medium_percentage = 0
        low_percentage = 0

    return {
        "total_scans": total_scans,
        "high_risk_scans": high_risk,
        "medium_risk_scans": medium_risk,
        "low_risk_scans": low_risk,
        "risk_distribution": {
            "high": high_percentage,
            "medium": medium_percentage,
            "low": low_percentage
        },
        "recent_scans": recent_scans
    }


def get_recent_activity(
    db: Session,
    user_id: int,
    limit: int = 10
):
    validate_user_id(user_id)
    validate_limit(limit)

    return (
        db.query(Scan)
        .filter(Scan.user_id == user_id)
        .order_by(Scan.created_at.desc())
        .limit(limit)
        .all()
    )
