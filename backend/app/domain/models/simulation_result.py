import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import RiskLevel


class SimulationResult(Base):
    __tablename__ = "simulation_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scenario_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("scenarios.id", ondelete="CASCADE"), nullable=False)
    predicted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    engine_version: Mapped[str] = mapped_column(String(20), nullable=False)

    # 성능 예측
    latency_p50_ms: Mapped[float | None] = mapped_column(Float)
    latency_p95_ms: Mapped[float | None] = mapped_column(Float)
    latency_p99_ms: Mapped[float | None] = mapped_column(Float)
    throughput_rps: Mapped[float | None] = mapped_column(Float)
    queue_wait_ms: Mapped[float | None] = mapped_column(Float)
    scaling_response_sec: Mapped[float | None] = mapped_column(Float)

    # 자원 예측
    gpu_utilization_pct: Mapped[float | None] = mapped_column(Float)
    gpu_memory_usage_pct: Mapped[float | None] = mapped_column(Float)
    cpu_utilization_pct: Mapped[float | None] = mapped_column(Float)
    memory_pressure_pct: Mapped[float | None] = mapped_column(Float)

    # 비용 예측
    cost_per_hour: Mapped[float | None] = mapped_column(Float)
    cost_per_request: Mapped[float | None] = mapped_column(Float)
    over_provisioning_cost: Mapped[float | None] = mapped_column(Float)

    # 리스크 예측
    oom_risk: Mapped[RiskLevel | None] = mapped_column(String(10))
    sla_violation_probability: Mapped[float | None] = mapped_column(Float)
    scaling_miss_risk: Mapped[RiskLevel | None] = mapped_column(String(10))
    instability_risk: Mapped[RiskLevel | None] = mapped_column(String(10))
    bottlenecks: Mapped[list | None] = mapped_column(JSON)

    confidence_score: Mapped[float | None] = mapped_column(Float)
    scenario_version: Mapped[int | None] = mapped_column(Integer)
    memo: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    scenario: Mapped["Scenario"] = relationship(back_populates="simulation_results")  # noqa: F821
    recommendations: Mapped[list["Recommendation"]] = relationship(back_populates="simulation_result", cascade="all, delete-orphan")  # noqa: F821
    feedback_records: Mapped[list["FeedbackRecord"]] = relationship(back_populates="simulation_result")  # noqa: F821
