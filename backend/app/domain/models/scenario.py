import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import ObjectiveType, ScenarioStatus


class Scenario(Base):
    __tablename__ = "scenarios"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String)
    status: Mapped[ScenarioStatus] = mapped_column(String(20), nullable=False, default=ScenarioStatus.DRAFT)
    workload_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("workload_profiles.id"), nullable=False)
    model_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("model_profiles.id"), nullable=False)
    infra_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("infra_profiles.id"), nullable=False)
    policy_profile_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("policy_profiles.id"), nullable=False)
    objective: Mapped[ObjectiveType] = mapped_column(String(20), nullable=False, default=ObjectiveType.BALANCED)
    sla_target_p95_ms: Mapped[int | None] = mapped_column(Integer)
    cost_limit_per_hour: Mapped[float | None] = mapped_column(Float)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    workload_profile: Mapped["WorkloadProfile"] = relationship(back_populates="scenarios")  # noqa: F821
    model_profile: Mapped["ModelProfile"] = relationship(back_populates="scenarios")  # noqa: F821
    infra_profile: Mapped["InfraProfile"] = relationship(back_populates="scenarios")  # noqa: F821
    policy_profile: Mapped["PolicyProfile"] = relationship(back_populates="scenarios")  # noqa: F821
    simulation_results: Mapped[list["SimulationResult"]] = relationship(back_populates="scenario", cascade="all, delete-orphan")  # noqa: F821
    versions: Mapped[list["ScenarioVersion"]] = relationship(back_populates="scenario", cascade="all, delete-orphan", order_by="ScenarioVersion.version")  # noqa: F821
