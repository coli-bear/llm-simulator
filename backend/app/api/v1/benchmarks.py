from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import BenchmarkRecordNotFoundException
from app.domain.enums import GpuType
from app.repositories.benchmark_repo import BenchmarkRepository
from app.schemas.benchmark_record import BenchmarkRecordCreate, BenchmarkRecordResponse
from app.schemas.common import DataResponse, PaginatedResponse, PaginationMeta

router = APIRouter(prefix="/benchmarks", tags=["benchmarks"])


@router.get("", response_model=PaginatedResponse[BenchmarkRecordResponse])
async def list_benchmarks(
    gpu_type: GpuType | None = None,
    model_family: str | None = None,
    page: int = Query(default=1, ge=1),
    size: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    repo = BenchmarkRepository(db)
    filters: dict = {}
    if gpu_type:
        filters["gpu_type"] = gpu_type
    if model_family:
        filters["model_family"] = model_family

    offset = (page - 1) * size
    items, total = await repo.list(filters=filters, offset=offset, limit=size)
    return PaginatedResponse(
        data=[BenchmarkRecordResponse.model_validate(i) for i in items],
        meta=PaginationMeta(total=total, page=page, size=size),
    )


@router.post("", response_model=DataResponse[BenchmarkRecordResponse], status_code=201)
async def create_benchmark(
    body: BenchmarkRecordCreate,
    db: AsyncSession = Depends(get_db),
):
    repo = BenchmarkRepository(db)
    record = await repo.create(**body.model_dump())
    return DataResponse(data=BenchmarkRecordResponse.model_validate(record))


@router.delete("/{benchmark_id}", status_code=204)
async def delete_benchmark(
    benchmark_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    repo = BenchmarkRepository(db)
    record = await repo.get(benchmark_id)
    if record is None:
        raise BenchmarkRecordNotFoundException()
    await repo.delete(record)
