from types import SimpleNamespace

import pytest

from app.engine.rules.rule_engine import RuleEngine


def _make_benchmark(batch_size=8, concurrency=4, latency_p95=50.0, throughput=20.0, gpu_util=60.0):
    return SimpleNamespace(
        batch_size=batch_size,
        concurrency=concurrency,
        measured_latency_p95_ms=latency_p95,
        measured_throughput_rps=throughput,
        measured_gpu_util_pct=gpu_util,
    )


def _make_profiles(
    *,
    request_rate=10.0,
    timeout_ms=3000,
    burstiness=1.0,
    memory_footprint_gb=10.0,
    compute_intensity="MEDIUM",
    gpu_type="A100_40G",
    gpu_count_per_node=1,
    replica_min=1,
    replica_max=4,
    batch_size=8,
    concurrency_per_replica=4,
):
    workload = SimpleNamespace(
        request_rate_rps=request_rate,
        timeout_ms=timeout_ms,
        burstiness=burstiness,
    )
    model = SimpleNamespace(
        memory_footprint_gb=memory_footprint_gb,
        compute_intensity=compute_intensity,
    )
    infra = SimpleNamespace(
        gpu_type=gpu_type,
        gpu_count_per_node=gpu_count_per_node,
        mig_enabled=False,
        mig_profile=None,
    )
    policy = SimpleNamespace(
        batch_size=batch_size,
        concurrency_per_replica=concurrency_per_replica,
        replica_min=replica_min,
        replica_max=replica_max,
    )
    return workload, model, infra, policy


class TestRuleEngine:
    def test_gpu_memory_usage(self):
        workload, model, infra, policy = _make_profiles(memory_footprint_gb=10.0, concurrency_per_replica=2)
        benchmarks = [_make_benchmark()]
        result = RuleEngine().predict(workload, model, infra, policy, benchmarks)
        # (10 * 2) / (40 * 1) * 100 = 50%
        assert result.gpu_memory_usage_pct == pytest.approx(50.0)

    def test_replica_sufficient(self):
        # request_rate=10, single_replica_rps=20 → 충분
        workload, model, infra, policy = _make_profiles(request_rate=10.0, replica_min=1)
        benchmarks = [_make_benchmark(throughput=20.0)]
        result = RuleEngine().predict(workload, model, infra, policy, benchmarks)
        assert result.is_replica_sufficient is True
        assert result.recommended_replica_min == 1

    def test_replica_insufficient(self):
        # request_rate=50, single_replica_rps=20, replica_min=1 → 부족
        workload, model, infra, policy = _make_profiles(request_rate=50.0, replica_min=1)
        benchmarks = [_make_benchmark(throughput=20.0)]
        result = RuleEngine().predict(workload, model, infra, policy, benchmarks)
        assert result.is_replica_sufficient is False
        assert result.recommended_replica_min == 3  # ceil(50/20)

    def test_timeout_risk_triggered(self):
        # request_rate이 max_throughput의 90%를 초과 → queue_delay_ratio > 0 → timeout risk
        workload, model, infra, policy = _make_profiles(
            request_rate=19.0,  # 19/20 = 0.95, (0.95-0.8)*2=0.3
            timeout_ms=50,      # 낮은 timeout
        )
        benchmarks = [_make_benchmark(throughput=20.0, latency_p95=45.0)]
        result = RuleEngine().predict(workload, model, infra, policy, benchmarks)
        # estimated = 45 * (1+0.3) = 58.5, timeout*0.8 = 40 → risk
        assert result.timeout_risk is True

    def test_batch_size_risk_detected(self):
        benchmarks = [
            _make_benchmark(batch_size=4, latency_p95=30.0),
            _make_benchmark(batch_size=8, latency_p95=50.0),
            _make_benchmark(batch_size=16, latency_p95=80.0),
            _make_benchmark(batch_size=32, latency_p95=200.0),  # 200 > 80*1.5=120 → inflection at 32
        ]
        workload, model, infra, policy = _make_profiles(batch_size=32)
        result = RuleEngine().predict(workload, model, infra, policy, benchmarks)
        assert result.batch_size_risk is True

    def test_no_batch_size_risk(self):
        benchmarks = [
            _make_benchmark(batch_size=4, latency_p95=30.0),
            _make_benchmark(batch_size=8, latency_p95=40.0),
        ]
        workload, model, infra, policy = _make_profiles(batch_size=4)
        result = RuleEngine().predict(workload, model, infra, policy, benchmarks)
        assert result.batch_size_risk is False
