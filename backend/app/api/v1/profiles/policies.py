from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta
from app.schemas.policy_profile import (
    PolicyProfileCreate,
    PolicyProfileResponse,
    PolicyProfileUpdate,
)
from app.services.profile_service import ProfileService

router = APIRouter(prefix="/profiles/policies", tags=["policy-profiles"])
PROFILE_TYPE = "policy"


@router.post("", response_model=DataResponse[PolicyProfileResponse], status_code=201)
async def create_policy_profile(
    body: PolicyProfileCreate,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.create(PROFILE_TYPE, **body.model_dump())
    return DataResponse(data=PolicyProfileResponse.model_validate(profile))


@router.get("", response_model=PaginatedResponse[PolicyProfileResponse])
async def list_policy_profiles(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    items, total = await svc.list(PROFILE_TYPE, page=page, size=size)
    return PaginatedResponse(
        data=[PolicyProfileResponse.model_validate(i) for i in items],
        meta=PaginationMeta(total=total, page=page, size=size),
    )


@router.get("/{profile_id}", response_model=DataResponse[PolicyProfileResponse])
async def get_policy_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.get(PROFILE_TYPE, profile_id)
    return DataResponse(data=PolicyProfileResponse.model_validate(profile))


@router.put("/{profile_id}", response_model=DataResponse[PolicyProfileResponse])
async def update_policy_profile(
    profile_id: UUID,
    body: PolicyProfileUpdate,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.update(PROFILE_TYPE, profile_id, **body.model_dump(exclude_unset=True))
    return DataResponse(data=PolicyProfileResponse.model_validate(profile))


@router.post("/{profile_id}/clone", response_model=DataResponse[PolicyProfileResponse], status_code=201)
async def clone_policy_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    profile = await svc.clone(PROFILE_TYPE, profile_id)
    return DataResponse(data=PolicyProfileResponse.model_validate(profile))


@router.delete("/{profile_id}", status_code=204)
async def delete_policy_profile(
    profile_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    svc = ProfileService(db)
    await svc.delete(PROFILE_TYPE, profile_id)
