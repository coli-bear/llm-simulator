from uuid import UUID
from typing import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.models.simulation_result import SimulationResult
from app.domain.models.scenario import Scenario
from app.domain.models.infra_profile import InfraProfile
from app.repositories.base import BaseRepository


class SimulationResultRepository(BaseRepository[SimulationResult]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, SimulationResult)

    async def list_by_scenario(self, scenario_id: UUID) -> Sequence[SimulationResult]:
        stmt = (
            select(SimulationResult)
            .options(
                selectinload(SimulationResult.feedback_records),
                selectinload(SimulationResult.scenario).selectinload(Scenario.infra_profile),
            )
            .where(SimulationResult.scenario_id == scenario_id)
            .order_by(SimulationResult.predicted_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def get_with_recommendations(self, id: UUID) -> SimulationResult | None:
        stmt = (
            select(SimulationResult)
            .options(
                selectinload(SimulationResult.recommendations),
                selectinload(SimulationResult.scenario).selectinload(Scenario.infra_profile),
            )
            .where(SimulationResult.id == id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_latest_by_scenario(self, scenario_id: UUID) -> SimulationResult | None:
        stmt = (
            select(SimulationResult)
            .where(SimulationResult.scenario_id == scenario_id)
            .order_by(SimulationResult.predicted_at.desc())
            .limit(1)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()
