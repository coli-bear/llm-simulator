from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field

from app.domain.enums import GpuType, RuntimeEngine


class BenchmarkRecordCreate(BaseModel):
    gpu_type: GpuType
    model_family: str = Field(..., min_length=1, max_length=100)
    batch_size: int = Field(..., ge=1)
    concurrency: int = Field(..., ge=1)
    mig_profile: str | None = Field(default=None, max_length=50)
    measured_latency_p95_ms: float = Field(..., gt=0)
    measured_throughput_rps: float = Field(..., gt=0)
    measured_gpu_util_pct: float = Field(..., ge=0, le=100)
    measured_gpu_memory_pct: float = Field(..., ge=0, le=100)
    runtime_engine: RuntimeEngine
    environment_tag: str | None = Field(default=None, max_length=100)


class BenchmarkRecordResponse(BaseModel):
    id: UUID
    gpu_type: GpuType
    model_family: str
    batch_size: int
    concurrency: int
    mig_profile: str | None
    measured_latency_p95_ms: float
    measured_throughput_rps: float
    measured_gpu_util_pct: float
    measured_gpu_memory_pct: float
    runtime_engine: RuntimeEngine
    environment_tag: str | None
    measured_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}
