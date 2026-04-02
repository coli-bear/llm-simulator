from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.domain.enums import GpuType


class InfraProfileCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    gpu_type: GpuType
    gpu_count_per_node: int = Field(..., ge=1)
    mig_enabled: bool = False
    mig_profile: str | None = Field(default=None, max_length=50)
    cpu_cores_per_node: int = Field(..., ge=1)
    memory_gb_per_node: int = Field(..., ge=1)
    node_count: int = Field(default=1, ge=1)
    network_bandwidth_gbps: float | None = Field(default=None, gt=0)
    cost_per_hour: float = Field(..., ge=0)
    currency: str = Field(default='USD')

    @model_validator(mode="after")
    def validate_mig(self) -> "InfraProfileCreate":
        if self.mig_enabled and not self.mig_profile:
            raise ValueError("mig_enabled가 True이면 mig_profile을 지정해야 합니다.")
        if not self.mig_enabled and self.mig_profile:
            raise ValueError("mig_enabled가 False이면 mig_profile을 설정할 수 없습니다.")
        return self

    @property
    def total_gpu_memory_gb(self) -> float:
        gpu_memory_map = {
            GpuType.A100_40G: 40.0,
            GpuType.A100_80G: 80.0,
            GpuType.H100: 80.0,
            GpuType.V100: 32.0,
        }
        return gpu_memory_map[self.gpu_type] * self.gpu_count_per_node * self.node_count


class InfraProfileUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    gpu_count_per_node: int | None = Field(default=None, ge=1)
    mig_enabled: bool | None = None
    mig_profile: str | None = None
    cpu_cores_per_node: int | None = Field(default=None, ge=1)
    memory_gb_per_node: int | None = Field(default=None, ge=1)
    node_count: int | None = Field(default=None, ge=1)
    network_bandwidth_gbps: float | None = None
    cost_per_hour: float | None = Field(default=None, ge=0)
    currency: str | None = None


class InfraProfileResponse(BaseModel):
    id: UUID
    name: str
    gpu_type: GpuType
    gpu_count_per_node: int
    mig_enabled: bool
    mig_profile: str | None
    cpu_cores_per_node: int
    memory_gb_per_node: int
    node_count: int
    network_bandwidth_gbps: float | None
    cost_per_hour: float
    currency: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
