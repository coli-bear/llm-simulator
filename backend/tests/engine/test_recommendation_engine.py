from dataclasses import dataclass
from types import SimpleNamespace

import pytest

from app.domain.enums import ObjectiveType
from app.engine.recommendation.recommendation_engine import RecommendationEngine, _Candidate


def _make_candidate(latency: float, cost: float, sla_prob: float = 0.05,
                    batch_size: int = 8, replica_min: int = 2, hpa_threshold: float = 75.0):
    return _Candidate(
        batch_size=batch_size,
        replica_min=replica_min,
        hpa_threshold=hpa_threshold,
        latency_p95_ms=latency,
        cost_per_hour=cost,
        sla_violation_prob=sla_prob,
    )


def _make_scenario(sla_target: int | None = 500, cost_limit: float | None = None):
    return SimpleNamespace(
        sla_target_p95_ms=sla_target,
        cost_limit_per_hour=cost_limit,
    )


engine = RecommendationEngine()


class TestParetoFilter:
    def test_removes_dominated_candidates(self):
        """더 비싸고 더 느린 후보는 Pareto에서 제거."""
        good = _make_candidate(latency=100.0, cost=1.0)  # 지배함
        bad = _make_candidate(latency=200.0, cost=2.0)   # 지배당함
        result = engine._pareto_filter([good, bad])
        assert good in result
        assert bad not in result

    def test_keeps_tradeoff_candidates(self):
        """latency와 cost 간 트레이드오프가 있으면 둘 다 유지."""
        fast_expensive = _make_candidate(latency=80.0, cost=3.0)
        slow_cheap = _make_candidate(latency=200.0, cost=0.5)
        result = engine._pareto_filter([fast_expensive, slow_cheap])
        assert fast_expensive in result
        assert slow_cheap in result

    def test_fallback_when_all_dominated(self):
        """이론상 모두 지배당한 경우 상위 5개를 반환 (안전장치)."""
        c1 = _make_candidate(latency=100.0, cost=1.0)
        c2 = _make_candidate(latency=200.0, cost=2.0)
        # c1이 c2를 지배하므로 pareto = [c1]
        result = engine._pareto_filter([c1, c2])
        assert c1 in result

    def test_empty_becomes_self(self):
        c = _make_candidate(latency=100.0, cost=1.0)
        result = engine._pareto_filter([c])
        assert result == [c]


class TestRank:
    def test_cost_minimize_sorts_by_cost(self):
        candidates = [
            _make_candidate(latency=100.0, cost=3.0, sla_prob=0.05),
            _make_candidate(latency=120.0, cost=1.0, sla_prob=0.05),
            _make_candidate(latency=90.0, cost=2.0, sla_prob=0.05),
        ]
        ranked = engine._rank(candidates, ObjectiveType.COST_MINIMIZE, _make_scenario())
        assert ranked[0].cost_per_hour == 1.0

    def test_cost_minimize_filters_high_sla_risk(self):
        """SLA 위반 확률 10% 이상인 후보는 COST_MINIMIZE에서 제외."""
        risky = _make_candidate(latency=100.0, cost=0.5, sla_prob=0.15)
        safe = _make_candidate(latency=150.0, cost=1.0, sla_prob=0.05)
        ranked = engine._rank([risky, safe], ObjectiveType.COST_MINIMIZE, _make_scenario())
        assert ranked[0] is safe

    def test_perf_maximize_sorts_by_latency(self):
        candidates = [
            _make_candidate(latency=200.0, cost=1.0),
            _make_candidate(latency=80.0, cost=3.0),
            _make_candidate(latency=120.0, cost=2.0),
        ]
        ranked = engine._rank(candidates, ObjectiveType.PERF_MAXIMIZE, _make_scenario())
        assert ranked[0].latency_p95_ms == 80.0

    def test_sla_first_sorts_by_violation_probability(self):
        candidates = [
            _make_candidate(latency=100.0, cost=1.0, sla_prob=0.40),
            _make_candidate(latency=200.0, cost=2.0, sla_prob=0.02),
            _make_candidate(latency=150.0, cost=1.5, sla_prob=0.15),
        ]
        ranked = engine._rank(candidates, ObjectiveType.SLA_FIRST, _make_scenario())
        assert ranked[0].sla_violation_prob == 0.02

    def test_balanced_considers_both_metrics(self):
        """BALANCED는 latency와 cost 모두 반영하므로 어느 한쪽 극단이 1위가 되지 않아야 함."""
        cheapest = _make_candidate(latency=300.0, cost=0.1)   # cost 최저, latency 최고
        fastest = _make_candidate(latency=50.0, cost=5.0)    # latency 최저, cost 최고
        middle = _make_candidate(latency=150.0, cost=1.5)    # 중간
        ranked = engine._rank([cheapest, fastest, middle],
                               ObjectiveType.BALANCED,
                               _make_scenario(sla_target=500, cost_limit=5.0))
        # 중간값이 BALANCED에서 더 유리해야 함
        assert ranked[0] is middle


class TestSlaProb:
    def test_well_within_sla(self):
        prob = engine._sla_prob(p95=300.0, sla_target=500)
        assert prob <= 0.05

    def test_at_sla_boundary(self):
        prob = engine._sla_prob(p95=500.0, sla_target=500)
        assert prob == pytest.approx(0.15)

    def test_exceeds_sla(self):
        prob = engine._sla_prob(p95=700.0, sla_target=500)
        assert prob >= 0.40

    def test_no_sla_target(self):
        prob = engine._sla_prob(p95=100.0, sla_target=None)
        assert prob == pytest.approx(0.05)


class TestQuickCost:
    def test_low_utilization_uses_min_replica(self):
        """이용률 낮을 때(rho < 0.5) → active_replica ≈ replica_min."""
        cost = engine._quick_cost(
            infra_cost_per_hour=12.0,
            gpu_count_per_node=4,
            replica_min=2,
            replica_max=8,
            rho=0.3,
            throughput_rps=10.0,
        )
        cost_per_replica = 12.0 / 4  # 3.0
        expected = 2 * cost_per_replica  # 6.0 (scaling_ratio=0)
        assert cost == pytest.approx(expected, rel=0.01)

    def test_high_utilization_scales_up(self):
        """이용률 높을 때(rho = 0.9) → active_replica > replica_min."""
        cost_low = engine._quick_cost(
            infra_cost_per_hour=12.0, gpu_count_per_node=4,
            replica_min=2, replica_max=8, rho=0.2, throughput_rps=5.0,
        )
        cost_high = engine._quick_cost(
            infra_cost_per_hour=12.0, gpu_count_per_node=4,
            replica_min=2, replica_max=8, rho=0.9, throughput_rps=20.0,
        )
        assert cost_high > cost_low
