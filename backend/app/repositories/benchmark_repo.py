from typing import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import GpuType
from app.domain.models.benchmark_record import BenchmarkRecord
from app.repositories.base import BaseRepository


class BenchmarkRepository(BaseRepository[BenchmarkRecord]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, BenchmarkRecord)

    async def count_by_gpu_and_model(
        self,
        gpu_type: GpuType,
        model_family: str,
        mig_profile: str | None = None,
    ) -> int:
        stmt = (
            select(func.count())
            .select_from(BenchmarkRecord)
            .where(
                BenchmarkRecord.gpu_type == gpu_type,
                BenchmarkRecord.model_family == model_family,
                BenchmarkRecord.mig_profile == mig_profile,
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one()

    async def find_by_conditions(
        self,
        gpu_type: GpuType,
        model_family: str,
        batch_size: int | None = None,
        concurrency: int | None = None,
        mig_profile: str | None = None,
    ) -> Sequence[BenchmarkRecord]:
        stmt = (
            select(BenchmarkRecord)
            .where(
                BenchmarkRecord.gpu_type == gpu_type,
                BenchmarkRecord.model_family == model_family,
                BenchmarkRecord.mig_profile == mig_profile,
            )
        )
        if batch_size is not None:
            stmt = stmt.where(BenchmarkRecord.batch_size == batch_size)
        if concurrency is not None:
            stmt = stmt.where(BenchmarkRecord.concurrency == concurrency)

        stmt = stmt.order_by(BenchmarkRecord.measured_at.desc())
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_batch_size_range(self, gpu_type: GpuType, model_family: str) -> tuple[int | None, int | None]:
        stmt = (
            select(
                func.min(BenchmarkRecord.batch_size),
                func.max(BenchmarkRecord.batch_size),
            )
            .where(
                BenchmarkRecord.gpu_type == gpu_type,
                BenchmarkRecord.model_family == model_family,
            )
        )
        result = await self.session.execute(stmt)
        row = result.one()
        return row[0], row[1]
