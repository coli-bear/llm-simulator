from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ScenarioNotFoundException
from app.repositories.scenario_repo import ScenarioRepository
from app.repositories.simulation_result_repo import SimulationResultRepository
from app.schemas.common import DataResponse
from app.schemas.comparison import BestBy, ComparisonRequest, ComparisonResponse, ScenarioComparisonItem

router = APIRouter(prefix="/comparisons", tags=["comparisons"])


@router.post("", response_model=DataResponse[ComparisonResponse])
async def compare_scenarios(
    body: ComparisonRequest,
    db: AsyncSession = Depends(get_db),
):
    scenario_repo = ScenarioRepository(db)
    result_repo = SimulationResultRepository(db)

    items: list[ScenarioComparisonItem] = []

    for scenario_id in body.scenario_ids:
        scenario = await scenario_repo.get(scenario_id)
        if scenario is None:
            raise ScenarioNotFoundException(
                message=f"시나리오를 찾을 수 없습니다: {scenario_id}"
            )

        latest = await result_repo.get_latest_by_scenario(scenario_id)

        items.append(
            ScenarioComparisonItem(
                scenario_id=scenario.id,
                scenario_name=scenario.name,
                latency_p95_ms=latest.latency_p95_ms if latest else None,
                throughput_rps=latest.throughput_rps if latest else None,
                cost_per_hour=latest.cost_per_hour if latest else None,
                gpu_utilization_pct=latest.gpu_utilization_pct if latest else None,
                sla_violation_probability=latest.sla_violation_probability if latest else None,
                oom_risk=latest.oom_risk if latest else None,
            )
        )

    best_by = _compute_best_by(items)

    return DataResponse(
        data=ComparisonResponse(
            comparison_name=body.name,
            scenarios=items,
            best_by=best_by,
        )
    )


def _compute_best_by(items: list[ScenarioComparisonItem]) -> BestBy:
    with_cost = [(i.cost_per_hour, i.scenario_id) for i in items if i.cost_per_hour is not None]
    with_latency = [(i.latency_p95_ms, i.scenario_id) for i in items if i.latency_p95_ms is not None]
    with_sla = [
        (i.sla_violation_probability, i.scenario_id)
        for i in items
        if i.sla_violation_probability is not None
    ]

    return BestBy(
        cost=min(with_cost)[1] if with_cost else None,
        latency=min(with_latency)[1] if with_latency else None,
        sla_safety=min(with_sla)[1] if with_sla else None,
    )
