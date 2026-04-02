from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.scenario_version import ScenarioVersion
from app.repositories.base import BaseRepository


class ScenarioVersionRepository(BaseRepository[ScenarioVersion]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ScenarioVersion)

    async def list_by_scenario(self, scenario_id: UUID) -> list[ScenarioVersion]:
        stmt = (
            select(ScenarioVersion)
            .where(ScenarioVersion.scenario_id == scenario_id)
            .order_by(ScenarioVersion.version.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
