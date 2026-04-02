import math
from dataclasses import dataclass

POD_STARTUP_SEC = 30.0


@dataclass
class QueuingResult:
    utilization_rho: float
    queue_wait_ms: float
    latency_p50_ms: float
    latency_p95_ms: float
    latency_p99_ms: float
    throughput_rps: float
    is_saturated: bool
    scaling_response_sec: float
    scaled_replica_count: int


class MMCModel:
    """M/M/c 큐잉 모델 기반 응답시간 및 saturation 예측."""

    def predict(
        self,
        request_rate_rps: float,
        replica_min: int,
        replica_max: int,
        concurrency_per_replica: int,
        hpa_threshold: float,
        scale_up_cooldown_sec: int,
        service_rate_per_worker: float,
        base_latency_ms: float,
    ) -> QueuingResult:
        lam = request_rate_rps
        mu = max(0.001, service_rate_per_worker)
        c = max(1, replica_min * concurrency_per_replica)

        rho = lam / (c * mu)

        # Saturation 처리
        if rho >= 1.0:
            return self._saturated_result(
                lam=lam,
                replica_max=replica_max,
                scale_up_cooldown_sec=scale_up_cooldown_sec,
                base_latency_ms=base_latency_ms,
            )

        # Erlang C → 평균 큐 대기 시간
        erlang_c_val = self._erlang_c(c, rho)
        wq_sec = erlang_c_val / (c * mu * (1 - rho))
        wq_ms = wq_sec * 1000

        mean_service_ms = (1.0 / mu) * 1000
        w_ms = wq_ms + mean_service_ms

        # Latency 분위수 근사 (정규분포 가정)
        p50_ms = w_ms
        p95_ms = w_ms * 1.65
        p99_ms = w_ms * 2.33

        # Autoscaling 시뮬레이션
        scaling_response_sec = scale_up_cooldown_sec + POD_STARTUP_SEC
        scaled_replica_count = replica_min
        if rho > hpa_threshold / 100.0:
            scaled_replica_count = math.ceil(replica_min * rho / (hpa_threshold / 100.0))
            scaled_replica_count = min(scaled_replica_count, replica_max)

        return QueuingResult(
            utilization_rho=round(rho, 4),
            queue_wait_ms=round(wq_ms, 2),
            latency_p50_ms=round(p50_ms, 2),
            latency_p95_ms=round(p95_ms, 2),
            latency_p99_ms=round(p99_ms, 2),
            throughput_rps=round(lam, 4),
            is_saturated=False,
            scaling_response_sec=scaling_response_sec,
            scaled_replica_count=scaled_replica_count,
        )

    def _erlang_c(self, c: int, rho: float) -> float:
        """Erlang C 공식: 큐에서 대기할 확률."""
        traffic = c * rho  # A = λ/μ

        sum_terms = sum((traffic ** k) / math.factorial(k) for k in range(c))
        last_term = (traffic ** c) / (math.factorial(c) * (1 - rho))

        denom = sum_terms + last_term
        if denom == 0:
            return 0.0
        p0 = 1.0 / denom
        return last_term * p0

    def _saturated_result(
        self,
        lam: float,
        replica_max: int,
        scale_up_cooldown_sec: int,
        base_latency_ms: float,
    ) -> QueuingResult:
        scaling_response_sec = scale_up_cooldown_sec + POD_STARTUP_SEC
        return QueuingResult(
            utilization_rho=1.0,
            queue_wait_ms=round(base_latency_ms * 10, 2),
            latency_p50_ms=round(base_latency_ms * 5, 2),
            latency_p95_ms=round(base_latency_ms * 10, 2),
            latency_p99_ms=round(base_latency_ms * 15, 2),
            throughput_rps=round(lam * 0.7, 4),
            is_saturated=True,
            scaling_response_sec=scaling_response_sec,
            scaled_replica_count=replica_max,
        )
