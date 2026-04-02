from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import SimulationResultNotFoundException
from app.repositories.simulation_result_repo import SimulationResultRepository
from app.repositories.feedback_repo import FeedbackRepository
from app.schemas.common import DataResponse
from app.schemas.simulation_result import (
    SimulateResponse,
    SimulationResultResponse,
    SimulationResultSummary,
    RecommendationResponse,
    MemoUpdate,
)
from app.schemas.feedback_record import FeedbackRecordCreate, FeedbackRecordResponse
from app.engine.simulation_runner import SimulationRunner

router = APIRouter(tags=["simulations"])


@router.post(
    "/scenarios/{scenario_id}/simulate",
    response_model=DataResponse[SimulateResponse],
    status_code=201,
)
async def run_simulation(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    runner = SimulationRunner(db)
    sim_result, recommendations = await runner.run(scenario_id)

    return DataResponse(
        data=SimulateResponse(
            simulation_result=SimulationResultResponse.from_orm(sim_result),
            recommendations=[
                RecommendationResponse.model_validate(r) for r in recommendations
            ],
        )
    )


@router.get(
    "/scenarios/{scenario_id}/results",
    response_model=DataResponse[list[SimulationResultSummary]],
)
async def list_simulation_results(
    scenario_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    repo = SimulationResultRepository(db)
    results = await repo.list_by_scenario(scenario_id)
    summaries = [
        SimulationResultSummary(
            id=r.id,
            predicted_at=r.predicted_at,
            latency_p95_ms=r.latency_p95_ms,
            sla_violation_probability=r.sla_violation_probability,
            cost_per_hour=r.cost_per_hour,
            confidence_score=r.confidence_score,
            scenario_version=r.scenario_version,
            has_drift=any(fb.drift_detected for fb in r.feedback_records),
            memo=r.memo,
            infra_currency=r.scenario.infra_profile.currency if r.scenario and r.scenario.infra_profile else 'USD',
        )
        for r in results
    ]
    return DataResponse(data=summaries)


@router.get(
    "/results/{result_id}",
    response_model=DataResponse[SimulateResponse],
)
async def get_simulation_result(
    result_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    repo = SimulationResultRepository(db)
    sim_result = await repo.get_with_recommendations(result_id)
    if sim_result is None:
        raise SimulationResultNotFoundException()

    return DataResponse(
        data=SimulateResponse(
            simulation_result=SimulationResultResponse.from_orm(sim_result),
            recommendations=[
                RecommendationResponse.model_validate(r) for r in sim_result.recommendations
            ],
        )
    )


@router.patch(
    "/results/{result_id}/memo",
    response_model=DataResponse[SimulationResultResponse],
)
async def update_memo(
    result_id: UUID,
    body: MemoUpdate,
    db: AsyncSession = Depends(get_db),
):
    repo = SimulationResultRepository(db)
    sim_result = await repo.get(result_id)
    if sim_result is None:
        raise SimulationResultNotFoundException()
    sim_result.memo = body.memo
    await db.flush()
    await db.refresh(sim_result)
    return DataResponse(data=SimulationResultResponse.from_orm(sim_result))


@router.post(
    "/simulations/{result_id}/feedback",
    response_model=DataResponse[FeedbackRecordResponse],
    status_code=201,
)
async def create_feedback(
    result_id: UUID,
    body: FeedbackRecordCreate,
    db: AsyncSession = Depends(get_db),
):
    sim_repo = SimulationResultRepository(db)
    sim_result = await sim_repo.get(result_id)
    if sim_result is None:
        raise SimulationResultNotFoundException()

    # 오차율 자동 계산
    latency_error_pct: float | None = None
    throughput_error_pct: float | None = None

    if body.actual_latency_p95_ms is not None and sim_result.latency_p95_ms:
        latency_error_pct = abs(body.actual_latency_p95_ms - sim_result.latency_p95_ms) / sim_result.latency_p95_ms * 100

    if body.actual_throughput_rps is not None and sim_result.throughput_rps:
        throughput_error_pct = abs(body.actual_throughput_rps - sim_result.throughput_rps) / sim_result.throughput_rps * 100

    drift_detected = (
        (latency_error_pct is not None and latency_error_pct > 20)
        or (throughput_error_pct is not None and throughput_error_pct > 20)
    )

    fb_repo = FeedbackRepository(db)
    record = await fb_repo.create(
        simulation_result_id=result_id,
        actual_latency_p95_ms=body.actual_latency_p95_ms,
        actual_throughput_rps=body.actual_throughput_rps,
        actual_gpu_util_pct=body.actual_gpu_util_pct,
        actual_cost_per_hour=body.actual_cost_per_hour,
        latency_error_pct=latency_error_pct,
        throughput_error_pct=throughput_error_pct,
        sla_violated=body.sla_violated,
        drift_detected=drift_detected,
        source=body.source,
    )
    return DataResponse(data=FeedbackRecordResponse.model_validate(record))


@router.get(
    "/simulations/{result_id}/feedback",
    response_model=DataResponse[list[FeedbackRecordResponse]],
)
async def list_feedback(
    result_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    sim_repo = SimulationResultRepository(db)
    if await sim_repo.get(result_id) is None:
        raise SimulationResultNotFoundException()

    fb_repo = FeedbackRepository(db)
    records = await fb_repo.get_by_simulation_result(result_id)
    return DataResponse(data=[FeedbackRecordResponse.model_validate(r) for r in records])
