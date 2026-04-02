from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.domain.enums import WorkloadType
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.workload_profile import (
    WorkloadProfileCreate,
    WorkloadProfileResponse,
    WorkloadProfileUpdate,
)
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profiles/workloads", tags=["workload-profiles"])
PROFILE_TYPE = "workload"


@router.post("", response_model=DataResponse[WorkloadProfileResponse], status_code=201)
async def create_workload_profile(
    body: WorkloadProfileCreate,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.create(PROFILE_TYPE, **body.model_dump())
    return DataResponse(data=WorkloadProfileResponse.model_validate(profile))


@router.get("", response_model=PaginatedResponse[WorkloadProfileResponse])
async def list_workload_profiles(
    workload_type: WorkloadType | None = None,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    filters = {"workload_type": workload_type} if workload_type else None
    items, total = await svc.list(PROFILE_TYPE, filters=filters, page=page, size=size)
    return PaginatedResponse(
        data=[WorkloadProfileResponse.model_validate(i) for i in items],
        meta=PaginationMeta(total=total, page=page, size=size),
    )


@router.get("/{profile_id}", response_model=DataResponse[WorkloadProfileResponse])
async def get_workload_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.get(PROFILE_TYPE, profile_id)
    return DataResponse(data=WorkloadProfileResponse.model_validate(profile))


@router.put("/{profile_id}", response_model=DataResponse[WorkloadProfileResponse])
async def update_workload_profile(
    profile_id: UUID,
    body: WorkloadProfileUpdate,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.update(PROFILE_TYPE, profile_id, **body.model_dump(exclude_unset=True))
    return DataResponse(data=WorkloadProfileResponse.model_validate(profile))


@router.post("/{profile_id}/clone", response_model=DataResponse[WorkloadProfileResponse], status_code=201)
async def clone_workload_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.clone(PROFILE_TYPE, profile_id)
    return DataResponse(data=WorkloadProfileResponse.model_validate(profile))


@router.delete("/{profile_id}", status_code=204)
async def delete_workload_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    await svc.delete(PROFILE_TYPE, profile_id)
