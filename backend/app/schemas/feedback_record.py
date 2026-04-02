from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.enums import FeedbackSource


class FeedbackRecordCreate(BaseModel):
    actual_latency_p95_ms: float | None = Field(default=None, gt=0)
    actual_throughput_rps: float | None = Field(default=None, gt=0)
    actual_gpu_util_pct: float | None = Field(default=None, ge=0, le=100)
    actual_cost_per_hour: float | None = Field(default=None, ge=0)
    sla_violated: bool = False
    source: FeedbackSource = FeedbackSource.MANUAL


class FeedbackRecordResponse(BaseModel):
    id: UUID
    simulation_result_id: UUID
    actual_latency_p95_ms: float | None
    actual_throughput_rps: float | None
    actual_gpu_util_pct: float | None
    actual_cost_per_hour: float | None
    latency_error_pct: float | None
    throughput_error_pct: float | None
    sla_violated: bool
    drift_detected: bool
    source: FeedbackSource
    collected_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}
