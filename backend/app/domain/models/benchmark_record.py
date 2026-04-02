import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.domain.enums import GpuType, RuntimeEngine


class BenchmarkRecord(Base):
    __tablename__ = "benchmark_records"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    gpu_type: Mapped[GpuType] = mapped_column(String(20), nullable=False)
    model_family: Mapped[str] = mapped_column(String(100), nullable=False)
    batch_size: Mapped[int] = mapped_column(Integer, nullable=False)
    concurrency: Mapped[int] = mapped_column(Integer, nullable=False)
    mig_profile: Mapped[str | None] = mapped_column(String(50))
    measured_latency_p95_ms: Mapped[float] = mapped_column(Float, nullable=False)
    measured_throughput_rps: Mapped[float] = mapped_column(Float, nullable=False)
    measured_gpu_util_pct: Mapped[float] = mapped_column(Float, nullable=False)
    measured_gpu_memory_pct: Mapped[float] = mapped_column(Float, nullable=False)
    runtime_engine: Mapped[RuntimeEngine] = mapped_column(String(20), nullable=False)
    environment_tag: Mapped[str | None] = mapped_column(String(100))
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
