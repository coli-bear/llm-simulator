import pytest

from app.engine.queueing.mmc_model import MMCModel


def _predict(
    *,
    request_rate=10.0,
    replica_min=2,
    replica_max=8,
    concurrency=4,
    hpa_threshold=75.0,
    cooldown=60,
    service_rate=5.0,
    base_latency=50.0,
):
    return MMCModel().predict(
        request_rate_rps=request_rate,
        replica_min=replica_min,
        replica_max=replica_max,
        concurrency_per_replica=concurrency,
        hpa_threshold=hpa_threshold,
        scale_up_cooldown_sec=cooldown,
        service_rate_per_worker=service_rate,
        base_latency_ms=base_latency,
    )


class TestMMCModel:
    def test_utilization_low_load(self):
        # λ=10, c=2*4=8 workers, μ=5/worker → ρ=10/(8*5)=0.25
        result = _predict(request_rate=10.0, replica_min=2, concurrency=4, service_rate=5.0)
        assert result.utilization_rho == pytest.approx(0.25, abs=0.01)
        assert result.is_saturated is False

    def test_saturation_when_rho_ge_1(self):
        # λ=100, c=1*1=1, μ=5 → ρ=20 → saturation
        result = _predict(request_rate=100.0, replica_min=1, concurrency=1, service_rate=5.0)
        assert result.is_saturated is True
        assert result.utilization_rho == 1.0

    def test_latency_order(self):
        # p50 <= p95 <= p99
        result = _predict(request_rate=5.0)
        assert result.latency_p50_ms <= result.latency_p95_ms <= result.latency_p99_ms

    def test_scaling_triggered(self):
        # ρ=0.25 < hpa_threshold=75% → no scale-out
        result = _predict(request_rate=10.0, replica_min=2, concurrency=4, service_rate=5.0, hpa_threshold=75.0)
        # rho=0.25 < 0.75 → no scaling
        assert result.scaled_replica_count == 2

    def test_scaling_triggered_high_load(self):
        # λ=30, c=2*2=4, μ=5 → ρ=30/20=1.5 → saturated
        result = _predict(request_rate=30.0, replica_min=2, concurrency=2, service_rate=5.0)
        assert result.is_saturated is True
        assert result.scaled_replica_count == 8  # replica_max

    def test_queue_wait_increases_with_load(self):
        low = _predict(request_rate=2.0, replica_min=2, concurrency=2, service_rate=5.0)
        high = _predict(request_rate=9.0, replica_min=2, concurrency=2, service_rate=5.0)
        assert low.queue_wait_ms < high.queue_wait_ms

    def test_scaling_response_time_includes_pod_startup(self):
        result = _predict(cooldown=60)
        assert result.scaling_response_sec == pytest.approx(90.0)  # 60 + 30(pod_startup)
