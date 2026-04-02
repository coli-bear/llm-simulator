from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.enums import RecommendationType, RiskLevel


class BottleneckItem(BaseModel):
    type: str  # GPU_MEMORY / CPU / QUEUE / SCALING / NETWORK
    severity: RiskLevel
    description: str
    affected_metric: str
    suggestion: str


class ImprovementDelta(BaseModel):
    latency_p95_delta_ms: float | None = None
    throughput_delta_rps: float | None = None
    cost_delta_per_hour: float | None = None
    gpu_util_delta_pct: float | None = None


class PerformanceResult(BaseModel):
    latency_p50_ms: float | None
    latency_p95_ms: float | None
    latency_p99_ms: float | None
    throughput_rps: float | None
    queue_wait_ms: float | None
    scaling_response_sec: float | None


class ResourceResult(BaseModel):
    gpu_utilization_pct: float | None
    gpu_memory_usage_pct: float | None
    cpu_utilization_pct: float | None
    memory_pressure_pct: float | None


class CostResult(BaseModel):
    cost_per_hour: float | None
    cost_per_request: float | None
    over_provisioning_cost: float | None


class RiskResult(BaseModel):
    oom_risk: RiskLevel | None
    sla_violation_probability: float | None = Field(default=None, ge=0, le=1)
    scaling_miss_risk: RiskLevel | None
    instability_risk: RiskLevel | None
    bottlenecks: list[BottleneckItem] = []


class RecommendationResponse(BaseModel):
    id: UUID
    simulation_result_id: UUID
    recommendation_type: RecommendationType
    recommended_batch_size: int | None
    recommended_replica_count: int | None
    recommended_hpa_threshold: float | None
    recommended_mig_profile: str | None
    expected_improvement: ImprovementDelta | None
    rationale: str | None
    rank: int

    model_config = {"from_attributes": True}


class SimulationResultResponse(BaseModel):
    id: UUID
    scenario_id: UUID
    predicted_at: datetime
    engine_version: str
    performance: PerformanceResult
    resources: ResourceResult
    cost: CostResult
    risk: RiskResult
    confidence_score: float | None = Field(default=None, ge=0, le=1)
    scenario_version: int | None = None
    memo: str | None = None
    infra_currency: str = 'USD'

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm(cls, obj) -> "SimulationResultResponse":
        try:
            infra_currency = obj.scenario.infra_profile.currency
        except Exception:
            infra_currency = 'USD'
        return cls(
            id=obj.id,
            scenario_id=obj.scenario_id,
            predicted_at=obj.predicted_at,
            engine_version=obj.engine_version,
            scenario_version=obj.scenario_version,
            infra_currency=infra_currency,
            performance=PerformanceResult(
                latency_p50_ms=obj.latency_p50_ms,
                latency_p95_ms=obj.latency_p95_ms,
                latency_p99_ms=obj.latency_p99_ms,
                throughput_rps=obj.throughput_rps,
                queue_wait_ms=obj.queue_wait_ms,
                scaling_response_sec=obj.scaling_response_sec,
            ),
            resources=ResourceResult(
                gpu_utilization_pct=obj.gpu_utilization_pct,
                gpu_memory_usage_pct=obj.gpu_memory_usage_pct,
                cpu_utilization_pct=obj.cpu_utilization_pct,
                memory_pressure_pct=obj.memory_pressure_pct,
            ),
            cost=CostResult(
                cost_per_hour=obj.cost_per_hour,
                cost_per_request=obj.cost_per_request,
                over_provisioning_cost=obj.over_provisioning_cost,
            ),
            risk=RiskResult(
                oom_risk=obj.oom_risk,
                sla_violation_probability=obj.sla_violation_probability,
                scaling_miss_risk=obj.scaling_miss_risk,
                instability_risk=obj.instability_risk,
                bottlenecks=[BottleneckItem(**b) for b in (obj.bottlenecks or [])],
            ),
            confidence_score=obj.confidence_score,
            memo=obj.memo,
        )


class MemoUpdate(BaseModel):
    memo: str | None = Field(default=None, max_length=500)


class SimulationResultSummary(BaseModel):
    """목록 조회용 요약"""
    id: UUID
    predicted_at: datetime
    latency_p95_ms: float | None
    sla_violation_probability: float | None
    cost_per_hour: float | None
    confidence_score: float | None
    scenario_version: int | None = None
    has_drift: bool = False
    memo: str | None = None
    infra_currency: str = 'USD'

    model_config = {"from_attributes": True}


class SimulateResponse(BaseModel):
    """POST /scenarios/{id}/simulate 응답"""
    simulation_result: SimulationResultResponse
    recommendations: list[RecommendationResponse]
