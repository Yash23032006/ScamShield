from typing import Optional, Any
from pydantic import BaseModel, Field, field_validator

class ScamDetectionRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=5000,
        description="SMS or text message to analyze"
    )
    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:

        if not value.strip():
            raise ValueError(
                "Message cannot contain only whitespace."
            )
        return value

class ScamDetectionResponse(BaseModel):
    analysis: dict[str, Any]
    risk_score: int
    risk_level: str
    scam_type: str
    confidence: float
    indicators: list[dict[str, Any]]
    recommendation: str
    saved_scan_id: int