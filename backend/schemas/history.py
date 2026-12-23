
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ScanHistoryItem(BaseModel):
    id: int
    input_type: str
    input_content: str
    scam_type: str | None
    risk_score: float | None
    risk_level: str | None
    explanation: str | None
    recommended_actions: list | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
