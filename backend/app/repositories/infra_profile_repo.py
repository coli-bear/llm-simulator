from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.infra_profile import InfraProfile
from app.repositories.base import BaseRepository


class InfraProfileRepository(BaseRepository[InfraProfile]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, InfraProfile)
