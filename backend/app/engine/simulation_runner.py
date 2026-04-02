import math
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ScenarioNotFoundException,
    SimulationFailedException,
    ValidationException,
)
from app.domain.enums import ScenarioStatus
from app.domain.models.recommendation import Recommendation
from app.domain.models.simulation_result import SimulationResult
from app.engine.queueing.mmc_model import MMCModel
from app.engine.recommendation.recommendation_engine import RecommendationEngine
from app.engine.rules.pre_validator import PreValidator
from app.engine.rules.risk_analyzer import RiskAnalyzer
from app.engine.rules.rule_engine import RuleEngine
from app.repositories.scenario_repo import ScenarioRepository
from app.repositories.simulation_result_repo import SimulationResultRepository

ENGINE_VERSION = "0.1.0"


class SimulationRunner:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.scenario_repo = ScenarioRepository(session)
        self.result_repo = SimulationResultRepository(session)

    async def run(self, scenario_id: UUID) -> tuple[SimulationResult, list[Recommendation]]:
        # 1. 시나리오 + 프로파일 로드
        scenario = await self.scenario_repo.get_with_profiles(scenario_id)
        if scenario is None:
            raise ScenarioNotFoundException()

        workload = scenario.workload_profile
        model = scenario.model_profile
        infra = scenario.infra_profile
        policy = scenario.policy_profile

        await self.scenario_repo.update(scenario, status=ScenarioStatus.RUNNING)

        try:
            # 2. 사전 검증
            pre_result = await PreValidator(self.session).validate(workload, model, infra, policy)

            # 3. Rule Engine
            rule_result = RuleEngine().predict(workload, model, infra, policy, pre_result.benchmark_records)

            # 4. M/M/c Queueing Model
            # μ = 단일 worker가 처리할 수 있는 RPS
            service_rate_per_worker = rule_result.base_throughput_rps / max(1, policy.concurrency_per_replica)
            queueing_result = MMCModel().predict(
                request_rate_rps=workload.request_rate_rps,
                replica_min=policy.replica_min,
                replica_max=policy.replica_max,
                concurrency_per_replica=policy.concurrency_per_replica,
                hpa_threshold=policy.hpa_threshold,
                scale_up_cooldown_sec=policy.scale_up_cooldown_sec,
                service_rate_per_worker=service_rate_per_worker,
                base_latency_ms=rule_result.base_latency_p95_ms,
            )

            # 5. 리스크 분석
            risk_result = RiskAnalyzer().analyze(
                rule=rule_result,
                queueing=queueing_result,
                burstiness=workload.burstiness,
                sla_target_p95_ms=scenario.sla_target_p95_ms,
                scale_up_cooldown_sec=policy.scale_up_cooldown_sec,
            )

            # 6. 비용 추정
            cost = self._calculate_cost(infra, policy, queueing_result, service_rate_per_worker)

            # 7. 신뢰도 점수
            confidence = self._calculate_confidence(
                benchmark_count=pre_result.benchmark_count,
                batch_size=policy.batch_size,
                min_batch=pre_result.min_batch_size,
                max_batch=pre_result.max_batch_size,
                rho=queueing_result.utilization_rho,
            )

            # 8. SimulationResult 저장
            sim_result = await self.result_repo.create(
                scenario_id=scenario.id,
                engine_version=ENGINE_VERSION,
                latency_p50_ms=queueing_result.latency_p50_ms,
                latency_p95_ms=queueing_result.latency_p95_ms,
                latency_p99_ms=queueing_result.latency_p99_ms,
                throughput_rps=queueing_result.throughput_rps,
                queue_wait_ms=queueing_result.queue_wait_ms,
                scaling_response_sec=queueing_result.scaling_response_sec,
                gpu_utilization_pct=rule_result.gpu_utilization_pct,
                gpu_memory_usage_pct=rule_result.gpu_memory_usage_pct,
                cpu_utilization_pct=rule_result.cpu_utilization_pct,
                memory_pressure_pct=None,
                cost_per_hour=cost["cost_per_hour"],
                cost_per_request=cost["cost_per_request"],
                over_provisioning_cost=cost["over_provisioning_cost"],
                oom_risk=risk_result.oom_risk,
                sla_violation_probability=risk_result.sla_violation_probability,
                scaling_miss_risk=risk_result.scaling_miss_risk,
                instability_risk=risk_result.instability_risk,
                bottlenecks=risk_result.bottlenecks,
                confidence_score=confidence,
                scenario_version=scenario.version,
            )

            # 9. 추천 생성
            recommendations = await RecommendationEngine().generate(
                session=self.session,
                scenario=scenario,
                sim_result=sim_result,
                benchmarks=pre_result.benchmark_records,
                infra_cost_per_hour=infra.cost_per_hour,
                gpu_count_per_node=infra.gpu_count_per_node,
            )

            await self.scenario_repo.update(scenario, status=ScenarioStatus.COMPLETED)
            return sim_result, recommendations

        except (ValidationException, ScenarioNotFoundException):
            await self.scenario_repo.update(scenario, status=ScenarioStatus.FAILED)
            raise
        except Exception as e:
            await self.scenario_repo.update(scenario, status=ScenarioStatus.FAILED)
            raise SimulationFailedException(detail=str(e)) from e

    # ── 비용 추정 ─────────────────────────────────────────────────────────────

    def _calculate_cost(self, infra, policy, q, service_rate_per_worker: float) -> dict:
        rho = q.utilization_rho
        scaling_ratio = min(1.0, max(0.0, (rho - 0.5) / 0.4))
        active_replica = policy.replica_min + (policy.replica_max - policy.replica_min) * scaling_ratio

        cost_per_replica_hour = infra.cost_per_hour / max(1, infra.gpu_count_per_node)
        cost_per_hour = active_replica * cost_per_replica_hour

        throughput = q.throughput_rps
        cost_per_request = cost_per_hour / (throughput * 3600) if throughput > 0 else 0.0

        required_replica = math.ceil(
            policy.replica_min * rho
        ) if rho > 0 else 1
        required_replica = max(1, required_replica)
        over_prov = (
            max(0.0, active_replica - required_replica)
            * cost_per_replica_hour
            * max(0.0, 1 - rho)
        )

        return {
            "cost_per_hour": round(cost_per_hour, 4),
            "cost_per_request": round(cost_per_request, 8),
            "over_provisioning_cost": round(over_prov, 4),
        }

    # ── 신뢰도 점수 ───────────────────────────────────────────────────────────

    def _calculate_confidence(
        self,
        benchmark_count: int,
        batch_size: int,
        min_batch: int | None,
        max_batch: int | None,
        rho: float,
    ) -> float:
        score = 1.0

        if benchmark_count < 3:
            score -= 0.4
        elif benchmark_count < 10:
            score -= 0.2

        if min_batch is not None and max_batch is not None:
            if not (min_batch <= batch_size <= max_batch):
                score -= 0.15

        if rho > 0.9:
            score -= 0.10

        return round(max(0.1, min(1.0, score)), 3)
