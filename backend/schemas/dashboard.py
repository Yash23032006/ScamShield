
from pydantic import BaseModel

from backend.schemas.history import ScanHistoryItem


class RiskDistribution(BaseModel):
    high: float
    medium: float
    low: float


class DashboardResponse(BaseModel):
    total_scans: int
    high_risk_scans: int
    medium_risk_scans: int
    low_risk_scans: int
    risk_distribution: RiskDistribution
    recent_scans: list[ScanHistoryItem]
