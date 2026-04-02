from typing import Sequence
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.models.scenario import Scenario
from app.repositories.base import BaseRepository


class ScenarioRepository(BaseRepository[Scenario]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, Scenario)

    async def search(
        self,
        *,
        name: str | None = None,
        objective: str | None = None,
        status: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[Scenario], int]:
        stmt = select(Scenario)
        count_stmt = select(func.count()).select_from(Scenario)

        if name:
            stmt = stmt.where(Scenario.name.ilike(f"%{name}%"))
            count_stmt = count_stmt.where(Scenario.name.ilike(f"%{name}%"))
        if objective:
            stmt = stmt.where(Scenario.objective == objective)
            count_stmt = count_stmt.where(Scenario.objective == objective)
        if status:
            stmt = stmt.where(Scenario.status == status)
            count_stmt = count_stmt.where(Scenario.status == status)

        total = (await self.session.execute(count_stmt)).scalar_one()
        stmt = stmt.order_by(Scenario.created_at.desc()).offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all(), total

    async def get_with_profiles(self, id: UUID) -> Scenario | None:
        stmt = (
            select(Scenario)
            .options(
                selectinload(Scenario.workload_profile),
                selectinload(Scenario.model_profile),
                selectinload(Scenario.infra_profile),
                selectinload(Scenario.policy_profile),
            )
            .where(Scenario.id == id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def has_profile_reference(self, profile_table: str, profile_id: UUID) -> bool:
        """특정 프로파일을 참조하는 시나리오가 있는지 확인"""
        column_map = {
            "workload_profiles": Scenario.workload_profile_id,
            "model_profiles": Scenario.model_profile_id,
            "infra_profiles": Scenario.infra_profile_id,
            "policy_profiles": Scenario.policy_profile_id,
        }
        col = column_map.get(profile_table)
        if col is None:
            return False
        stmt = select(Scenario.id).where(col == profile_id).limit(1)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None
