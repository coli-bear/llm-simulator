import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import HpaMetric, RoutingPolicy


class PolicyProfile(Base):
    __tablename__ = "policy_profiles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    replica_min: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    replica_max: Mapped[int] = mapped_column(Integer, nullable=False)
    hpa_metric: Mapped[HpaMetric] = mapped_column(String(20), nullable=False)
    hpa_threshold: Mapped[float] = mapped_column(Float, nullable=False)
    scale_up_cooldown_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    scale_down_cooldown_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=300)
    batch_size: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    max_queue_delay_ms: Mapped[int | None] = mapped_column(Integer)
    concurrency_per_replica: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    routing_policy: Mapped[RoutingPolicy] = mapped_column(String(20), nullable=False, default=RoutingPolicy.ROUND_ROBIN)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    scenarios: Mapped[list["Scenario"]] = relationship(back_populates="policy_profile")  # noqa: F821
