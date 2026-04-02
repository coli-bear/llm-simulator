# API 설계서

## 1. 개요

본 문서는 Infra Simulation Engine의 REST API 엔드포인트를 정의한다. 모든 API는 FastAPI 기반으로 구현되며 JSON 형식으로 통신한다.

**Base URL:** `http://localhost:8000/api/v1`

**공통 응답 형식:**

```json
// 성공
{
  "data": { ... },
  "meta": { "total": 10, "page": 1 }  // 목록 조회 시
}

// 실패
{
  "error": {
    "code": "SCENARIO_NOT_FOUND",
    "message": "시나리오를 찾을 수 없습니다.",
    "detail": { ... }
  }
}
```

**공통 에러 코드:**

| 코드 | HTTP Status | 설명 |
|------|-------------|------|
| `VALIDATION_ERROR` | 422 | 입력값 유효성 검증 실패 |
| `NOT_FOUND` | 404 | 리소스 없음 |
| `CONFLICT` | 409 | 중복 또는 상태 충돌 |
| `SIMULATION_FAILED` | 500 | 예측 엔진 실행 오류 |
| `INSUFFICIENT_BENCHMARK` | 422 | 예측 기반 데이터 부족 |

---

## 2. 프로파일 API

### 2.1. WorkloadProfile

#### `POST /profiles/workloads`

워크로드 프로파일 생성.

**Request Body:**
```json
{
  "name": "LLM 일반 트래픽",
  "workload_type": "LLM_INFERENCE",
  "request_rate_rps": 50.0,
  "burstiness": 2.5,
  "payload_size_kb": 4.0,
  "input_token_length": 512,
  "output_token_length": 256,
  "request_mix": { "heavy": 0.2, "light": 0.8 },
  "timeout_ms": 3000
}
```

**Response `201`:**
```json
{
  "data": {
    "id": "uuid",
    "name": "LLM 일반 트래픽",
    "workload_type": "LLM_INFERENCE",
    ...
    "created_at": "2026-03-27T00:00:00Z"
  }
}
```

#### `GET /profiles/workloads`

워크로드 프로파일 목록 조회.

**Query Params:** `workload_type`, `page`, `size`

#### `GET /profiles/workloads/{id}`

워크로드 프로파일 단건 조회.

#### `PUT /profiles/workloads/{id}`

워크로드 프로파일 수정.

#### `DELETE /profiles/workloads/{id}`

워크로드 프로파일 삭제. 연결된 시나리오가 있을 경우 `409` 반환.

---

### 2.2. ModelProfile

#### `POST /profiles/models`

**Request Body:**
```json
{
  "name": "Llama3-70B FP16",
  "model_family": "llama3",
  "model_size_b": 70.0,
  "precision": "FP16",
  "memory_footprint_gb": 140.0,
  "compute_intensity": "HIGH",
  "runtime_engine": "VLLM",
  "supports_dynamic_batching": true
}
```

**Response `201`:** 생성된 ModelProfile 반환.

#### `GET /profiles/models`

**Query Params:** `model_family`, `runtime_engine`, `precision`

#### `GET /profiles/models/{id}`

#### `PUT /profiles/models/{id}`

#### `DELETE /profiles/models/{id}`

---

### 2.3. InfraProfile

#### `POST /profiles/infra`

**Request Body:**
```json
{
  "name": "A100 x4 노드",
  "gpu_type": "A100_80G",
  "gpu_count_per_node": 4,
  "mig_enabled": false,
  "mig_profile": null,
  "cpu_cores_per_node": 96,
  "memory_gb_per_node": 512,
  "node_count": 2,
  "network_bandwidth_gbps": 200.0,
  "cost_per_hour": 12.0
}
```

**Response `201`:** 생성된 InfraProfile 반환.

#### `GET /profiles/infra`

**Query Params:** `gpu_type`, `mig_enabled`

#### `GET /profiles/infra/{id}`

#### `PUT /profiles/infra/{id}`

#### `DELETE /profiles/infra/{id}`

---

### 2.4. PolicyProfile

#### `POST /profiles/policies`

**Request Body:**
```json
{
  "name": "HPA GPU 75% 정책",
  "replica_min": 2,
  "replica_max": 8,
  "hpa_metric": "GPU_UTIL",
  "hpa_threshold": 75.0,
  "scale_up_cooldown_sec": 60,
  "scale_down_cooldown_sec": 300,
  "batch_size": 16,
  "max_queue_delay_ms": 500,
  "concurrency_per_replica": 4,
  "routing_policy": "LEAST_CONN"
}
```

**Response `201`:** 생성된 PolicyProfile 반환.

#### `GET /profiles/policies`

#### `GET /profiles/policies/{id}`

#### `PUT /profiles/policies/{id}`

#### `DELETE /profiles/policies/{id}`

---

## 3. 시나리오 API

### `POST /scenarios`

시나리오 생성. 4개 프로파일 ID를 조합하고, 목표 및 SLA 조건을 설정한다.

**Request Body:**
```json
{
  "name": "LLM 서빙 - 비용 최소화 시나리오",
  "description": "야간 저트래픽 구간 최소 비용 구성 검토",
  "workload_profile_id": "uuid-workload",
  "model_profile_id": "uuid-model",
  "infra_profile_id": "uuid-infra",
  "policy_profile_id": "uuid-policy",
  "objective": "COST_MINIMIZE",
  "sla_target_p95_ms": 2000,
  "cost_limit_per_hour": 10.0
}
```

**Response `201`:**
```json
{
  "data": {
    "id": "uuid-scenario",
    "name": "LLM 서빙 - 비용 최소화 시나리오",
    "status": "READY",
    ...
  }
}
```

**유효성 검증 실패 예시 (`422`):**
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "GPU 메모리가 부족합니다.",
    "detail": {
      "required_gb": 560.0,
      "available_gb": 320.0
    }
  }
}
```

---

### `GET /scenarios`

시나리오 목록 조회.

**Query Params:** `status`, `objective`, `page`, `size`

---

### `GET /scenarios/{id}`

시나리오 단건 조회 (프로파일 정보 포함).

**Response `200`:**
```json
{
  "data": {
    "id": "uuid-scenario",
    "status": "COMPLETED",
    "workload_profile": { ... },
    "model_profile": { ... },
    "infra_profile": { ... },
    "policy_profile": { ... },
    "latest_result_id": "uuid-result"
  }
}
```

---

### `PUT /scenarios/{id}`

시나리오 수정. `RUNNING` 상태에서는 수정 불가 (`409` 반환).

---

### `DELETE /scenarios/{id}`

시나리오 삭제. 연관 결과도 함께 삭제.

---

## 4. 시뮬레이션 API

### `POST /scenarios/{id}/simulate`

시나리오를 기반으로 시뮬레이션을 실행한다. 동기 처리 (MVP).

**Request Body:** 없음 (시나리오에 정의된 조건 사용)

**Response `200`:**
```json
{
  "data": {
    "simulation_result": {
      "id": "uuid-result",
      "scenario_id": "uuid-scenario",
      "predicted_at": "2026-03-27T10:00:00Z",
      "engine_version": "0.1.0",
      "performance": {
        "latency_p50_ms": 320.0,
        "latency_p95_ms": 890.0,
        "latency_p99_ms": 1450.0,
        "throughput_rps": 45.2,
        "queue_wait_ms": 120.0,
        "scaling_response_sec": 45.0
      },
      "resources": {
        "gpu_utilization_pct": 82.0,
        "gpu_memory_usage_pct": 91.0,
        "cpu_utilization_pct": 34.0,
        "memory_pressure_pct": 48.0
      },
      "cost": {
        "cost_per_hour": 9.6,
        "cost_per_request": 0.000059,
        "over_provisioning_cost": 1.2
      },
      "risk": {
        "oom_risk": "HIGH",
        "sla_violation_probability": 0.23,
        "scaling_miss_risk": "MEDIUM",
        "instability_risk": "LOW",
        "bottlenecks": [
          {
            "type": "GPU_MEMORY",
            "severity": "HIGH",
            "description": "GPU 메모리 사용률이 91%로 OOM 위험이 높습니다.",
            "affected_metric": "gpu_memory_usage_pct",
            "suggestion": "batch_size를 16에서 8로 줄이거나 replica를 추가하세요."
          }
        ]
      },
      "confidence_score": 0.78
    },
    "recommendations": [
      {
        "id": "uuid-rec-1",
        "recommendation_type": "COST_MINIMIZE",
        "recommended_batch_size": 8,
        "recommended_replica_count": 3,
        "recommended_hpa_threshold": 70.0,
        "recommended_mig_profile": null,
        "rank": 1,
        "rationale": "batch_size 축소로 GPU 메모리 여유를 확보하고 replica 1개 추가로 SLA 위반 확률을 0.05 미만으로 낮출 수 있습니다.",
        "expected_improvement": {
          "latency_p95_delta_ms": -210.0,
          "throughput_delta_rps": -3.1,
          "cost_delta_per_hour": 2.4,
          "gpu_util_delta_pct": -15.0
        }
      }
    ]
  }
}
```

**예측 데이터 부족 시 (`422`):**
```json
{
  "error": {
    "code": "INSUFFICIENT_BENCHMARK",
    "message": "해당 GPU 타입에 대한 benchmark 데이터가 부족합니다.",
    "detail": {
      "gpu_type": "A100_80G",
      "available_records": 1,
      "required_minimum": 3
    }
  }
}
```

---

### `GET /scenarios/{id}/results`

시나리오의 시뮬레이션 결과 이력 조회.

**Response `200`:**
```json
{
  "data": [
    {
      "id": "uuid-result",
      "predicted_at": "2026-03-27T10:00:00Z",
      "latency_p95_ms": 890.0,
      "sla_violation_probability": 0.23,
      "cost_per_hour": 9.6,
      "confidence_score": 0.78
    }
  ],
  "meta": { "total": 5 }
}
```

---

### `GET /simulations/{result_id}`

시뮬레이션 결과 단건 전체 조회.

---

## 5. 비교 API

### `POST /comparisons`

여러 시나리오를 나란히 비교한다.

**Request Body:**
```json
{
  "name": "batch size 비교",
  "scenario_ids": ["uuid-scenario-1", "uuid-scenario-2", "uuid-scenario-3"]
}
```

**Response `200`:**
```json
{
  "data": {
    "comparison_name": "batch size 비교",
    "scenarios": [
      {
        "scenario_id": "uuid-scenario-1",
        "scenario_name": "batch_size=8",
        "latency_p95_ms": 680.0,
        "throughput_rps": 38.0,
        "cost_per_hour": 11.2,
        "gpu_utilization_pct": 68.0,
        "sla_violation_probability": 0.04,
        "oom_risk": "LOW"
      },
      {
        "scenario_id": "uuid-scenario-2",
        "scenario_name": "batch_size=16",
        "latency_p95_ms": 890.0,
        "throughput_rps": 45.2,
        "cost_per_hour": 9.6,
        "gpu_utilization_pct": 82.0,
        "sla_violation_probability": 0.23,
        "oom_risk": "HIGH"
      }
    ],
    "best_by": {
      "cost": "uuid-scenario-2",
      "latency": "uuid-scenario-1",
      "sla_safety": "uuid-scenario-1"
    }
  }
}
```

---

## 6. 피드백 API

### `POST /simulations/{result_id}/feedback`

실제 배포 후 결과를 기록한다.

**Request Body:**
```json
{
  "actual_latency_p95_ms": 950.0,
  "actual_throughput_rps": 43.1,
  "actual_gpu_util_pct": 85.0,
  "actual_cost_per_hour": 10.1,
  "sla_violated": false,
  "source": "MANUAL"
}
```

**Response `201`:**
```json
{
  "data": {
    "id": "uuid-feedback",
    "simulation_result_id": "uuid-result",
    "latency_error_pct": 6.7,
    "throughput_error_pct": 4.6,
    "sla_violated": false,
    "drift_detected": false,
    "collected_at": "2026-03-27T18:00:00Z"
  }
}
```

---

### `GET /simulations/{result_id}/feedback`

피드백 레코드 조회.

---

## 7. Benchmark API

### `POST /benchmarks`

실측 실험 데이터 등록.

**Request Body:**
```json
{
  "gpu_type": "A100_80G",
  "model_family": "llama3",
  "batch_size": 16,
  "concurrency": 4,
  "mig_profile": null,
  "measured_latency_p95_ms": 870.0,
  "measured_throughput_rps": 44.5,
  "measured_gpu_util_pct": 80.0,
  "measured_gpu_memory_pct": 88.0,
  "runtime_engine": "VLLM",
  "environment_tag": "lab-a100-01"
}
```

**Response `201`:** 등록된 BenchmarkRecord 반환.

---

### `GET /benchmarks`

Benchmark 레코드 목록 조회.

**Query Params:** `gpu_type`, `model_family`, `batch_size`, `runtime_engine`

---

## 8. 엔드포인트 요약

| Method | Path | 설명 |
|--------|------|------|
| POST | `/profiles/workloads` | 워크로드 프로파일 생성 |
| GET | `/profiles/workloads` | 워크로드 프로파일 목록 |
| GET | `/profiles/workloads/{id}` | 워크로드 프로파일 조회 |
| PUT | `/profiles/workloads/{id}` | 워크로드 프로파일 수정 |
| DELETE | `/profiles/workloads/{id}` | 워크로드 프로파일 삭제 |
| POST | `/profiles/models` | 모델 프로파일 생성 |
| GET | `/profiles/models` | 모델 프로파일 목록 |
| GET | `/profiles/models/{id}` | 모델 프로파일 조회 |
| PUT | `/profiles/models/{id}` | 모델 프로파일 수정 |
| DELETE | `/profiles/models/{id}` | 모델 프로파일 삭제 |
| POST | `/profiles/infra` | 인프라 프로파일 생성 |
| GET | `/profiles/infra` | 인프라 프로파일 목록 |
| GET | `/profiles/infra/{id}` | 인프라 프로파일 조회 |
| PUT | `/profiles/infra/{id}` | 인프라 프로파일 수정 |
| DELETE | `/profiles/infra/{id}` | 인프라 프로파일 삭제 |
| POST | `/profiles/policies` | 정책 프로파일 생성 |
| GET | `/profiles/policies` | 정책 프로파일 목록 |
| GET | `/profiles/policies/{id}` | 정책 프로파일 조회 |
| PUT | `/profiles/policies/{id}` | 정책 프로파일 수정 |
| DELETE | `/profiles/policies/{id}` | 정책 프로파일 삭제 |
| POST | `/scenarios` | 시나리오 생성 |
| GET | `/scenarios` | 시나리오 목록 |
| GET | `/scenarios/{id}` | 시나리오 조회 |
| PUT | `/scenarios/{id}` | 시나리오 수정 |
| DELETE | `/scenarios/{id}` | 시나리오 삭제 |
| POST | `/scenarios/{id}/simulate` | 시뮬레이션 실행 |
| GET | `/scenarios/{id}/results` | 시뮬레이션 결과 이력 |
| GET | `/simulations/{result_id}` | 시뮬레이션 결과 조회 |
| POST | `/comparisons` | 시나리오 비교 |
| POST | `/simulations/{result_id}/feedback` | 피드백 등록 |
| GET | `/simulations/{result_id}/feedback` | 피드백 조회 |
| POST | `/benchmarks` | Benchmark 데이터 등록 |
| GET | `/benchmarks` | Benchmark 목록 |
