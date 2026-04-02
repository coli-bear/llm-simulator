from uuid import UUID
from datetime import datetime

from pydantic import BaseModel


class RecentResultItem(BaseModel):
    result_id: UUID
    scenario_id: UUID
    scenario_name: str
    predicted_at: datetime
    latency_p95_ms: float | None
    cost_per_hour: float | None
    confidence_score: float | None
    has_drift: bool
    oom_risk: str | None
    infra_currency: str = 'USD'


class DriftScenarioItem(BaseModel):
    scenario_id: UUID
    scenario_name: str
    result_id: UUID


class DashboardResponse(BaseModel):
    scenario_count: int
    simulation_count: int
    drift_count: int
    low_confidence_count: int
    recent_results: list[RecentResultItem]
    drift_scenarios: list[DriftScenarioItem]
