import math
from dataclasses import dataclass
from types import SimpleNamespace

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import ObjectiveType, RecommendationType
from app.domain.models.benchmark_record import BenchmarkRecord
from app.domain.models.recommendation import Recommendation
from app.domain.models.scenario import Scenario
from app.domain.models.simulation_result import SimulationResult
from app.engine.queueing.mmc_model import MMCModel
from app.engine.rules.rule_engine import RuleEngine


@dataclass
class _Candidate:
    batch_size: int
    replica_min: int
    hpa_threshold: float
    latency_p95_ms: float
    cost_per_hour: float
    sla_violation_prob: float


class RecommendationEngine:
    async def generate(
        self,
        session: AsyncSession,
        scenario: Scenario,
        sim_result: SimulationResult,
        benchmarks: list[BenchmarkRecord],
        infra_cost_per_hour: float,
        gpu_count_per_node: int,
    ) -> list[Recommendation]:
        workload = scenario.workload_profile
        model = scenario.model_profile
        infra = scenario.infra_profile
        policy = scenario.policy_profile

        cur_batch = policy.batch_size
        batch_candidates = sorted({max(1, cur_batch // 2), cur_batch, cur_batch * 2})
        replica_candidates = sorted({
            max(1, policy.replica_min - 1),
            policy.replica_min,
            policy.replica_min + 1,
            policy.replica_min + 2,
        })
        hpa_candidates = [60.0, 70.0, 75.0, 80.0, 85.0]

        rule_engine = RuleEngine()
        mmc = MMCModel()
        candidates: list[_Candidate] = []

        for batch_size in batch_candidates:
            for replica_min in replica_candidates:
                if replica_min < 1 or replica_min > policy.replica_max:
                    continue
                for hpa_threshold in hpa_candidates:
                    mock_policy = SimpleNamespace(
                        batch_size=batch_size,
                        replica_min=replica_min,
                        replica_max=policy.replica_max,
                        hpa_threshold=hpa_threshold,
                        concurrency_per_replica=policy.concurrency_per_replica,
                        scale_up_cooldown_sec=policy.scale_up_cooldown_sec,
                    )
                    try:
                        rule = rule_engine.predict(workload, model, infra, mock_policy, benchmarks)
                        svc_rate = rule.base_throughput_rps / max(1, policy.concurrency_per_replica)
                        q = mmc.predict(
                            request_rate_rps=workload.request_rate_rps,
                            replica_min=replica_min,
                            replica_max=policy.replica_max,
                            concurrency_per_replica=policy.concurrency_per_replica,
                            hpa_threshold=hpa_threshold,
                            scale_up_cooldown_sec=policy.scale_up_cooldown_sec,
                            service_rate_per_worker=svc_rate,
                            base_latency_ms=rule.base_latency_p95_ms,
                        )
                        cost = self._quick_cost(
                            infra_cost_per_hour, gpu_count_per_node,
                            replica_min, policy.replica_max, q.utilization_rho, q.throughput_rps,
                        )
                        sla_prob = self._sla_prob(q.latency_p95_ms, scenario.sla_target_p95_ms)
                        candidates.append(_Candidate(
                            batch_size=batch_size,
                            replica_min=replica_min,
                            hpa_threshold=hpa_threshold,
                            latency_p95_ms=q.latency_p95_ms,
                            cost_per_hour=cost,
                            sla_violation_prob=sla_prob,
                        ))
                    except Exception:
                        continue

        if not candidates:
            return []

        pareto = self._pareto_filter(candidates)

        recommendations: list[Recommendation] = []
        objectives = [
            (ObjectiveType.COST_MINIMIZE, RecommendationType.COST_MINIMIZE),
            (ObjectiveType.PERF_MAXIMIZE, RecommendationType.PERF_MAXIMIZE),
            (ObjectiveType.BALANCED, RecommendationType.BALANCED),
            (ObjectiveType.SLA_FIRST, RecommendationType.SLA_FIRST),
        ]

        for obj, rec_type in objectives:
            ranked = self._rank(pareto, obj, scenario)
            if not ranked:
                continue
            best = ranked[0]

            improvement = {
                "latency_p95_delta_ms": round(best.latency_p95_ms - (sim_result.latency_p95_ms or 0), 2),
                "cost_delta_per_hour": round(best.cost_per_hour - (sim_result.cost_per_hour or 0), 4),
            }
            rationale = self._build_rationale(obj, best, sim_result)

            rec = Recommendation(
                simulation_result_id=sim_result.id,
                recommendation_type=rec_type,
                recommended_batch_size=best.batch_size,
                recommended_replica_count=best.replica_min,
                recommended_hpa_threshold=best.hpa_threshold,
                recommended_mig_profile=None,
                expected_improvement=improvement,
                rationale=rationale,
                rank=1,
            )
            session.add(rec)
            recommendations.append(rec)

        await session.flush()
        return recommendations

    # ── helpers ──────────────────────────────────────────────────────────────

    def _quick_cost(
        self,
        infra_cost_per_hour: float,
        gpu_count_per_node: int,
        replica_min: int,
        replica_max: int,
        rho: float,
        throughput_rps: float,
    ) -> float:
        scaling_ratio = min(1.0, max(0.0, (rho - 0.5) / 0.4))
        active_replica = replica_min + (replica_max - replica_min) * scaling_ratio
        cost_per_replica = infra_cost_per_hour / max(1, gpu_count_per_node)
        return round(active_replica * cost_per_replica, 4)

    def _sla_prob(self, p95: float, sla_target: int | None) -> float:
        if sla_target is None:
            return 0.05
        ratio = p95 / max(1.0, sla_target)
        if ratio <= 0.7:
            return 0.02
        elif ratio <= 0.9:
            return 0.05
        elif ratio <= 1.0:
            return 0.15
        elif ratio <= 1.2:
            return 0.40
        elif ratio <= 1.5:
            return 0.70
        return 0.95

    def _pareto_filter(self, candidates: list[_Candidate]) -> list[_Candidate]:
        """latency_p95_ms, cost_per_hour 두 지표 기준 Pareto optimal 추출."""
        pareto = []
        for c in candidates:
            dominated = any(
                other.latency_p95_ms <= c.latency_p95_ms
                and other.cost_per_hour <= c.cost_per_hour
                and (other.latency_p95_ms < c.latency_p95_ms or other.cost_per_hour < c.cost_per_hour)
                for other in candidates
                if other is not c
            )
            if not dominated:
                pareto.append(c)
        return pareto if pareto else candidates[:5]

    def _rank(
        self, candidates: list[_Candidate], obj: ObjectiveType, scenario: Scenario
    ) -> list[_Candidate]:
        if obj == ObjectiveType.COST_MINIMIZE:
            filtered = [c for c in candidates if c.sla_violation_prob < 0.10]
            return sorted(filtered or candidates, key=lambda c: c.cost_per_hour)
        elif obj == ObjectiveType.PERF_MAXIMIZE:
            return sorted(candidates, key=lambda c: c.latency_p95_ms)
        elif obj == ObjectiveType.SLA_FIRST:
            return sorted(candidates, key=lambda c: c.sla_violation_prob)
        else:  # BALANCED
            sla_target = scenario.sla_target_p95_ms or 500
            cost_limit = scenario.cost_limit_per_hour or max(c.cost_per_hour for c in candidates)

            def balanced_score(c: _Candidate) -> float:
                lat_norm = c.latency_p95_ms / max(1.0, sla_target)
                cost_norm = c.cost_per_hour / max(0.001, cost_limit)
                return lat_norm * 0.5 + cost_norm * 0.5

            return sorted(candidates, key=balanced_score)

    def _build_rationale(
        self, obj: ObjectiveType, best: _Candidate, sim_result: SimulationResult
    ) -> str:
        base_lat = sim_result.latency_p95_ms or 0
        base_cost = sim_result.cost_per_hour or 0

        lat_delta = best.latency_p95_ms - base_lat
        cost_delta = best.cost_per_hour - base_cost

        direction_lat = "개선" if lat_delta < 0 else "악화"
        direction_cost = "절감" if cost_delta < 0 else "증가"

        lines = [
            f"[{obj.value}] batch_size={best.batch_size}, replica_min={best.replica_min}, "
            f"hpa_threshold={best.hpa_threshold}%",
            f"p95 latency: {base_lat:.0f}ms → {best.latency_p95_ms:.0f}ms ({abs(lat_delta):.0f}ms {direction_lat})",
            f"시간당 비용: ${base_cost:.3f} → ${best.cost_per_hour:.3f} (${abs(cost_delta):.3f} {direction_cost})",
            f"SLA 위반 확률: {best.sla_violation_prob * 100:.1f}%",
        ]
        return "\n".join(lines)
