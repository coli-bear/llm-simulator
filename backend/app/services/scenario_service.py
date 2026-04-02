from typing import Any, Sequence
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    InfraProfileNotFoundException,
    ModelProfileNotFoundException,
    PolicyProfileNotFoundException,
    ScenarioNotEditableException,
    ScenarioNotFoundException,
    WorkloadProfileNotFoundException,
)
from app.domain.enums import ScenarioStatus
from app.domain.validators.scenario_validator import validate_scenario_profiles
from app.repositories.infra_profile_repo import InfraProfileRepository
from app.repositories.model_profile_repo import ModelProfileRepository
from app.repositories.policy_profile_repo import PolicyProfileRepository
from app.repositories.scenario_repo import ScenarioRepository
from app.repositories.scenario_version_repo import ScenarioVersionRepository
from app.repositories.workload_profile_repo import WorkloadProfileRepository


class ScenarioService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.scenario_repo = ScenarioRepository(session)
        self.workload_repo = WorkloadProfileRepository(session)
        self.model_repo = ModelProfileRepository(session)
        self.infra_repo = InfraProfileRepository(session)
        self.policy_repo = PolicyProfileRepository(session)
        self.version_repo = ScenarioVersionRepository(session)

    async def _load_profiles(self, data: dict[str, Any]):
        workload = await self.workload_repo.get(data["workload_profile_id"])
        if workload is None:
            raise WorkloadProfileNotFoundException()
        model = await self.model_repo.get(data["model_profile_id"])
        if model is None:
            raise ModelProfileNotFoundException()
        infra = await self.infra_repo.get(data["infra_profile_id"])
        if infra is None:
            raise InfraProfileNotFoundException()
        policy = await self.policy_repo.get(data["policy_profile_id"])
        if policy is None:
            raise PolicyProfileNotFoundException()
        return workload, model, infra, policy

    async def _compute_changes(self, scenario, new_data: dict[str, Any]) -> list[dict]:
        """변경된 필드만 추출하여 사람이 읽기 좋은 형태로 반환"""
        changes = []

        LABEL_MAP = {
            "name": "시나리오 이름",
            "description": "설명",
            "objective": "최적화 목표",
            "sla_target_p95_ms": "SLA p95 목표 (ms)",
            "cost_limit_per_hour": "시간당 비용 한도 ($)",
            "workload_profile_id": "워크로드 프로파일",
            "model_profile_id": "모델 프로파일",
            "infra_profile_id": "인프라 프로파일",
            "policy_profile_id": "정책 프로파일",
        }

        # Profile name resolvers (for human-readable names)
        profile_resolvers = {
            "workload_profile_id": self.workload_repo,
            "model_profile_id": self.model_repo,
            "infra_profile_id": self.infra_repo,
            "policy_profile_id": self.policy_repo,
        }

        for field, label in LABEL_MAP.items():
            if field not in new_data:
                continue
            old_raw = getattr(scenario, field)
            new_raw = new_data[field]
            if new_raw is None or old_raw == new_raw:
                continue

            old_str = str(old_raw) if old_raw is not None else "—"
            new_str = str(new_raw)

            # For profile IDs, resolve to names
            if field in profile_resolvers:
                repo = profile_resolvers[field]
                old_profile = await repo.get(old_raw)
                new_profile = await repo.get(new_raw)
                old_str = old_profile.name if old_profile else old_str
                new_str = new_profile.name if new_profile else new_str
            elif field == "sla_target_p95_ms":
                old_str = f"{old_raw}ms" if old_raw is not None else "—"
                new_str = f"{new_raw}ms"
            elif field == "cost_limit_per_hour":
                old_str = f"${old_raw}/hr" if old_raw is not None else "—"
                new_str = f"${new_raw}/hr"

            changes.append({
                "field": field,
                "label": label,
                "old_value": old_str,
                "new_value": new_str,
            })

        return changes

    async def create(self, **data: Any):
        _workload, model, infra, policy = await self._load_profiles(data)
        validate_scenario_profiles(model, infra, policy)
        scenario = await self.scenario_repo.create(**data)
        # v1 스냅샷 저장
        await self.version_repo.create(
            scenario_id=scenario.id,
            version=1,
            name=scenario.name,
            description=scenario.description,
            workload_profile_id=scenario.workload_profile_id,
            model_profile_id=scenario.model_profile_id,
            infra_profile_id=scenario.infra_profile_id,
            policy_profile_id=scenario.policy_profile_id,
            objective=scenario.objective,
            sla_target_p95_ms=scenario.sla_target_p95_ms,
            cost_limit_per_hour=scenario.cost_limit_per_hour,
            changes=None,
        )
        return scenario

    async def get(self, scenario_id: UUID):
        scenario = await self.scenario_repo.get_with_profiles(scenario_id)
        if scenario is None:
            raise ScenarioNotFoundException()
        return scenario

    async def list(self, filters=None, page=1, size=20) -> tuple[Sequence, int]:
        offset = (page - 1) * size
        return await self.scenario_repo.list(filters=filters, offset=offset, limit=size)

    async def search(
        self,
        name: str | None = None,
        objective: str | None = None,
        status: str | None = None,
        page: int = 1,
        size: int = 20,
    ) -> tuple[Sequence, int]:
        offset = (page - 1) * size
        return await self.scenario_repo.search(
            name=name, objective=objective, status=status,
            offset=offset, limit=size,
        )

    async def update(self, scenario_id: UUID, **data: Any):
        scenario = await self.scenario_repo.get(scenario_id)
        if scenario is None:
            raise ScenarioNotFoundException()
        if scenario.status == ScenarioStatus.RUNNING:
            raise ScenarioNotEditableException()

        profile_ids_changed = any(
            key in data and data[key] is not None
            for key in ("workload_profile_id", "model_profile_id", "infra_profile_id", "policy_profile_id")
        )
        if profile_ids_changed:
            merged = {
                "workload_profile_id": data.get("workload_profile_id") or scenario.workload_profile_id,
                "model_profile_id": data.get("model_profile_id") or scenario.model_profile_id,
                "infra_profile_id": data.get("infra_profile_id") or scenario.infra_profile_id,
                "policy_profile_id": data.get("policy_profile_id") or scenario.policy_profile_id,
            }
            _workload, model, infra, policy = await self._load_profiles(merged)
            validate_scenario_profiles(model, infra, policy)

        # 변경 사항 계산
        changes = await self._compute_changes(scenario, data)
        new_version = scenario.version + 1

        # 새 버전 스냅샷 저장 (변경 후 상태)
        await self.version_repo.create(
            scenario_id=scenario.id,
            version=new_version,
            name=data.get("name") or scenario.name,
            description=data.get("description") if "description" in data else scenario.description,
            workload_profile_id=data.get("workload_profile_id") or scenario.workload_profile_id,
            model_profile_id=data.get("model_profile_id") or scenario.model_profile_id,
            infra_profile_id=data.get("infra_profile_id") or scenario.infra_profile_id,
            policy_profile_id=data.get("policy_profile_id") or scenario.policy_profile_id,
            objective=data.get("objective") or scenario.objective,
            sla_target_p95_ms=data.get("sla_target_p95_ms") if "sla_target_p95_ms" in data else scenario.sla_target_p95_ms,
            cost_limit_per_hour=data.get("cost_limit_per_hour") if "cost_limit_per_hour" in data else scenario.cost_limit_per_hour,
            changes=changes if changes else None,
        )

        # version 증가 포함하여 업데이트 (nullable 필드 직접 처리)
        data["version"] = new_version
        nullable_fields = {"description", "sla_target_p95_ms", "cost_limit_per_hour"}
        for key, value in data.items():
            if hasattr(scenario, key):
                if value is not None or key in nullable_fields:
                    setattr(scenario, key, value)
        await self.session.flush()
        await self.session.refresh(scenario)
        return scenario

    async def clone(self, scenario_id: UUID):
        scenario = await self.scenario_repo.get(scenario_id)
        if scenario is None:
            raise ScenarioNotFoundException()
        cloned = await self.scenario_repo.create(
            name=f"{scenario.name} (복사)",
            description=scenario.description,
            workload_profile_id=scenario.workload_profile_id,
            model_profile_id=scenario.model_profile_id,
            infra_profile_id=scenario.infra_profile_id,
            policy_profile_id=scenario.policy_profile_id,
            objective=scenario.objective,
            sla_target_p95_ms=scenario.sla_target_p95_ms,
            cost_limit_per_hour=scenario.cost_limit_per_hour,
        )
        await self.version_repo.create(
            scenario_id=cloned.id,
            version=1,
            name=cloned.name,
            description=cloned.description,
            workload_profile_id=cloned.workload_profile_id,
            model_profile_id=cloned.model_profile_id,
            infra_profile_id=cloned.infra_profile_id,
            policy_profile_id=cloned.policy_profile_id,
            objective=cloned.objective,
            sla_target_p95_ms=cloned.sla_target_p95_ms,
            cost_limit_per_hour=cloned.cost_limit_per_hour,
            changes=None,
        )
        return cloned

    async def delete(self, scenario_id: UUID) -> None:
        scenario = await self.scenario_repo.get(scenario_id)
        if scenario is None:
            raise ScenarioNotFoundException()
        if scenario.status == ScenarioStatus.RUNNING:
            raise ScenarioNotEditableException(message="RUNNING 상태의 시나리오는 삭제할 수 없습니다.")
        await self.scenario_repo.delete(scenario)

    async def list_versions(self, scenario_id: UUID):
        scenario = await self.scenario_repo.get(scenario_id)
        if scenario is None:
            raise ScenarioNotFoundException()
        return await self.version_repo.list_by_scenario(scenario_id)
