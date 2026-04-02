from dataclasses import dataclass, field

from app.domain.enums import RiskLevel
from app.engine.rules.rule_engine import RuleResult
from app.engine.queueing.mmc_model import QueuingResult

MAX_QUEUE_CAPACITY = 1000.0  # 가정: 최대 큐 용량


@dataclass
class RiskAnalysisResult:
    oom_risk: RiskLevel
    sla_violation_probability: float
    scaling_miss_risk: RiskLevel
    instability_risk: RiskLevel
    bottlenecks: list[dict] = field(default_factory=list)


class RiskAnalyzer:
    def analyze(
        self,
        rule: RuleResult,
        queueing: QueuingResult,
        burstiness: float,
        sla_target_p95_ms: int | None,
        scale_up_cooldown_sec: int,
    ) -> RiskAnalysisResult:
        bottlenecks: list[dict] = []

        oom_risk = self._oom_risk(rule.gpu_memory_usage_pct, bottlenecks)
        sla_prob = self._sla_violation_prob(queueing.latency_p95_ms, sla_target_p95_ms)
        scaling_miss_risk = self._scaling_miss_risk(
            burstiness, queueing.throughput_rps, queueing.scaling_response_sec, bottlenecks
        )

        # SLA 병목
        if sla_target_p95_ms and queueing.latency_p95_ms > sla_target_p95_ms * 1.2:
            bottlenecks.append({
                "type": "LATENCY",
                "severity": RiskLevel.HIGH,
                "description": (
                    f"예상 p95 latency({queueing.latency_p95_ms:.0f}ms)가 "
                    f"SLA 목표({sla_target_p95_ms}ms)의 1.2배를 초과합니다."
                ),
                "affected_metric": "latency_p95_ms",
                "suggestion": "batch_size를 줄이거나 인프라를 업그레이드하세요.",
            })

        # Queue 병목
        if queueing.utilization_rho > 0.85:
            severity = RiskLevel.CRITICAL if queueing.utilization_rho >= 1.0 else RiskLevel.HIGH
            bottlenecks.append({
                "type": "QUEUE",
                "severity": severity,
                "description": (
                    f"서버 이용률(ρ={queueing.utilization_rho:.2f})이 임계값을 초과합니다. "
                    "큐 지연이 급증할 수 있습니다."
                ),
                "affected_metric": "queue_wait_ms",
                "suggestion": "replica 수를 늘리거나 concurrency를 조정하세요.",
            })

        # Scaling 병목
        if queueing.scaling_response_sec > 120:
            bottlenecks.append({
                "type": "SCALING",
                "severity": RiskLevel.MEDIUM,
                "description": f"scale-out 반응 시간({queueing.scaling_response_sec:.0f}s)이 2분을 초과합니다.",
                "affected_metric": "scaling_response_sec",
                "suggestion": "cooldown을 줄이거나 min_replica를 늘리세요.",
            })

        # CPU 병목
        if rule.cpu_utilization_pct > 80:
            bottlenecks.append({
                "type": "CPU",
                "severity": RiskLevel.MEDIUM,
                "description": f"CPU 이용률({rule.cpu_utilization_pct:.1f}%)이 80%를 초과합니다.",
                "affected_metric": "cpu_utilization_pct",
                "suggestion": "CPU 집약 전처리를 최적화하거나 노드를 추가하세요.",
            })

        # 복합 불안정 리스크
        high_count = sum(
            1 for b in bottlenecks
            if b["severity"] in (RiskLevel.HIGH, RiskLevel.CRITICAL)
        )
        if queueing.is_saturated or high_count >= 2:
            instability_risk = RiskLevel.HIGH
        elif high_count == 1:
            instability_risk = RiskLevel.MEDIUM
        else:
            instability_risk = RiskLevel.LOW

        # bottlenecks의 RiskLevel을 문자열로 직렬화
        serialized = [
            {**b, "severity": b["severity"].value if isinstance(b["severity"], RiskLevel) else b["severity"]}
            for b in bottlenecks
        ]

        return RiskAnalysisResult(
            oom_risk=oom_risk,
            sla_violation_probability=round(sla_prob, 4),
            scaling_miss_risk=scaling_miss_risk,
            instability_risk=instability_risk,
            bottlenecks=serialized,
        )

    def _oom_risk(self, gpu_memory_pct: float, bottlenecks: list) -> RiskLevel:
        if gpu_memory_pct > 95:
            risk = RiskLevel.CRITICAL
        elif gpu_memory_pct > 90:
            risk = RiskLevel.HIGH
        elif gpu_memory_pct > 80:
            risk = RiskLevel.MEDIUM
        else:
            risk = RiskLevel.LOW

        if risk in (RiskLevel.HIGH, RiskLevel.CRITICAL):
            bottlenecks.append({
                "type": "GPU_MEMORY",
                "severity": risk,
                "description": f"GPU 메모리 사용률({gpu_memory_pct:.1f}%)이 임계값을 초과합니다.",
                "affected_metric": "gpu_memory_usage_pct",
                "suggestion": "batch_size를 줄이거나 replica를 늘리세요.",
            })
        return risk

    def _sla_violation_prob(self, predicted_p95: float, sla_target: int | None) -> float:
        if sla_target is None:
            return 0.05
        ratio = predicted_p95 / max(1.0, sla_target)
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
        else:
            return 0.95

    def _scaling_miss_risk(
        self,
        burstiness: float,
        throughput_rps: float,
        scaling_response_sec: float,
        bottlenecks: list,
    ) -> RiskLevel:
        burst_queue = burstiness * throughput_rps * scaling_response_sec
        ratio = burst_queue / MAX_QUEUE_CAPACITY

        if ratio < 0.3:
            return RiskLevel.LOW
        elif ratio < 0.6:
            return RiskLevel.MEDIUM
        elif ratio < 0.9:
            return RiskLevel.HIGH
        else:
            return RiskLevel.CRITICAL
