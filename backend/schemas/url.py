from pydantic import BaseModel, Field, field_validator


class URLAnalysisRequest(BaseModel):
    url: str = Field(
        min_length=1,
        max_length=2048,
        description="Website URL to analyze"
    )

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("URL cannot contain only whitespace.")

        return value


class URLAnalysisResponse(BaseModel):
    url: str
    risk_score: int
    risk_level: str
    indicators: list[str]
    recommendation: str