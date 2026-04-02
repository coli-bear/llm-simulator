import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import RecommendationType


class Recommendation(Base):
    __tablename__ = "recommendations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    simulation_result_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("simulation_results.id", ondelete="CASCADE"), nullable=False)
    recommendation_type: Mapped[RecommendationType] = mapped_column(String(20), nullable=False)
    recommended_batch_size: Mapped[int | None] = mapped_column(Integer)
    recommended_replica_count: Mapped[int | None] = mapped_column(Integer)
    recommended_hpa_threshold: Mapped[float | None] = mapped_column(Float)
    recommended_mig_profile: Mapped[str | None] = mapped_column(String(50))
    expected_improvement: Mapped[dict | None] = mapped_column(JSON)
    rationale: Mapped[str | None] = mapped_column(Text)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    simulation_result: Mapped["SimulationResult"] = relationship(back_populates="recommendations")  # noqa: F821
