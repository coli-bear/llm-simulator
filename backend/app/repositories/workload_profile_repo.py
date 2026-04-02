from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.workload_profile import WorkloadProfile
from app.repositories.base import BaseRepository


class WorkloadProfileRepository(BaseRepository[WorkloadProfile]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, WorkloadProfile)
