from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.enums import ComputeIntensity, PrecisionType, RuntimeEngine


class ModelProfileCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    model_family: str = Field(..., min_length=1, max_length=100)
    model_size_b: float = Field(..., gt=0)
    precision: PrecisionType
    memory_footprint_gb: float = Field(..., gt=0)
    compute_intensity: ComputeIntensity
    runtime_engine: RuntimeEngine
    supports_dynamic_batching: bool = False


class ModelProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    model_family: str | None = Field(default=None, min_length=1, max_length=100)
    model_size_b: float | None = Field(default=None, gt=0)
    precision: PrecisionType | None = None
    memory_footprint_gb: float | None = Field(default=None, gt=0)
    compute_intensity: ComputeIntensity | None = None
    runtime_engine: RuntimeEngine | None = None
    supports_dynamic_batching: bool | None = None


class ModelProfileResponse(BaseModel):
    id: UUID
    name: str
    model_family: str
    model_size_b: float
    precision: PrecisionType
    memory_footprint_gb: float
    compute_intensity: ComputeIntensity
    runtime_engine: RuntimeEngine
    supports_dynamic_batching: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
