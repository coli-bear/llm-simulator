from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.model_profile import ModelProfile
from app.repositories.base import BaseRepository


class ModelProfileRepository(BaseRepository[ModelProfile]):
    def __init__(self, session: AsyncSession):
        super().__init__(session, ModelProfile)
