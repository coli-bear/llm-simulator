from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.domain.models.scenario import Scenario
from app.domain.models.simulation_result import SimulationResult
from app.domain.models.infra_profile import InfraProfile
from app.schemas.common import DataResponse
from app.schemas.dashboard import DashboardResponse, DriftScenarioItem, RecentResultItem

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DataResponse[DashboardResponse])
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    # 시나리오 수
    scenario_count = await db.scalar(select(func.count()).select_from(Scenario))

    # 시뮬레이션 결과 전체 (피드백 포함)
    stmt = (
        select(SimulationResult)
        .options(
            selectinload(SimulationResult.feedback_records),
            selectinload(SimulationResult.scenario).selectinload(Scenario.infra_profile),
        )
        .order_by(SimulationResult.predicted_at.desc())
    )
    results = (await db.execute(stmt)).scalars().all()

    simulation_count = len(results)

    drift_count = 0
    low_confidence_count = 0
    drift_scenarios: list[DriftScenarioItem] = []
    seen_drift_scenarios: set = set()

    recent_results: list[RecentResultItem] = []

    for r in results:
        has_drift = any(fb.drift_detected for fb in r.feedback_records)
        if has_drift:
            drift_count += 1
            if r.scenario_id not in seen_drift_scenarios:
                seen_drift_scenarios.add(r.scenario_id)
                drift_scenarios.append(DriftScenarioItem(
                    scenario_id=r.scenario_id,
                    scenario_name=r.scenario.name if r.scenario else "—",
                    result_id=r.id,
                ))

        if r.confidence_score is not None and r.confidence_score < 0.6:
            low_confidence_count += 1

        if len(recent_results) < 5:
            recent_results.append(RecentResultItem(
                result_id=r.id,
                scenario_id=r.scenario_id,
                scenario_name=r.scenario.name if r.scenario else "—",
                predicted_at=r.predicted_at,
                latency_p95_ms=r.latency_p95_ms,
                cost_per_hour=r.cost_per_hour,
                confidence_score=r.confidence_score,
                has_drift=has_drift,
                oom_risk=r.oom_risk,
                infra_currency=r.scenario.infra_profile.currency if r.scenario and r.scenario.infra_profile else 'USD',
            ))

    return DataResponse(data=DashboardResponse(
        scenario_count=scenario_count or 0,
        simulation_count=simulation_count,
        drift_count=drift_count,
        low_confidence_count=low_confidence_count,
        recent_results=recent_results,
        drift_scenarios=drift_scenarios,
    ))
