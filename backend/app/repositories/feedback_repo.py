from uuid import UUID
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.feedback_record import FeedbackRecord
from app.repositories.base import BaseRepository


class FeedbackRepository(BaseRepository[FeedbackRecord]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, FeedbackRecord)

    async def get_by_simulation_result(self, simulation_result_id: UUID) -> Sequence[FeedbackRecord]:
        stmt = (
            select(FeedbackRecord)
            .where(FeedbackRecord.simulation_result_id == simulation_result_id)
            .order_by(FeedbackRecord.collected_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
