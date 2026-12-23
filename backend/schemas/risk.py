from pydantic import BaseModel, Field
class UnifiedRiskRequest(BaseModel):
    text_result: dict | None = None
    url_result: dict | None = None
    qr_result: dict | None = None
    social_result: dict | None = None
    transaction_result: dict | None = None

class RiskIndicator(BaseModel):
    source: str
    description: str

class UnifiedRiskResponse(BaseModel):
    risk_score: int = Field(ge=0, le=100)
    risk_level: str
    modules_analyzed: list[str]
    indicators: list[RiskIndicator]
    recommendation: str
    disclaimer: str
    saved_scan_id: int