from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.domain.enums import WorkloadType


class WorkloadProfileCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    workload_type: WorkloadType
    request_rate_rps: float = Field(..., gt=0)
    burstiness: float = Field(default=1.0, ge=1.0)
    payload_size_kb: float | None = Field(default=None, gt=0)
    input_token_length: int | None = Field(default=None, gt=0)
    output_token_length: int | None = Field(default=None, gt=0)
    request_mix: dict | None = None
    timeout_ms: int = Field(default=3000, gt=0)

    @model_validator(mode="after")
    def validate_llm_fields(self) -> "WorkloadProfileCreate":
        if self.workload_type == WorkloadType.LLM_INFERENCE:
            if self.input_token_length is None or self.output_token_length is None:
                raise ValueError("LLM_INFERENCE 타입은 input_token_length, output_token_length가 필요합니다.")
        return self


class WorkloadProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    request_rate_rps: float | None = Field(default=None, gt=0)
    burstiness: float | None = Field(default=None, ge=1.0)
    payload_size_kb: float | None = None
    input_token_length: int | None = None
    output_token_length: int | None = None
    request_mix: dict | None = None
    timeout_ms: int | None = Field(default=None, gt=0)


class WorkloadProfileResponse(BaseModel):
    id: UUID
    name: str
    workload_type: WorkloadType
    request_rate_rps: float
    burstiness: float
    payload_size_kb: float | None
    input_token_length: int | None
    output_token_length: int | None
    request_mix: dict | None
    timeout_ms: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
