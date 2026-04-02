from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.enums import ScenarioStatus
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.domain.enums import ObjectiveType
from app.schemas.scenario import ScenarioCreate, ScenarioDetailResponse, ScenarioResponse, ScenarioUpdate, ScenarioVersionResponse
from app.services.scenario_service import ScenarioService

router = APIRouter(prefix="/scenarios", tags=["scenarios"])


@router.post("", response_model=DataResponse[ScenarioResponse], status_code=201)
async def create_scenario(
    body: ScenarioCreate,
    db: AsyncSession = Depends(get_db),
):
    svc = ScenarioService(db)
    scenario = await svc.create(**body.model_dump())
    return DataResponse(data=ScenarioResponse.model_validate(scenario))


@router.get("", response_model=PaginatedResponse[ScenarioResponse])
async def list_scenarios(
    name: str | None = Query(default=None),
    status: ScenarioStatus | None = None,
    objective: ObjectiveType | None = None,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    svc = ScenarioService(db)
    items, total = await svc.search(
        name=name, objective=objective.value if objective else None,
        status=status.value if status else None,
        page=page, size=size,
    )
    return PaginatedResponse(
        data=[ScenarioResponse.model_validate(i) for i in items],
        meta=PaginationMeta(total=total, page=page, size=size),
    )


@router.get("/{scenario_id}", response_model=DataResponse[ScenarioDetailResponse])
async def get_scenario(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ScenarioService(db)
    scenario = await svc.get(scenario_id)
    return DataResponse(data=ScenarioDetailResponse.model_validate(scenario))


@router.put("/{scenario_id}", response_model=DataResponse[ScenarioResponse])
async def update_scenario(
    scenario_id: UUID,
    body: ScenarioUpdate,
    db: AsyncSession = Depends(get_db),
):
    svc = ScenarioService(db)
    scenario = await svc.update(scenario_id, **body.model_dump(exclude_unset=True))
    return DataResponse(data=ScenarioResponse.model_validate(scenario))


@router.delete("/{scenario_id}", status_code=204)
async def delete_scenario(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ScenarioService(db)
    await svc.delete(scenario_id)


@router.post("/{scenario_id}/clone", response_model=DataResponse[ScenarioResponse], status_code=201)
async def clone_scenario(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ScenarioService(db)
    scenario = await svc.clone(scenario_id)
    return DataResponse(data=ScenarioResponse.model_validate(scenario))


@router.get("/{scenario_id}/versions", response_model=DataResponse[list[ScenarioVersionResponse]])
async def list_scenario_versions(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ScenarioService(db)
    versions = await svc.list_versions(scenario_id)
    return DataResponse(data=[ScenarioVersionResponse.model_validate(v) for v in versions])
