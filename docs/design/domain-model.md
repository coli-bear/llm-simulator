# 도메인 모델 설계서

## 1. 개요

본 문서는 Infra Simulation Engine의 핵심 엔티티, 값 객체, 엔티티 간 관계, 생명주기를 정의한다. 기획서의 입력/출력 스키마(7~8장)를 실제 도메인 구조로 구체화한 것이다.

---

## 2. 엔티티 목록

| 엔티티 | 설명 |
|--------|------|
| `Scenario` | 사용자가 정의한 시뮬레이션 조건 전체 |
| `WorkloadProfile` | 워크로드 특성 (request rate, burstiness 등) |
| `ModelProfile` | AI 모델 특성 (model size, precision, runtime 등) |
| `InfraProfile` | 인프라 구성 (GPU type, count, MIG 등) |
| `PolicyProfile` | 운영 정책 (autoscaling, batching, routing 등) |
| `SimulationResult` | 시뮬레이션 예측 결과 |
| `Recommendation` | 예측 결과 기반 최적 구성 추천안 |
| `BenchmarkRecord` | 실제 측정 실험 데이터 (예측 모델 학습 기반) |
| `FeedbackRecord` | 실제 배포 후 결과와 예측값 비교 |

---

## 3. 엔티티 상세 정의

### 3.1. Scenario

사용자가 시뮬레이션을 실행하기 위해 정의한 조건의 집합이다. 4개의 프로파일을 조합하여 하나의 시나리오를 구성한다.

**속성:**

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | UUID | 시나리오 식별자 |
| `name` | string | 사용자 정의 이름 |
| `description` | string | 시나리오 설명 |
| `status` | enum | `DRAFT` / `READY` / `RUNNING` / `COMPLETED` / `FAILED` |
| `workload_profile_id` | UUID | 워크로드 프로파일 참조 |
| `model_profile_id` | UUID | 모델 프로파일 참조 |
| `infra_profile_id` | UUID | 인프라 프로파일 참조 |
| `policy_profile_id` | UUID | 정책 프로파일 참조 |
| `objective` | enum | `COST_MINIMIZE` / `PERF_MAXIMIZE` / `BALANCED` / `SLA_FIRST` |
| `sla_target_p95_ms` | int | SLA 기준 p95 latency (ms) |
| `cost_limit_per_hour` | float | 시간당 비용 제약 (선택) |
| `created_at` | datetime | 생성 시각 |
| `updated_at` | datetime | 최종 수정 시각 |

**생명주기:**

```
DRAFT → READY → RUNNING → COMPLETED
                         → FAILED
```

- `DRAFT`: 입력 중 (미완성)
- `READY`: 유효성 검증 통과, 실행 가능 상태
- `RUNNING`: 시뮬레이션 실행 중
- `COMPLETED`: 결과 생성 완료
- `FAILED`: 예측 실행 중 오류 발생

---

### 3.2. WorkloadProfile

시뮬레이션에 투입될 워크로드의 특성을 정의한다.

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | UUID | 식별자 |
| `name` | string | 프로파일 이름 |
| `workload_type` | enum | `LLM_INFERENCE` / `IMAGE_INFERENCE` / `EMBEDDING` / `CUSTOM` |
| `request_rate_rps` | float | 초당 요청 수 (requests per second) |
| `burstiness` | float | 트래픽 버스트 계수 (1.0 = 균일, 3.0 = 3배 순간 급증) |
| `payload_size_kb` | float | 요청 페이로드 평균 크기 |
| `input_token_length` | int | 입력 토큰 수 (LLM 전용) |
| `output_token_length` | int | 출력 토큰 수 (LLM 전용) |
| `request_mix` | JSON | 요청 유형 비율 (예: `{"heavy": 0.2, "light": 0.8}`) |
| `timeout_ms` | int | 요청 타임아웃 (ms) |

---

### 3.3. ModelProfile

추론에 사용되는 AI 모델의 특성을 정의한다.

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | UUID | 식별자 |
| `name` | string | 프로파일 이름 |
| `model_family` | string | 모델 계열 (예: `llama3`, `mistral`, `stable-diffusion`) |
| `model_size_b` | float | 모델 파라미터 수 (단위: 십억) |
| `precision` | enum | `FP32` / `FP16` / `BF16` / `INT8` / `INT4` |
| `memory_footprint_gb` | float | GPU 메모리 점유량 (GB) |
| `compute_intensity` | enum | `LOW` / `MEDIUM` / `HIGH` — 연산 집약도 |
| `runtime_engine` | enum | `TRITON` / `VLLM` / `TGI` / `CUSTOM` |
| `supports_dynamic_batching` | bool | dynamic batching 지원 여부 |

---

### 3.4. InfraProfile

시뮬레이션 대상 인프라 구성을 정의한다.

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | UUID | 식별자 |
| `name` | string | 프로파일 이름 |
| `gpu_type` | enum | `A100_40G` / `A100_80G` / `H100` / `V100` |
| `gpu_count_per_node` | int | 노드당 GPU 수 |
| `mig_enabled` | bool | MIG (Multi-Instance GPU) 활성화 여부 |
| `mig_profile` | string | MIG 슬라이스 설정 (예: `3g.40gb`, `1g.10gb`) |
| `cpu_cores_per_node` | int | 노드당 CPU 코어 수 |
| `memory_gb_per_node` | int | 노드당 메모리 (GB) |
| `node_count` | int | 총 노드 수 |
| `network_bandwidth_gbps` | float | 노드 간 네트워크 대역폭 |
| `cost_per_hour` | float | 노드 시간당 비용 (USD) |

---

### 3.5. PolicyProfile

Kubernetes 운영 정책 및 추론 서빙 설정을 정의한다.

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | UUID | 식별자 |
| `name` | string | 프로파일 이름 |
| `replica_min` | int | 최소 replica 수 |
| `replica_max` | int | 최대 replica 수 |
| `hpa_metric` | enum | `CPU` / `GPU_UTIL` / `RPS` / `QUEUE_LENGTH` |
| `hpa_threshold` | float | HPA 트리거 임계값 (%) |
| `scale_up_cooldown_sec` | int | scale-up 후 cooldown (초) |
| `scale_down_cooldown_sec` | int | scale-down 후 cooldown (초) |
| `batch_size` | int | 추론 배치 크기 |
| `max_queue_delay_ms` | int | 최대 큐 대기 허용 시간 (ms) |
| `concurrency_per_replica` | int | replica당 동시 처리 수 |
| `routing_policy` | enum | `ROUND_ROBIN` / `LEAST_CONN` / `RANDOM` |

---

### 3.6. SimulationResult

예측 엔진이 생성한 시뮬레이션 결과 전체를 저장한다.

**성능 예측:**

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | UUID | 식별자 |
| `scenario_id` | UUID | 연관 시나리오 |
| `predicted_at` | datetime | 예측 실행 시각 |
| `engine_version` | string | 예측 엔진 버전 |
| `latency_p50_ms` | float | 예측 p50 latency |
| `latency_p95_ms` | float | 예측 p95 latency |
| `latency_p99_ms` | float | 예측 p99 latency |
| `throughput_rps` | float | 예측 throughput |
| `queue_wait_ms` | float | 예측 큐 대기 시간 |
| `scaling_response_sec` | float | scale-out 반응 예측 시간 |

**자원 사용 예측:**

| 필드 | 타입 | 설명 |
|------|------|------|
| `gpu_utilization_pct` | float | 예측 GPU 사용률 |
| `gpu_memory_usage_pct` | float | 예측 GPU 메모리 사용률 |
| `cpu_utilization_pct` | float | 예측 CPU 사용률 |
| `memory_pressure_pct` | float | 예측 메모리 압박 수준 |

**비용 예측:**

| 필드 | 타입 | 설명 |
|------|------|------|
| `cost_per_hour` | float | 예측 시간당 비용 |
| `cost_per_request` | float | 예측 요청당 비용 |
| `over_provisioning_cost` | float | 과잉 프로비저닝으로 인한 낭비 비용 |

**리스크 예측:**

| 필드 | 타입 | 설명 |
|------|------|------|
| `oom_risk` | enum | `LOW` / `MEDIUM` / `HIGH` |
| `sla_violation_probability` | float | SLA 위반 확률 (0.0 ~ 1.0) |
| `scaling_miss_risk` | enum | `LOW` / `MEDIUM` / `HIGH` |
| `instability_risk` | enum | `LOW` / `MEDIUM` / `HIGH` |
| `bottlenecks` | JSON | 병목 요인 목록 및 설명 |
| `confidence_score` | float | 예측 신뢰도 (0.0 ~ 1.0) |

---

### 3.7. Recommendation

SimulationResult를 기반으로 목표에 맞는 최적 구성안을 제안한다.

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | UUID | 식별자 |
| `simulation_result_id` | UUID | 연관 예측 결과 |
| `recommended_batch_size` | int | 권장 batch size |
| `recommended_replica_count` | int | 권장 replica 수 |
| `recommended_hpa_threshold` | float | 권장 HPA threshold |
| `recommended_mig_profile` | string | 권장 MIG profile |
| `recommendation_type` | enum | `COST_MINIMIZE` / `PERF_MAXIMIZE` / `BALANCED` / `SLA_FIRST` |
| `expected_improvement` | JSON | 개선 효과 요약 (latency, cost, utilization 변화량) |
| `rationale` | string | 추천 근거 설명 (자연어) |
| `rank` | int | 추천 우선순위 |

---

### 3.8. BenchmarkRecord

실제 실험 환경에서 측정한 데이터. 예측 모델의 기반이 된다.

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | UUID | 식별자 |
| `gpu_type` | enum | 측정에 사용된 GPU 타입 |
| `model_family` | string | 측정 대상 모델 계열 |
| `batch_size` | int | 실험 batch size |
| `concurrency` | int | 실험 동시 요청 수 |
| `mig_profile` | string | 적용된 MIG profile (없으면 null) |
| `measured_latency_p95_ms` | float | 실측 p95 latency |
| `measured_throughput_rps` | float | 실측 throughput |
| `measured_gpu_util_pct` | float | 실측 GPU 사용률 |
| `measured_gpu_memory_pct` | float | 실측 GPU 메모리 사용률 |
| `runtime_engine` | enum | 사용된 runtime engine |
| `measured_at` | datetime | 측정 시각 |
| `environment_tag` | string | 측정 환경 태그 (예: `lab-a100-01`) |

---

### 3.9. FeedbackRecord

실제 배포 후 결과와 시뮬레이션 예측값을 비교하여 오차를 기록한다.

| 필드 | 타입 | 설명 |
|------|------|------|
| `id` | UUID | 식별자 |
| `simulation_result_id` | UUID | 비교 대상 예측 결과 |
| `actual_latency_p95_ms` | float | 실제 p95 latency |
| `actual_throughput_rps` | float | 실제 throughput |
| `actual_gpu_util_pct` | float | 실제 GPU 사용률 |
| `actual_cost_per_hour` | float | 실제 시간당 비용 |
| `latency_error_pct` | float | latency 예측 오차율 |
| `throughput_error_pct` | float | throughput 예측 오차율 |
| `sla_violated` | bool | 실제 SLA 위반 여부 |
| `drift_detected` | bool | 환경 drift 감지 여부 |
| `collected_at` | datetime | 실제 결과 수집 시각 |
| `source` | enum | `MANUAL` / `PROMETHEUS` / `DATADOG` |

---

## 4. 엔티티 관계도

```
WorkloadProfile ──┐
ModelProfile    ──┼──▶ Scenario ──▶ SimulationResult ──▶ Recommendation
InfraProfile    ──┤                        │
PolicyProfile   ──┘                        ▼
                                     FeedbackRecord
BenchmarkRecord ──────────────────▶ (Prediction Engine 참조)
```

**관계 정리:**

| 관계 | 카디널리티 | 설명 |
|------|-----------|------|
| Scenario → WorkloadProfile | N:1 | 여러 시나리오가 동일 프로파일 재사용 가능 |
| Scenario → ModelProfile | N:1 | 동일 |
| Scenario → InfraProfile | N:1 | 동일 |
| Scenario → PolicyProfile | N:1 | 동일 |
| Scenario → SimulationResult | 1:N | 시나리오 수정 시 재실행으로 이력 누적 |
| SimulationResult → Recommendation | 1:N | 목표 유형별 복수 추천안 제공 |
| SimulationResult → FeedbackRecord | 1:1 | 실제 배포 후 1회 피드백 연결 |
| BenchmarkRecord | 독립 | Prediction Engine이 조회하여 예측에 활용 |

---

## 5. 값 객체 (Value Objects)

엔티티에 속하지 않고 독립적으로 사용되는 불변 데이터 구조.

### 5.1. BottleneckItem

병목 분석 결과의 단일 항목.

```
BottleneckItem {
  type: enum  # GPU_MEMORY / CPU / QUEUE / SCALING / NETWORK
  severity: enum  # LOW / MEDIUM / HIGH / CRITICAL
  description: string  # 자연어 설명
  affected_metric: string  # 영향받는 지표 (예: p95_latency)
  suggestion: string  # 개선 제안
}
```

### 5.2. ImprovementDelta

추천안 적용 시 예상 개선 효과.

```
ImprovementDelta {
  latency_p95_delta_ms: float  # latency 변화량 (음수 = 개선)
  throughput_delta_rps: float  # throughput 변화량
  cost_delta_per_hour: float   # 비용 변화량 (음수 = 절감)
  gpu_util_delta_pct: float    # GPU 사용률 변화량
}
```

---

## 6. 도메인 규칙

### 6.1. 유효성 규칙 (Scenario 생성 시 검증)

- `model_profile.memory_footprint_gb` × `policy_profile.concurrency_per_replica` ≤ `infra_profile.gpu_memory_gb` × `infra_profile.gpu_count_per_node`
  → GPU 메모리 초과 시 `READY` 상태 전환 불가, 경고 반환

- `policy_profile.replica_min` ≤ `policy_profile.replica_max`

- `policy_profile.batch_size` ≥ 1

- `workload_profile.request_rate_rps` > 0

### 6.2. 예측 신뢰도 규칙

- 입력 조건과 유사한 `BenchmarkRecord`가 3개 미만인 경우 `confidence_score` ≤ 0.5로 설정하고 경고 표시
- `BenchmarkRecord`가 전혀 없는 GPU 타입에 대한 예측은 실행 불가 (MVP 제약)

### 6.3. Feedback 연결 규칙

- `FeedbackRecord`는 `SimulationResult` 1개에만 연결 가능
- 이미 FeedbackRecord가 존재하는 SimulationResult에 대한 재피드백은 새 레코드로 저장 (이력 보존)
