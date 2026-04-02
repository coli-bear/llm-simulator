# DB 스키마 설계서

## 1. 개요

본 문서는 Infra Simulation Engine의 PostgreSQL 테이블 구조, 인덱스 전략, 관계를 정의한다. 도메인 모델 설계서의 엔티티를 그대로 매핑한다.

**컨벤션:**
- 테이블명: 복수형 스네이크 케이스 (`scenarios`, `workload_profiles`)
- PK: UUID (`gen_random_uuid()`)
- 타임스탬프: `created_at`, `updated_at` 모든 테이블에 포함
- Enum: PostgreSQL native enum 타입 사용
- Soft delete 미사용 — 삭제 시 실제 제거 (연관 제약 검사 후)

---

## 2. Enum 타입 정의

```sql
CREATE TYPE workload_type AS ENUM (
    'LLM_INFERENCE', 'IMAGE_INFERENCE', 'EMBEDDING', 'CUSTOM'
);

CREATE TYPE precision_type AS ENUM (
    'FP32', 'FP16', 'BF16', 'INT8', 'INT4'
);

CREATE TYPE compute_intensity AS ENUM (
    'LOW', 'MEDIUM', 'HIGH'
);

CREATE TYPE runtime_engine AS ENUM (
    'TRITON', 'VLLM', 'TGI', 'CUSTOM'
);

CREATE TYPE gpu_type AS ENUM (
    'A100_40G', 'A100_80G', 'H100', 'V100'
);

CREATE TYPE hpa_metric AS ENUM (
    'CPU', 'GPU_UTIL', 'RPS', 'QUEUE_LENGTH'
);

CREATE TYPE routing_policy AS ENUM (
    'ROUND_ROBIN', 'LEAST_CONN', 'RANDOM'
);

CREATE TYPE scenario_status AS ENUM (
    'DRAFT', 'READY', 'RUNNING', 'COMPLETED', 'FAILED'
);

CREATE TYPE objective_type AS ENUM (
    'COST_MINIMIZE', 'PERF_MAXIMIZE', 'BALANCED', 'SLA_FIRST'
);

CREATE TYPE recommendation_type AS ENUM (
    'COST_MINIMIZE', 'PERF_MAXIMIZE', 'BALANCED', 'SLA_FIRST'
);

CREATE TYPE risk_level AS ENUM (
    'LOW', 'MEDIUM', 'HIGH', 'CRITICAL'
);

CREATE TYPE feedback_source AS ENUM (
    'MANUAL', 'PROMETHEUS', 'DATADOG'
);
```

---

## 3. 테이블 정의

### 3.1. workload_profiles

```sql
CREATE TABLE workload_profiles (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                VARCHAR(100) NOT NULL,
    workload_type       workload_type NOT NULL,
    request_rate_rps    FLOAT NOT NULL CHECK (request_rate_rps > 0),
    burstiness          FLOAT NOT NULL DEFAULT 1.0 CHECK (burstiness >= 1.0),
    payload_size_kb     FLOAT,
    input_token_length  INT,
    output_token_length INT,
    request_mix         JSONB,
    timeout_ms          INT NOT NULL DEFAULT 3000 CHECK (timeout_ms > 0),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

---

### 3.2. model_profiles

```sql
CREATE TABLE model_profiles (
    id                         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                       VARCHAR(100) NOT NULL,
    model_family               VARCHAR(100) NOT NULL,
    model_size_b               FLOAT NOT NULL CHECK (model_size_b > 0),
    precision                  precision_type NOT NULL,
    memory_footprint_gb        FLOAT NOT NULL CHECK (memory_footprint_gb > 0),
    compute_intensity          compute_intensity NOT NULL,
    runtime_engine             runtime_engine NOT NULL,
    supports_dynamic_batching  BOOLEAN NOT NULL DEFAULT false,
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                 TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

---

### 3.3. infra_profiles

```sql
CREATE TABLE infra_profiles (
    id                     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                   VARCHAR(100) NOT NULL,
    gpu_type               gpu_type NOT NULL,
    gpu_count_per_node     INT NOT NULL CHECK (gpu_count_per_node > 0),
    mig_enabled            BOOLEAN NOT NULL DEFAULT false,
    mig_profile            VARCHAR(50),
    cpu_cores_per_node     INT NOT NULL CHECK (cpu_cores_per_node > 0),
    memory_gb_per_node     INT NOT NULL CHECK (memory_gb_per_node > 0),
    node_count             INT NOT NULL DEFAULT 1 CHECK (node_count > 0),
    network_bandwidth_gbps FLOAT,
    cost_per_hour          FLOAT NOT NULL CHECK (cost_per_hour >= 0),
    created_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at             TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

---

### 3.4. policy_profiles

```sql
CREATE TABLE policy_profiles (
    id                        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                      VARCHAR(100) NOT NULL,
    replica_min               INT NOT NULL DEFAULT 1 CHECK (replica_min >= 1),
    replica_max               INT NOT NULL CHECK (replica_max >= replica_min),
    hpa_metric                hpa_metric NOT NULL,
    hpa_threshold             FLOAT NOT NULL CHECK (hpa_threshold BETWEEN 0 AND 100),
    scale_up_cooldown_sec     INT NOT NULL DEFAULT 60,
    scale_down_cooldown_sec   INT NOT NULL DEFAULT 300,
    batch_size                INT NOT NULL DEFAULT 1 CHECK (batch_size >= 1),
    max_queue_delay_ms        INT,
    concurrency_per_replica   INT NOT NULL DEFAULT 1 CHECK (concurrency_per_replica >= 1),
    routing_policy            routing_policy NOT NULL DEFAULT 'ROUND_ROBIN',
    created_at                TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at                TIMESTAMPTZ NOT NULL DEFAULT now()
);
```

---

### 3.5. scenarios

```sql
CREATE TABLE scenarios (
    id                    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name                  VARCHAR(200) NOT NULL,
    description           TEXT,
    status                scenario_status NOT NULL DEFAULT 'DRAFT',
    workload_profile_id   UUID NOT NULL REFERENCES workload_profiles(id),
    model_profile_id      UUID NOT NULL REFERENCES model_profiles(id),
    infra_profile_id      UUID NOT NULL REFERENCES infra_profiles(id),
    policy_profile_id     UUID NOT NULL REFERENCES policy_profiles(id),
    objective             objective_type NOT NULL DEFAULT 'BALANCED',
    sla_target_p95_ms     INT,
    cost_limit_per_hour   FLOAT,
    created_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_scenarios_status ON scenarios(status);
CREATE INDEX idx_scenarios_objective ON scenarios(objective);
CREATE INDEX idx_scenarios_created_at ON scenarios(created_at DESC);
```

---

### 3.6. simulation_results

```sql
CREATE TABLE simulation_results (
    id                       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scenario_id              UUID NOT NULL REFERENCES scenarios(id) ON DELETE CASCADE,
    predicted_at             TIMESTAMPTZ NOT NULL DEFAULT now(),
    engine_version           VARCHAR(20) NOT NULL,

    -- 성능 예측
    latency_p50_ms           FLOAT,
    latency_p95_ms           FLOAT,
    latency_p99_ms           FLOAT,
    throughput_rps           FLOAT,
    queue_wait_ms            FLOAT,
    scaling_response_sec     FLOAT,

    -- 자원 예측
    gpu_utilization_pct      FLOAT,
    gpu_memory_usage_pct     FLOAT,
    cpu_utilization_pct      FLOAT,
    memory_pressure_pct      FLOAT,

    -- 비용 예측
    cost_per_hour            FLOAT,
    cost_per_request         FLOAT,
    over_provisioning_cost   FLOAT,

    -- 리스크 예측
    oom_risk                 risk_level,
    sla_violation_probability FLOAT CHECK (sla_violation_probability BETWEEN 0 AND 1),
    scaling_miss_risk        risk_level,
    instability_risk         risk_level,
    bottlenecks              JSONB,

    -- 신뢰도
    confidence_score         FLOAT CHECK (confidence_score BETWEEN 0 AND 1),

    created_at               TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_sim_results_scenario_id ON simulation_results(scenario_id);
CREATE INDEX idx_sim_results_predicted_at ON simulation_results(predicted_at DESC);
```

---

### 3.7. recommendations

```sql
CREATE TABLE recommendations (
    id                         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    simulation_result_id       UUID NOT NULL REFERENCES simulation_results(id) ON DELETE CASCADE,
    recommendation_type        recommendation_type NOT NULL,
    recommended_batch_size     INT,
    recommended_replica_count  INT,
    recommended_hpa_threshold  FLOAT,
    recommended_mig_profile    VARCHAR(50),
    expected_improvement       JSONB,       -- ImprovementDelta
    rationale                  TEXT,
    rank                       INT NOT NULL DEFAULT 1 CHECK (rank >= 1),
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_recommendations_result_id ON recommendations(simulation_result_id);
CREATE INDEX idx_recommendations_type ON recommendations(recommendation_type);
```

---

### 3.8. benchmark_records

```sql
CREATE TABLE benchmark_records (
    id                         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    gpu_type                   gpu_type NOT NULL,
    model_family               VARCHAR(100) NOT NULL,
    batch_size                 INT NOT NULL CHECK (batch_size >= 1),
    concurrency                INT NOT NULL CHECK (concurrency >= 1),
    mig_profile                VARCHAR(50),
    measured_latency_p95_ms    FLOAT NOT NULL,
    measured_throughput_rps    FLOAT NOT NULL,
    measured_gpu_util_pct      FLOAT NOT NULL CHECK (measured_gpu_util_pct BETWEEN 0 AND 100),
    measured_gpu_memory_pct    FLOAT NOT NULL CHECK (measured_gpu_memory_pct BETWEEN 0 AND 100),
    runtime_engine             runtime_engine NOT NULL,
    environment_tag            VARCHAR(100),
    measured_at                TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_benchmark_gpu_model ON benchmark_records(gpu_type, model_family);
CREATE INDEX idx_benchmark_batch_concurrency ON benchmark_records(batch_size, concurrency);
CREATE INDEX idx_benchmark_measured_at ON benchmark_records(measured_at DESC);
```

---

### 3.9. feedback_records

```sql
CREATE TABLE feedback_records (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    simulation_result_id    UUID NOT NULL REFERENCES simulation_results(id),
    actual_latency_p95_ms   FLOAT,
    actual_throughput_rps   FLOAT,
    actual_gpu_util_pct     FLOAT,
    actual_cost_per_hour    FLOAT,
    latency_error_pct       FLOAT,
    throughput_error_pct    FLOAT,
    sla_violated            BOOLEAN NOT NULL DEFAULT false,
    drift_detected          BOOLEAN NOT NULL DEFAULT false,
    source                  feedback_source NOT NULL DEFAULT 'MANUAL',
    collected_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX idx_feedback_result_id ON feedback_records(simulation_result_id);
CREATE INDEX idx_feedback_collected_at ON feedback_records(collected_at DESC);
```

---

## 4. 관계 다이어그램

```
workload_profiles ──┐
model_profiles    ──┼──▶ scenarios ──▶ simulation_results ──▶ recommendations
infra_profiles    ──┤                          │
policy_profiles   ──┘                          ▼
                                         feedback_records

benchmark_records (독립 — Prediction Engine이 직접 조회)
```

---

## 5. 인덱스 전략 요약

| 테이블 | 인덱스 컬럼 | 목적 |
|--------|------------|------|
| `scenarios` | `status`, `objective` | 상태/목표별 필터링 |
| `scenarios` | `created_at DESC` | 최신순 목록 조회 |
| `simulation_results` | `scenario_id` | 시나리오별 결과 이력 |
| `simulation_results` | `predicted_at DESC` | 최신 결과 조회 |
| `recommendations` | `simulation_result_id` | 결과별 추천 목록 |
| `benchmark_records` | `gpu_type, model_family` | 예측 엔진 데이터 조회 |
| `benchmark_records` | `batch_size, concurrency` | 유사 조건 검색 |
| `feedback_records` | `simulation_result_id` | 결과별 피드백 조회 |

---

## 6. 마이그레이션 전략

- 마이그레이션 도구: **Alembic** (SQLAlchemy 연동)
- 파일 위치: `backend/alembic/versions/`
- 네이밍: `{timestamp}_{description}.py` (예: `20260327_initial_schema.py`)
- 운영 환경 마이그레이션은 `alembic upgrade head` 명령으로 적용
- Downgrade 스크립트 필수 작성
