from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.enums import GpuType
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.infra_profile import (
    InfraProfileCreate,
    InfraProfileResponse,
    InfraProfileUpdate,
)
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profiles/infra", tags=["infra-profiles"])
PROFILE_TYPE = "infra"


@router.post("", response_model=DataResponse[InfraProfileResponse], status_code=201)
async def create_infra_profile(
    body: InfraProfileCreate,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.create(PROFILE_TYPE, **body.model_dump())
    return DataResponse(data=InfraProfileResponse.model_validate(profile))


@router.get("", response_model=PaginatedResponse[InfraProfileResponse])
async def list_infra_profiles(
    gpu_type: GpuType | None = None,
    mig_enabled: bool | None = None,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    filters = {}
    if gpu_type:
        filters["gpu_type"] = gpu_type
    if mig_enabled is not None:
        filters["mig_enabled"] = mig_enabled
    items, total = await svc.list(PROFILE_TYPE, filters=filters or None, page=page, size=size)
    return PaginatedResponse(
        data=[InfraProfileResponse.model_validate(i) for i in items],
        meta=PaginationMeta(total=total, page=page, size=size),
    )


@router.get("/{profile_id}", response_model=DataResponse[InfraProfileResponse])
async def get_infra_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.get(PROFILE_TYPE, profile_id)
    return DataResponse(data=InfraProfileResponse.model_validate(profile))


@router.put("/{profile_id}", response_model=DataResponse[InfraProfileResponse])
async def update_infra_profile(
    profile_id: UUID,
    body: InfraProfileUpdate,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.update(PROFILE_TYPE, profile_id, **body.model_dump(exclude_unset=True))
    return DataResponse(data=InfraProfileResponse.model_validate(profile))


@router.post("/{profile_id}/clone", response_model=DataResponse[InfraProfileResponse], status_code=201)
async def clone_infra_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.clone(PROFILE_TYPE, profile_id)
    return DataResponse(data=InfraProfileResponse.model_validate(profile))


@router.delete("/{profile_id}", status_code=204)
async def delete_infra_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    await svc.delete(PROFILE_TYPE, profile_id)
