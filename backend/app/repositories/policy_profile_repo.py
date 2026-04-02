from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.policy_profile import PolicyProfile
from app.repositories.base import BaseRepository


class PolicyProfileRepository(BaseRepository[PolicyProfile]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, PolicyProfile)
