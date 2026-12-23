from pydantic import BaseModel
class QRAnalysisResponse(BaseModel):
    decoded_content: str
    content_type: str
    risk_score: int
    risk_level: str
    indicators: list[str]
    recommendation: str