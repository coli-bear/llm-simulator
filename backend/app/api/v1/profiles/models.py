from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.enums import RuntimeEngine
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.model_profile import (
    ModelProfileCreate,
    ModelProfileResponse,
    ModelProfileUpdate,
)
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profiles/models", tags=["model-profiles"])
PROFILE_TYPE = "model"


@router.post("", response_model=DataResponse[ModelProfileResponse], status_code=201)
async def create_model_profile(
    body: ModelProfileCreate,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.create(PROFILE_TYPE, **body.model_dump())
    return DataResponse(data=ModelProfileResponse.model_validate(profile))


@router.get("", response_model=PaginatedResponse[ModelProfileResponse])
async def list_model_profiles(
    model_family: str | None = None,
    runtime_engine: RuntimeEngine | None = None,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    filters = {}
    if model_family:
        filters["model_family"] = model_family
    if runtime_engine:
        filters["runtime_engine"] = runtime_engine
    items, total = await svc.list(PROFILE_TYPE, filters=filters or None, page=page, size=size)
    return PaginatedResponse(
        data=[ModelProfileResponse.model_validate(i) for i in items],
        meta=PaginationMeta(total=total, page=page, size=size),
    )


@router.get("/{profile_id}", response_model=DataResponse[ModelProfileResponse])
async def get_model_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.get(PROFILE_TYPE, profile_id)
    return DataResponse(data=ModelProfileResponse.model_validate(profile))


@router.put("/{profile_id}", response_model=DataResponse[ModelProfileResponse])
async def update_model_profile(
    profile_id: UUID,
    body: ModelProfileUpdate,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.update(PROFILE_TYPE, profile_id, **body.model_dump(exclude_unset=True))
    return DataResponse(data=ModelProfileResponse.model_validate(profile))


@router.post("/{profile_id}/clone", response_model=DataResponse[ModelProfileResponse], status_code=201)
async def clone_model_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.clone(PROFILE_TYPE, profile_id)
    return DataResponse(data=ModelProfileResponse.model_validate(profile))


@router.delete("/{profile_id}", status_code=204)
async def delete_model_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    await svc.delete(PROFILE_TYPE, profile_id)
