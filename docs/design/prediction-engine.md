# 예측 엔진 설계서

## 1. 개요

본 문서는 Infra Simulation Engine의 핵심인 예측 엔진의 내부 구조, 예측 로직, 확장 경로를 정의한다. MVP 단계에서는 Rule Engine과 Queueing Model만 사용하며, 이후 ML 모델로 점진적으로 확장한다.

---

## 2. 예측 엔진 구조

```
SimulationRunner
    │
    ├── 1. 입력 수집
    │       └── Scenario + 4개 Profile 로드
    │
    ├── 2. 사전 검증 (PreValidator)
    │       ├── GPU 메모리 적합성 검사
    │       ├── Benchmark 데이터 충분성 검사
    │       └── 입력 범위 경계 검사
    │
    ├── 3. 예측 실행 (PredictionPipeline)
    │       ├── RuleEngine          — 메모리/replica 규칙 기반 판단
    │       ├── QueuingModel        — 응답시간/saturation 추정
    │       └── (ML Model)          — 확장 단계
    │
    ├── 4. 리스크 산출 (RiskAnalyzer)
    │       ├── OOM Risk
    │       ├── SLA Violation Probability
    │       ├── Scaling Miss Risk
    │       └── 병목 요인 분석
    │
    └── 5. 결과 조합 (ResultAggregator)
            └── SimulationResult 생성
```

---

## 3. 사전 검증 (PreValidator)

예측 실행 전 입력 조건의 실행 가능성을 검사한다. 실패 시 예측을 중단하고 상세 오류를 반환한다.

### 3.1. GPU 메모리 적합성 검사

```
필요 GPU 메모리 = model.memory_footprint_gb × policy.concurrency_per_replica
가용 GPU 메모리 = infra.gpu_memory_gb × infra.gpu_count_per_node

조건: 필요 GPU 메모리 ≤ 가용 GPU 메모리 × 0.95  (5% 운영 여유 확보)
```

실패 시: `VALIDATION_ERROR` — GPU 메모리 초과, 필요량/가용량 상세 반환

### 3.2. Benchmark 데이터 충분성 검사

```
조건: 동일 (gpu_type, model_family) 조합의 BenchmarkRecord ≥ 3개
```

미달 시: `INSUFFICIENT_BENCHMARK` — 경고와 함께 예측 중단 (MVP), 이후 단계에서는 외삽(extrapolation) 허용 검토

### 3.3. 입력 범위 경계 검사

| 검사 항목 | 조건 |
|----------|------|
| `batch_size` | benchmark 실험 범위 내 (min_batch ~ max_batch) |
| `request_rate_rps` | 0 초과 |
| `replica_min` ≤ `replica_max` | 항상 |
| `concurrency_per_replica` | 1 이상 |

---

## 4. Rule Engine

규칙 기반으로 빠르게 기본 예측값과 위험 신호를 산출한다. ML이 없는 MVP 핵심 예측 로직이다.

### 4.1. GPU 메모리 사용률 추정

```
gpu_memory_usage_pct =
    (model.memory_footprint_gb × policy.concurrency_per_replica)
    / (infra.gpu_memory_gb × infra.gpu_count_per_node)
    × 100
```

### 4.2. 최소 필요 Replica 추정

```
required_throughput_per_replica =
    workload.request_rate_rps / policy.replica_min

단일 replica 처리 가능 RPS =
    benchmark(gpu_type, model_family, batch_size, concurrency).throughput_rps

조건: required_throughput_per_replica ≤ single_replica_rps
미달 시: replica 부족 경고 → 권장 replica_min 계산
```

### 4.3. Timeout 위험성 판단

```
예상 처리 시간 = benchmark.latency_p95_ms × (1 + queue_delay_ratio)
queue_delay_ratio = max(0, (request_rate / max_throughput) - 0.8) × 2

조건: 예상 처리 시간 < workload.timeout_ms × 0.8  (20% 마진)
초과 시: TIMEOUT_RISK 경고 생성
```

### 4.4. Batch Size 위험성 판단

```
배치 크기가 클수록 throughput 증가, latency 증가
임계 batch_size = benchmark에서 latency_p95 급증 구간 탐지

조건: policy.batch_size ≤ 임계 batch_size
초과 시: LATENCY_RISK 경고 생성
```

---

## 5. Queueing Model (M/M/c 큐)

GPU inference 서비스의 요청 처리를 M/M/c 큐잉 모델로 근사한다.

### 5.1. 모델 파라미터

```
λ (arrival rate)   = workload.request_rate_rps
μ (service rate)   = benchmark.throughput_rps / policy.concurrency_per_replica
c (server count)   = policy.replica_min × policy.concurrency_per_replica
ρ (utilization)    = λ / (c × μ)
```

### 5.2. 대기 시간 추정 (Erlang C)

```
ρ < 1 조건에서 유효 (saturation 미달)

P0 = [ Σ(k=0 to c-1) (cρ)^k/k! + (cρ)^c / (c! × (1-ρ)) ]^(-1)

C(c, ρ) = [ (cρ)^c / (c! × (1-ρ)) ] × P0   -- Erlang C 공식

평균 큐 대기 시간 Wq = C(c,ρ) / (c × μ × (1-ρ))
```

### 5.3. 응답시간 추정

```
평균 응답시간 W = Wq + 1/μ

p95 latency 근사 = W × 1.65  (정규분포 가정, 보수적 추정)
p99 latency 근사 = W × 2.33
```

### 5.4. Saturation 탐지

```
ρ ≥ 0.85 → HIGH 부하 경고
ρ ≥ 1.0  → 큐 무한 증가 (SLA 위반 확정), CRITICAL 경고
```

### 5.5. Autoscaling 반응 시뮬레이션

```
현재 부하 지표 = 계산된 gpu_utilization_pct (또는 rps)
HPA 트리거 조건: 부하 지표 > policy.hpa_threshold

scale-out 후 replica 수 = ceil(현재_replica × 현재_부하 / hpa_threshold)
scale-out 반응 시간 = policy.scale_up_cooldown_sec + pod_startup_estimate(30s)
```

---

## 6. 리스크 산출 (RiskAnalyzer)

### 6.1. OOM Risk

```
gpu_memory_usage_pct 기준:
    < 80%  → LOW
    80~90% → MEDIUM
    90~95% → HIGH
    > 95%  → CRITICAL
```

### 6.2. SLA Violation Probability

```
p95 latency가 SLA target을 얼마나 초과하는지 기반으로 추정

ratio = predicted_latency_p95 / sla_target_p95

ratio ≤ 0.7  → 0.02  (여유 충분)
ratio ≤ 0.9  → 0.05
ratio ≤ 1.0  → 0.15
ratio ≤ 1.2  → 0.40
ratio ≤ 1.5  → 0.70
ratio > 1.5  → 0.95
```

### 6.3. Scaling Miss Risk

```
scale-out 반응 시간 동안 누적되는 큐 크기로 판단

burst_queue = workload.burstiness × workload.request_rate_rps × scale_response_sec
burst_queue / max_queue_capacity 비율:
    < 0.3 → LOW
    < 0.6 → MEDIUM
    < 0.9 → HIGH
    ≥ 0.9 → CRITICAL
```

### 6.4. 병목 요인 분석

각 위험 지표가 임계값 이상일 때 BottleneckItem을 생성한다.

| 조건 | type | severity | suggestion |
|------|------|----------|------------|
| gpu_memory_usage_pct > 90 | `GPU_MEMORY` | HIGH | batch_size 축소 또는 replica 증가 |
| ρ > 0.85 | `QUEUE` | HIGH | replica 수 증가 또는 concurrency 조정 |
| scale_response_sec > 120 | `SCALING` | MEDIUM | cooldown 축소 또는 min_replica 증가 |
| predicted_p95 > sla_target × 1.2 | `LATENCY` | HIGH | batch_size 축소 또는 인프라 업그레이드 |
| cpu_utilization_pct > 80 | `CPU` | MEDIUM | CPU 집약 전처리 최적화 또는 노드 추가 |

---

## 7. 비용 추정

```
active_replica = 추정 평균 운영 replica 수
    = replica_min + (replica_max - replica_min) × scaling_ratio

scaling_ratio = min(1.0, max(0.0, (ρ - 0.5) / 0.4))

cost_per_hour = active_replica × (infra.cost_per_hour / infra.gpu_count_per_node)

cost_per_request = cost_per_hour / (throughput_rps × 3600)

over_provisioning_cost =
    (active_replica - ceil(λ / μ)) × (infra.cost_per_hour / infra.gpu_count_per_node)
    × max(0, 1 - ρ)
```

---

## 8. 예측 신뢰도 (Confidence Score)

```
base_score = 1.0

# Benchmark 데이터 수량
record_count = BenchmarkRecord 수 (동일 gpu_type, model_family)
if record_count < 3  : base_score -= 0.4
if record_count < 10 : base_score -= 0.2

# 입력 조건이 benchmark 범위 내인지
if batch_size 범위 외 : base_score -= 0.15
if concurrency 범위 외 : base_score -= 0.10

# 부하 수준
if ρ > 0.9 : base_score -= 0.10  # 고부하 구간에서 큐잉 모델 오차 증가

confidence_score = max(0.1, min(1.0, base_score))
```

---

## 9. 추천 엔진 (RecommendationEngine)

예측 결과를 기반으로 목표별 최적 구성을 탐색한다.

### 9.1. 탐색 공간 정의

```
batch_size_candidates     = [max(1, current//2), current, current*2]
replica_candidates        = [max(replica_min, current-1), current, current+1, current+2]
hpa_threshold_candidates  = [60, 70, 75, 80, 85]
```

### 9.2. 목표별 최적화 기준

| 목표 | 우선 지표 | 제약 |
|------|---------|------|
| `COST_MINIMIZE` | `cost_per_hour` 최소화 | `sla_violation_probability` < 0.10 |
| `PERF_MAXIMIZE` | `latency_p95_ms` 최소화 | `cost_per_hour` ≤ 제한값 |
| `BALANCED` | `cost × latency` 복합 점수 최소화 | `sla_violation_probability` < 0.10 |
| `SLA_FIRST` | `sla_violation_probability` 최소화 | 비용 제약 없음 |

### 9.3. Pareto 후보 추출

탐색 공간의 모든 후보에 대해 예측을 실행하고, 다음 두 지표에서 Pareto optimal인 후보만 추천안으로 채택한다.

```
지표 1: latency_p95_ms (낮을수록 좋음)
지표 2: cost_per_hour (낮을수록 좋음)

후보 A가 후보 B에 비해 두 지표 모두 열등하면 제거
```

### 9.4. 추천 랭킹

목표에 따라 Pareto 후보를 정렬하여 rank를 부여한다.

```
COST_MINIMIZE : cost_per_hour ASC
PERF_MAXIMIZE : latency_p95_ms ASC
BALANCED      : (latency_p95_ms / sla_target) × 0.5 + (cost / cost_limit) × 0.5 ASC
SLA_FIRST     : sla_violation_probability ASC
```

---

## 10. 확장 경로 (ML 단계)

MVP 이후 ML 모델을 추가할 때 PredictionPipeline에 MLModel 컴포넌트를 삽입한다. Rule Engine과 Queueing Model은 그대로 유지하며, ML 예측이 가능한 경우 가중 평균으로 최종값을 산출한다.

```
# ML 확장 단계 파이프라인

rule_result    = RuleEngine.predict(scenario)
queue_result   = QueuingModel.predict(scenario)
ml_result      = MLModel.predict(scenario)  # 추가

final_latency_p95 =
    rule_result.latency_p95  × 0.2
    + queue_result.latency_p95 × 0.3
    + ml_result.latency_p95    × 0.5  # ML에 높은 가중치
```

**ML 모델 후보:**

| 예측 대상 | 모델 유형 |
|----------|---------|
| `latency_p95_ms` | Gradient Boosting Regressor (XGBoost) |
| `throughput_rps` | Random Forest Regressor |
| `sla_violation` | Logistic Regression → Gradient Boosting Classifier |
| `cost_per_hour` | Linear Regression (초기), XGBoost (이후) |

**학습 데이터 소스:** `benchmark_records` + `feedback_records`

---

## 11. 엔진 버전 관리

예측 로직이 변경되면 engine_version을 올리고 SimulationResult에 기록한다. 버전이 다른 결과 간 비교 시 프론트엔드에서 경고를 표시한다.

```
형식: MAJOR.MINOR.PATCH
MVP 초기: 0.1.0
Rule Engine 변경: 0.2.0
ML 모델 추가: 1.0.0
```
