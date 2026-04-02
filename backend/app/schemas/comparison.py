from uuid import UUID

from pydantic import BaseModel, Field

from app.domain.enums import RiskLevel


class ComparisonRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    scenario_ids: list[UUID] = Field(..., min_length=2, max_length=10)


class ScenarioComparisonItem(BaseModel):
    scenario_id: UUID
    scenario_name: str
    latency_p95_ms: float | None
    throughput_rps: float | None
    cost_per_hour: float | None
    gpu_utilization_pct: float | None
    sla_violation_probability: float | None
    oom_risk: RiskLevel | None


class BestBy(BaseModel):
    cost: UUID | None = None
    latency: UUID | None = None
    sla_safety: UUID | None = None


class ComparisonResponse(BaseModel):
    comparison_name: str
    scenarios: list[ScenarioComparisonItem]
    best_by: BestBy
