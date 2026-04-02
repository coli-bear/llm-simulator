from types import SimpleNamespace

import pytest

from app.domain.enums import RiskLevel
from app.engine.rules.risk_analyzer import RiskAnalyzer
from app.engine.rules.rule_engine import RuleResult
from app.engine.queueing.mmc_model import QueuingResult


def _rule(gpu_mem=50.0, gpu_util=60.0, cpu_util=40.0):
    return RuleResult(
        gpu_memory_usage_pct=gpu_mem,
        gpu_utilization_pct=gpu_util,
        cpu_utilization_pct=cpu_util,
        is_replica_sufficient=True,
        recommended_replica_min=1,
        timeout_risk=False,
        batch_size_risk=False,
        base_latency_p95_ms=50.0,
        base_throughput_rps=20.0,
    )


def _queueing(rho=0.5, latency_p95=80.0, throughput=10.0, scaling_sec=90.0, saturated=False):
    return QueuingResult(
        utilization_rho=rho,
        queue_wait_ms=10.0,
        latency_p50_ms=50.0,
        latency_p95_ms=latency_p95,
        latency_p99_ms=120.0,
        throughput_rps=throughput,
        is_saturated=saturated,
        scaling_response_sec=scaling_sec,
        scaled_replica_count=1,
    )


class TestRiskAnalyzer:
    def test_oom_low(self):
        result = RiskAnalyzer().analyze(
            rule=_rule(gpu_mem=50.0), queueing=_queueing(),
            burstiness=1.0, sla_target_p95_ms=500, scale_up_cooldown_sec=60,
        )
        assert result.oom_risk == RiskLevel.LOW

    def test_oom_medium(self):
        result = RiskAnalyzer().analyze(
            rule=_rule(gpu_mem=85.0), queueing=_queueing(),
            burstiness=1.0, sla_target_p95_ms=500, scale_up_cooldown_sec=60,
        )
        assert result.oom_risk == RiskLevel.MEDIUM

    def test_oom_high(self):
        result = RiskAnalyzer().analyze(
            rule=_rule(gpu_mem=92.0), queueing=_queueing(),
            burstiness=1.0, sla_target_p95_ms=500, scale_up_cooldown_sec=60,
        )
        assert result.oom_risk == RiskLevel.HIGH

    def test_oom_critical(self):
        result = RiskAnalyzer().analyze(
            rule=_rule(gpu_mem=97.0), queueing=_queueing(),
            burstiness=1.0, sla_target_p95_ms=500, scale_up_cooldown_sec=60,
        )
        assert result.oom_risk == RiskLevel.CRITICAL

    def test_sla_violation_prob_low(self):
        # latency_p95=80, sla_target=500 → ratio=0.16 → 0.02
        result = RiskAnalyzer().analyze(
            rule=_rule(), queueing=_queueing(latency_p95=80.0),
            burstiness=1.0, sla_target_p95_ms=500, scale_up_cooldown_sec=60,
        )
        assert result.sla_violation_probability == pytest.approx(0.02)

    def test_sla_violation_prob_high(self):
        # latency_p95=600, sla_target=500 → ratio=1.2 → 0.40
        result = RiskAnalyzer().analyze(
            rule=_rule(), queueing=_queueing(latency_p95=600.0),
            burstiness=1.0, sla_target_p95_ms=500, scale_up_cooldown_sec=60,
        )
        assert result.sla_violation_probability == pytest.approx(0.40)

    def test_latency_bottleneck_added(self):
        # p95=700 > 500*1.2=600 → LATENCY bottleneck
        result = RiskAnalyzer().analyze(
            rule=_rule(), queueing=_queueing(latency_p95=700.0),
            burstiness=1.0, sla_target_p95_ms=500, scale_up_cooldown_sec=60,
        )
        types = [b["type"] for b in result.bottlenecks]
        assert "LATENCY" in types

    def test_no_sla_target(self):
        result = RiskAnalyzer().analyze(
            rule=_rule(), queueing=_queueing(),
            burstiness=1.0, sla_target_p95_ms=None, scale_up_cooldown_sec=60,
        )
        assert result.sla_violation_probability == pytest.approx(0.05)

    def test_instability_high_when_saturated(self):
        result = RiskAnalyzer().analyze(
            rule=_rule(), queueing=_queueing(saturated=True),
            burstiness=1.0, sla_target_p95_ms=500, scale_up_cooldown_sec=60,
        )
        assert result.instability_risk == RiskLevel.HIGH
