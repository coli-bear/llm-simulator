from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.enums import ObjectiveType, ScenarioStatus
from app.schemas.infra_profile import InfraProfileResponse
from app.schemas.model_profile import ModelProfileResponse
from app.schemas.policy_profile import PolicyProfileResponse
from app.schemas.workload_profile import WorkloadProfileResponse


class ScenarioCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    workload_profile_id: UUID
    model_profile_id: UUID
    infra_profile_id: UUID
    policy_profile_id: UUID
    objective: ObjectiveType = ObjectiveType.BALANCED
    sla_target_p95_ms: int | None = Field(default=None, gt=0)
    cost_limit_per_hour: float | None = Field(default=None, gt=0)


class ScenarioUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    workload_profile_id: UUID | None = None
    model_profile_id: UUID | None = None
    infra_profile_id: UUID | None = None
    policy_profile_id: UUID | None = None
    objective: ObjectiveType | None = None
    sla_target_p95_ms: int | None = None
    cost_limit_per_hour: float | None = None


class ScenarioResponse(BaseModel):
    id: UUID
    name: str
    description: str | None
    status: ScenarioStatus
    version: int = 1
    workload_profile_id: UUID
    model_profile_id: UUID
    infra_profile_id: UUID
    policy_profile_id: UUID
    objective: ObjectiveType
    sla_target_p95_ms: int | None
    cost_limit_per_hour: float | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ScenarioDetailResponse(ScenarioResponse):
    """프로파일 상세 포함 응답 (GET /scenarios/{id})"""
    workload_profile: WorkloadProfileResponse
    model_profile: ModelProfileResponse
    infra_profile: InfraProfileResponse
    policy_profile: PolicyProfileResponse


class ChangeItem(BaseModel):
    field: str
    label: str
    old_value: str
    new_value: str


class ScenarioVersionResponse(BaseModel):
    version: int
    name: str
    description: str | None
    workload_profile_id: UUID
    model_profile_id: UUID
    infra_profile_id: UUID
    policy_profile_id: UUID
    objective: str
    sla_target_p95_ms: int | None
    cost_limit_per_hour: float | None
    changes: list[ChangeItem] | None
    created_at: datetime

    model_config = {"from_attributes": True}
