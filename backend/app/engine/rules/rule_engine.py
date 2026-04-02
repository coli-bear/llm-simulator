import math
from dataclasses import dataclass

from app.domain.models.benchmark_record import BenchmarkRecord
from app.domain.models.infra_profile import InfraProfile
from app.domain.models.model_profile import ModelProfile
from app.domain.models.policy_profile import PolicyProfile
from app.domain.models.workload_profile import WorkloadProfile
from app.engine.rules.pre_validator import GPU_MEMORY_GB, parse_mig_memory_gb

# compute_intensity → CPU 기저 사용률 추정
_CPU_BASE_UTIL: dict[str, float] = {
    "LOW": 0.25,
    "MEDIUM": 0.50,
    "HIGH": 0.75,
}


@dataclass
class RuleResult:
    gpu_memory_usage_pct: float
    gpu_utilization_pct: float
    cpu_utilization_pct: float
    is_replica_sufficient: bool
    recommended_replica_min: int
    timeout_risk: bool
    batch_size_risk: bool
    base_latency_p95_ms: float
    base_throughput_rps: float


class RuleEngine:
    def predict(
        self,
        workload: WorkloadProfile,
        model: ModelProfile,
        infra: InfraProfile,
        policy: PolicyProfile,
        benchmarks: list[BenchmarkRecord],
    ) -> RuleResult:
        best = self._find_best_benchmark(benchmarks, policy.batch_size, policy.concurrency_per_replica)

        # 4.1 GPU 메모리 사용률 (MIG 활성 시 인스턴스 메모리 기준)
        if infra.mig_enabled and infra.mig_profile:
            available_gpu_memory_gb = parse_mig_memory_gb(infra.mig_profile)
        else:
            available_gpu_memory_gb = GPU_MEMORY_GB.get(str(infra.gpu_type), 40.0) * infra.gpu_count_per_node
        gpu_memory_usage_pct = (
            (model.memory_footprint_gb * policy.concurrency_per_replica)
            / max(available_gpu_memory_gb, 0.001)
            * 100
        )

        # GPU 이용률: 벤치마크 기준값을 현재 부하 비율로 보정
        max_throughput_per_replica = best.measured_throughput_rps
        load_factor = min(
            1.0,
            workload.request_rate_rps / max(0.001, max_throughput_per_replica * policy.replica_min),
        )
        gpu_utilization_pct = min(100.0, best.measured_gpu_util_pct * load_factor)

        # CPU 이용률 추정
        base_cpu = _CPU_BASE_UTIL.get(str(model.compute_intensity), 0.50)
        cpu_utilization_pct = min(100.0, base_cpu * load_factor * 100)

        # 4.2 최소 필요 Replica 추정
        required_throughput_per_replica = workload.request_rate_rps / policy.replica_min
        is_replica_sufficient = required_throughput_per_replica <= max_throughput_per_replica

        recommended_replica_min = policy.replica_min
        if not is_replica_sufficient:
            recommended_replica_min = math.ceil(workload.request_rate_rps / max(0.001, max_throughput_per_replica))

        # 4.3 Timeout 위험 판단
        max_throughput_total = max_throughput_per_replica * policy.replica_min
        queue_delay_ratio = max(0.0, (workload.request_rate_rps / max(0.001, max_throughput_total)) - 0.8) * 2
        estimated_p95_ms = best.measured_latency_p95_ms * (1 + queue_delay_ratio)
        timeout_risk = estimated_p95_ms >= workload.timeout_ms * 0.8

        # 4.4 Batch Size 위험 판단
        batch_size_risk = self._detect_batch_size_risk(benchmarks, policy.batch_size)

        return RuleResult(
            gpu_memory_usage_pct=round(gpu_memory_usage_pct, 2),
            gpu_utilization_pct=round(gpu_utilization_pct, 2),
            cpu_utilization_pct=round(cpu_utilization_pct, 2),
            is_replica_sufficient=is_replica_sufficient,
            recommended_replica_min=recommended_replica_min,
            timeout_risk=timeout_risk,
            batch_size_risk=batch_size_risk,
            base_latency_p95_ms=best.measured_latency_p95_ms,
            base_throughput_rps=best.measured_throughput_rps,
        )

    def _find_best_benchmark(
        self,
        benchmarks: list[BenchmarkRecord],
        batch_size: int,
        concurrency: int,
    ) -> BenchmarkRecord:
        # 정확히 일치하는 레코드 우선
        for b in benchmarks:
            if b.batch_size == batch_size and b.concurrency == concurrency:
                return b
        # 가장 가까운 레코드 선택
        return min(
            benchmarks,
            key=lambda b: (abs(b.batch_size - batch_size), abs(b.concurrency - concurrency)),
        )

    def _detect_batch_size_risk(self, benchmarks: list[BenchmarkRecord], batch_size: int) -> bool:
        sorted_b = sorted(benchmarks, key=lambda b: b.batch_size)
        if len(sorted_b) < 2:
            return False

        # latency가 직전 대비 50% 이상 급증하는 구간 탐지
        for i in range(1, len(sorted_b)):
            prev_latency = sorted_b[i - 1].measured_latency_p95_ms
            curr_latency = sorted_b[i].measured_latency_p95_ms
            if curr_latency > prev_latency * 1.5 and batch_size >= sorted_b[i].batch_size:
                return True
        return False
