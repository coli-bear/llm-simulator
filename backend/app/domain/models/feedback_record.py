import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import FeedbackSource


class FeedbackRecord(Base):
    __tablename__ = "feedback_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    simulation_result_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("simulation_results.id"), nullable=False)
    actual_latency_p95_ms: Mapped[float | None] = mapped_column(Float)
    actual_throughput_rps: Mapped[float | None] = mapped_column(Float)
    actual_gpu_util_pct: Mapped[float | None] = mapped_column(Float)
    actual_cost_per_hour: Mapped[float | None] = mapped_column(Float)
    latency_error_pct: Mapped[float | None] = mapped_column(Float)
    throughput_error_pct: Mapped[float | None] = mapped_column(Float)
    sla_violated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    drift_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source: Mapped[FeedbackSource] = mapped_column(String(20), nullable=False, default=FeedbackSource.MANUAL)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    simulation_result: Mapped["SimulationResult"] = relationship(back_populates="feedback_records")  # noqa: F821
