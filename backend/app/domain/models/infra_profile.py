import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import GpuType


class InfraProfile(Base):
    __tablename__ = "infra_profiles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    gpu_type: Mapped[GpuType] = mapped_column(String(20), nullable=False)
    gpu_count_per_node: Mapped[int] = mapped_column(Integer, nullable=False)
    mig_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mig_profile: Mapped[str | None] = mapped_column(String(50))
    cpu_cores_per_node: Mapped[int] = mapped_column(Integer, nullable=False)
    memory_gb_per_node: Mapped[int] = mapped_column(Integer, nullable=False)
    node_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    network_bandwidth_gbps: Mapped[float | None] = mapped_column(Float)
    cost_per_hour: Mapped[float] = mapped_column(Float, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default='USD', server_default='USD')
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    scenarios: Mapped[list["Scenario"]] = relationship(back_populates="infra_profile")  # noqa: F821
