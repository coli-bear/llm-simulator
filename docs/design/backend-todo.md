# 백엔드 구현 계획 및 TODO

## 구현 순서 원칙

1. 하위 레이어부터 상위 레이어 순으로 구현
2. 각 단계는 독립적으로 테스트 가능해야 함
3. 예측 엔진은 Rule → Queueing → (ML) 순서로 점진적 확장

---

## Phase 1. 프로젝트 셋업

### 1-1. 환경 구성
- [ ] `backend/pyproject.toml` 작성 (fastapi, sqlalchemy, pydantic, alembic, psycopg2, pytest)
- [ ] `backend/app/__init__.py` 및 디렉토리 구조 생성
- [ ] `docker-compose.yml` 작성 (backend + postgres 서비스)
- [ ] `.env.example` 작성 (DATABASE_URL, APP_ENV 등)
- [ ] FastAPI 앱 진입점 `backend/app/main.py` 작성

### 1-2. DB 연결
- [ ] SQLAlchemy async engine 설정 (`backend/app/core/database.py`)
- [ ] Alembic 초기화 (`alembic init`)
- [ ] `alembic/env.py` SQLAlchemy 모델 연동

---

## Phase 2. DB 모델 & 마이그레이션

### 2-1. Enum 타입 정의
- [ ] `backend/app/domain/enums.py` — 전체 Enum 클래스 정의
  - WorkloadType, PrecisionType, ComputeIntensity, RuntimeEngine
  - GpuType, HpaMetric, RoutingPolicy
  - ScenarioStatus, ObjectiveType, RecommendationType
  - RiskLevel, FeedbackSource

### 2-2. SQLAlchemy 모델 정의
- [ ] `backend/app/domain/models/workload_profile.py`
- [ ] `backend/app/domain/models/model_profile.py`
- [ ] `backend/app/domain/models/infra_profile.py`
- [ ] `backend/app/domain/models/policy_profile.py`
- [ ] `backend/app/domain/models/scenario.py`
- [ ] `backend/app/domain/models/simulation_result.py`
- [ ] `backend/app/domain/models/recommendation.py`
- [ ] `backend/app/domain/models/benchmark_record.py`
- [ ] `backend/app/domain/models/feedback_record.py`

### 2-3. 마이그레이션
- [ ] 초기 마이그레이션 스크립트 생성 (`alembic revision --autogenerate`)
- [ ] `alembic upgrade head` 실행 및 검증

---

## Phase 3. Pydantic 스키마

### 3-1. 프로파일 스키마
- [ ] `backend/app/schemas/workload_profile.py` (Create / Update / Response)
- [ ] `backend/app/schemas/model_profile.py`
- [ ] `backend/app/schemas/infra_profile.py`
- [ ] `backend/app/schemas/policy_profile.py`

### 3-2. 시나리오 스키마
- [ ] `backend/app/schemas/scenario.py` (Create / Update / Response / DetailResponse)

### 3-3. 시뮬레이션 스키마
- [ ] `backend/app/schemas/simulation_result.py`
  - PerformanceResult, ResourceResult, CostResult, RiskResult
  - BottleneckItem, SimulationResultResponse
- [ ] `backend/app/schemas/recommendation.py`
  - ImprovementDelta, RecommendationResponse
- [ ] `backend/app/schemas/comparison.py`

### 3-4. 기타 스키마
- [ ] `backend/app/schemas/benchmark_record.py`
- [ ] `backend/app/schemas/feedback_record.py`
- [ ] `backend/app/schemas/common.py` (공통 응답 래퍼, 에러 스키마)

---

## Phase 4. Repository 계층

- [ ] `backend/app/repositories/base.py` — 공통 CRUD 베이스 클래스
- [ ] `backend/app/repositories/workload_profile_repo.py`
- [ ] `backend/app/repositories/model_profile_repo.py`
- [ ] `backend/app/repositories/infra_profile_repo.py`
- [ ] `backend/app/repositories/policy_profile_repo.py`
- [ ] `backend/app/repositories/scenario_repo.py`
- [ ] `backend/app/repositories/simulation_result_repo.py`
- [ ] `backend/app/repositories/benchmark_repo.py`
- [ ] `backend/app/repositories/feedback_repo.py`

---

## Phase 5. 프로파일 서비스 & API

### 5-1. 서비스
- [ ] `backend/app/services/profile_service.py`
  - create / get / list / update / delete (4개 프로파일 공통)
  - 삭제 시 연결된 시나리오 존재 여부 검증

### 5-2. API 라우터
- [ ] `backend/app/api/v1/profiles/workloads.py`
- [ ] `backend/app/api/v1/profiles/models.py`
- [ ] `backend/app/api/v1/profiles/infra.py`
- [ ] `backend/app/api/v1/profiles/policies.py`
- [ ] `backend/app/api/v1/router.py` — 라우터 통합

### 5-3. 테스트
- [ ] `backend/tests/api/test_workload_profiles.py` — CRUD 시나리오
- [ ] `backend/tests/api/test_model_profiles.py`
- [ ] `backend/tests/api/test_infra_profiles.py`
- [ ] `backend/tests/api/test_policy_profiles.py`

---

## Phase 6. 시나리오 서비스 & API

### 6-1. 도메인 규칙 (Validator)
- [ ] `backend/app/domain/validators/scenario_validator.py`
  - GPU 메모리 적합성 검사
  - replica_min ≤ replica_max 검사
  - 입력 범위 경계 검사

### 6-2. 서비스
- [ ] `backend/app/services/scenario_service.py`
  - create (유효성 검증 포함) / get / list / update / delete
  - `RUNNING` 상태에서 수정 차단

### 6-3. API 라우터
- [ ] `backend/app/api/v1/scenarios.py`
  - POST `/scenarios`
  - GET `/scenarios`
  - GET `/scenarios/{id}`
  - PUT `/scenarios/{id}`
  - DELETE `/scenarios/{id}`

### 6-4. 테스트
- [ ] `backend/tests/api/test_scenarios.py`
- [ ] `backend/tests/domain/test_scenario_validator.py`

---

## Phase 7. 예측 엔진 (핵심)

### 7-1. 사전 검증기
- [ ] `backend/app/engine/pre_validator.py`
  - GPU 메모리 적합성 검사
  - Benchmark 데이터 충분성 검사 (최소 3개)
  - 입력 범위 경계 검사

### 7-2. Rule Engine
- [ ] `backend/app/engine/rules/gpu_memory_estimator.py` — GPU 메모리 사용률 추정
- [ ] `backend/app/engine/rules/replica_estimator.py` — 최소 필요 replica 추정
- [ ] `backend/app/engine/rules/timeout_risk_detector.py` — Timeout 위험성 판단
- [ ] `backend/app/engine/rules/batch_risk_detector.py` — Batch size 위험성 판단
- [ ] `backend/app/engine/rules/rule_engine.py` — 위 모듈 통합

### 7-3. Queueing Model
- [ ] `backend/app/engine/queueing/erlang_c.py` — Erlang C 공식 구현
- [ ] `backend/app/engine/queueing/response_time_estimator.py` — p50/p95/p99 추정
- [ ] `backend/app/engine/queueing/saturation_detector.py` — saturation 구간 탐지
- [ ] `backend/app/engine/queueing/scaling_simulator.py` — Autoscaling 반응 시뮬레이션
- [ ] `backend/app/engine/queueing/queueing_model.py` — 위 모듈 통합

### 7-4. Risk Analyzer
- [ ] `backend/app/engine/risk_analyzer.py`
  - OOM Risk 산출
  - SLA Violation Probability 산출
  - Scaling Miss Risk 산출
  - Bottleneck 분석 및 BottleneckItem 생성

### 7-5. 비용 추정기
- [ ] `backend/app/engine/cost_estimator.py`
  - active_replica 추정
  - cost_per_hour / cost_per_request / over_provisioning_cost 계산

### 7-6. 신뢰도 산출기
- [ ] `backend/app/engine/confidence_calculator.py`

### 7-7. 예측 파이프라인 통합
- [ ] `backend/app/engine/prediction_pipeline.py`
  - PreValidator → RuleEngine → QueuingModel → RiskAnalyzer → CostEstimator → ConfidenceCalculator
  - SimulationResult 조합

### 7-8. 테스트
- [ ] `backend/tests/engine/test_rule_engine.py`
- [ ] `backend/tests/engine/test_queueing_model.py`
- [ ] `backend/tests/engine/test_risk_analyzer.py`
- [ ] `backend/tests/engine/test_prediction_pipeline.py` — 통합 테스트

---

## Phase 8. 추천 엔진

- [ ] `backend/app/engine/recommendation/search_space.py` — 탐색 공간 정의
- [ ] `backend/app/engine/recommendation/pareto.py` — Pareto optimal 후보 추출
- [ ] `backend/app/engine/recommendation/ranker.py` — 목표별 랭킹 정렬
- [ ] `backend/app/engine/recommendation/recommendation_engine.py` — 통합
- [ ] `backend/tests/engine/test_recommendation_engine.py`

---

## Phase 9. 시뮬레이션 & 비교 API

### 9-1. 서비스
- [ ] `backend/app/services/simulation_service.py`
  - simulate(scenario_id) — PredictionPipeline + RecommendationEngine 실행
  - get_result / list_results

### 9-2. API 라우터
- [ ] `backend/app/api/v1/simulations.py`
  - POST `/scenarios/{id}/simulate`
  - GET `/scenarios/{id}/results`
  - GET `/simulations/{result_id}`
  - POST `/comparisons`

### 9-3. 테스트
- [ ] `backend/tests/api/test_simulations.py`
- [ ] `backend/tests/api/test_comparisons.py`

---

## Phase 10. Benchmark & Feedback API

- [ ] `backend/app/services/benchmark_service.py`
- [ ] `backend/app/services/feedback_service.py` — 오차율 자동 계산, drift 탐지
- [ ] `backend/app/api/v1/benchmarks.py`
- [ ] `backend/app/api/v1/feedback.py`
- [ ] `backend/tests/api/test_benchmarks.py`
- [ ] `backend/tests/api/test_feedback.py`

---

## 진행 순서 요약

```
Phase 1 (셋업)
    ↓
Phase 2 (DB 모델)
    ↓
Phase 3 (스키마)
    ↓
Phase 4 (Repository)
    ↓
Phase 5 (프로파일 API)  ← 여기서 첫 번째 동작 확인
    ↓
Phase 6 (시나리오 API)
    ↓
Phase 7 (예측 엔진)     ← 핵심, 가장 많은 시간 소요
    ↓
Phase 8 (추천 엔진)
    ↓
Phase 9 (시뮬레이션 API) ← 두 번째 동작 확인 (MVP 완성)
    ↓
Phase 10 (Benchmark / Feedback API)
```

---

## 완료 기준 (MVP)

- [ ] 4개 프로파일 CRUD 동작
- [ ] 시나리오 생성 시 GPU 메모리 유효성 검증 동작
- [ ] BenchmarkRecord 3개 이상 등록 시 시뮬레이션 실행 가능
- [ ] 시뮬레이션 결과에 latency / utilization / cost / risk / bottleneck 포함
- [ ] 추천안 1개 이상 생성
- [ ] 2개 이상 시나리오 비교 동작
- [ ] Feedback 등록 시 오차율 자동 계산
