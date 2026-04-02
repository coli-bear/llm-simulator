from typing import Any, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    InfraProfileNotFoundException,
    ModelProfileNotFoundException,
    PolicyProfileNotFoundException,
    ProfileInUseException,
    WorkloadProfileNotFoundException,
)
from app.repositories.infra_profile_repo import InfraProfileRepository
from app.repositories.model_profile_repo import ModelProfileRepository
from app.repositories.policy_profile_repo import PolicyProfileRepository
from app.repositories.scenario_repo import ScenarioRepository
from app.repositories.workload_profile_repo import WorkloadProfileRepository


class ProfileService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.workload_repo = WorkloadProfileRepository(session)
        self.model_repo = ModelProfileRepository(session)
        self.infra_repo = InfraProfileRepository(session)
        self.policy_repo = PolicyProfileRepository(session)
        self.scenario_repo = ScenarioRepository(session)

    # ── 매핑 ─────────────────────────────────────────────────────────────────

    _REPO_MAP = {
        "workload": ("workload_repo", "workload_profiles", WorkloadProfileNotFoundException),
        "model": ("model_repo", "model_profiles", ModelProfileNotFoundException),
        "infra": ("infra_repo", "infra_profiles", InfraProfileNotFoundException),
        "policy": ("policy_repo", "policy_profiles", PolicyProfileNotFoundException),
    }

    def _get_repo_and_meta(self, profile_type: str):
        repo_attr, table_name, not_found_exc = self._REPO_MAP[profile_type]
        return getattr(self, repo_attr), table_name, not_found_exc

    # ── CRUD ─────────────────────────────────────────────────────────────────

    async def create(self, profile_type: str, **data: Any):
        repo, _, _ = self._get_repo_and_meta(profile_type)
        return await repo.create(**data)

    async def get(self, profile_type: str, profile_id: UUID):
        repo, _, not_found_exc = self._get_repo_and_meta(profile_type)
        profile = await repo.get(profile_id)
        if profile is None:
            raise not_found_exc()
        return profile

    async def list(
        self,
        profile_type: str,
        filters: dict[str, Any] | None = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[Sequence, int]:
        repo, _, _ = self._get_repo_and_meta(profile_type)
        offset = (page - 1) * size
        return await repo.list(filters=filters, offset=offset, limit=size)

    async def update(self, profile_type: str, profile_id: UUID, **data: Any):
        repo, _, not_found_exc = self._get_repo_and_meta(profile_type)
        profile = await repo.get(profile_id)
        if profile is None:
            raise not_found_exc()
        return await repo.update(profile, **data)

    async def clone(self, profile_type: str, profile_id: UUID):
        repo, _, not_found_exc = self._get_repo_and_meta(profile_type)
        profile = await repo.get(profile_id)
        if profile is None:
            raise not_found_exc()

        skip = {"id", "created_at", "updated_at", "scenarios"}
        data = {
            col: getattr(profile, col)
            for col in profile.__mapper__.columns.keys()
            if col not in skip
        }
        data["name"] = f"{profile.name} (복사)"
        return await repo.create(**data)

    async def delete(self, profile_type: str, profile_id: UUID) -> None:
        repo, table_name, not_found_exc = self._get_repo_and_meta(profile_type)
        profile = await repo.get(profile_id)
        if profile is None:
            raise not_found_exc()

        if await self.scenario_repo.has_profile_reference(table_name, profile_id):
            raise ProfileInUseException(
                detail={"profile_type": profile_type, "profile_id": str(profile_id)}
            )

        await repo.delete(profile)
