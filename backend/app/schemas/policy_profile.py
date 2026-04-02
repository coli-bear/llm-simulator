from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.domain.enums import HpaMetric, RoutingPolicy


class PolicyProfileCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    replica_min: int = Field(default=1, ge=1)
    replica_max: int = Field(..., ge=1)
    hpa_metric: HpaMetric
    hpa_threshold: float = Field(..., ge=0, le=100)
    scale_up_cooldown_sec: int = Field(default=60, ge=0)
    scale_down_cooldown_sec: int = Field(default=300, ge=0)
    batch_size: int = Field(default=1, ge=1)
    max_queue_delay_ms: int | None = Field(default=None, gt=0)
    concurrency_per_replica: int = Field(default=1, ge=1)
    routing_policy: RoutingPolicy = RoutingPolicy.ROUND_ROBIN

    @model_validator(mode="after")
    def validate_replica_range(self) -> "PolicyProfileCreate":
        if self.replica_min > self.replica_max:
            raise ValueError("replica_min은 replica_max보다 클 수 없습니다.")
        return self


class PolicyProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    replica_min: int | None = Field(default=None, ge=1)
    replica_max: int | None = Field(default=None, ge=1)
    hpa_metric: HpaMetric | None = None
    hpa_threshold: float | None = Field(default=None, ge=0, le=100)
    scale_up_cooldown_sec: int | None = Field(default=None, ge=0)
    scale_down_cooldown_sec: int | None = Field(default=None, ge=0)
    batch_size: int | None = Field(default=None, ge=1)
    max_queue_delay_ms: int | None = None
    concurrency_per_replica: int | None = Field(default=None, ge=1)
    routing_policy: RoutingPolicy | None = None


class PolicyProfileResponse(BaseModel):
    id: UUID
    name: str
    replica_min: int
    replica_max: int
    hpa_metric: HpaMetric
    hpa_threshold: float
    scale_up_cooldown_sec: int
    scale_down_cooldown_sec: int
    batch_size: int
    max_queue_delay_ms: int | None
    concurrency_per_replica: int
    routing_policy: RoutingPolicy
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
