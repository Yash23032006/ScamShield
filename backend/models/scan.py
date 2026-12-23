from datetime import datetime, timezone
from sqlalchemy import (
    String,
    Integer,
    Float,
    Text,
    DateTime,
    ForeignKey,
    JSON
)
from sqlalchemy.orm import Mapped, mapped_column
from backend.database.connection import Base

class Scan(Base):
    __tablename__ = "scans"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True
    )

    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True
    )

    input_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    input_content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    scam_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    risk_score: Mapped[float | None] = mapped_column(
        Float,
        nullable=True
    )

    risk_level: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True
    )

    explanation: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    recommended_actions: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
    DateTime(timezone=True),
    default=lambda: datetime.now(timezone.utc),
    nullable=False
)