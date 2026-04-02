import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.domain.enums import ComputeIntensity, PrecisionType, RuntimeEngine


class ModelProfile(Base):
    __tablename__ = "model_profiles"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_family: Mapped[str] = mapped_column(String(100), nullable=False)
    model_size_b: Mapped[float] = mapped_column(Float, nullable=False)
    precision: Mapped[PrecisionType] = mapped_column(String(10), nullable=False)
    memory_footprint_gb: Mapped[float] = mapped_column(Float, nullable=False)
    compute_intensity: Mapped[ComputeIntensity] = mapped_column(String(10), nullable=False)
    runtime_engine: Mapped[RuntimeEngine] = mapped_column(String(20), nullable=False)
    supports_dynamic_batching: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    scenarios: Mapped[list["Scenario"]] = relationship(back_populates="model_profile")  # noqa: F821
