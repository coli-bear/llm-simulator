import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import WorkloadType


class WorkloadProfile(Base):
    __tablename__ = "workload_profiles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    workload_type: Mapped[WorkloadType] = mapped_column(String(50), nullable=False)
    request_rate_rps: Mapped[float] = mapped_column(Float, nullable=False)
    burstiness: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    payload_size_kb: Mapped[float | None] = mapped_column(Float)
    input_token_length: Mapped[int | None] = mapped_column(Integer)
    output_token_length: Mapped[int | None] = mapped_column(Integer)
    request_mix: Mapped[dict | None] = mapped_column(JSON)
    timeout_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=3000)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    scenarios: Mapped[list["Scenario"]] = relationship(back_populates="workload_profile")  # noqa: F821
