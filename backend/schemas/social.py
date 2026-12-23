from pydantic import BaseModel, Field, field_validator


class SocialAnalysisRequest(BaseModel):
    message: str = Field(
        min_length=1,
        max_length=5000,
        description="Message to analyze for social engineering techniques"
    )

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message cannot contain only whitespace.")

        return value


class SocialIndicator(BaseModel):
    technique: str
    description: str
    matched_patterns: list[str]


class SocialAnalysisResponse(BaseModel):
    risk_score: int
    risk_level: str
    detected_techniques: list[str]
    indicators: list[SocialIndicator]
    recommendation: str