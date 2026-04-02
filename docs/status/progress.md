# 구현 현황 (as of 2026-04-01)

## 요약

MVP 백엔드는 Phase 1~10 전 구간이 구현 완료되었고, 프론트엔드도 핵심 페이지와 API 연동이 완성된 상태.
`backend-todo.md`의 세부 파일 분할 구조와 실제 구현의 파일 배치가 다소 다르지만 기능상 동등하게 구현됨.

---

## 백엔드

### Phase 1 — 프로젝트 셋업 ✅
- `pyproject.toml` (FastAPI, SQLAlchemy 2.0, Pydantic v2, Alembic, pytest-asyncio)
- `docker-compose.yml` (backend:8000 + postgres:5432 + frontend:3000)
- `.env.example`, `app/main.py`, `app/core/config.py`
- SQLAlchemy async engine (`app/core/database.py`)
- Alembic 초기화 및 `alembic/env.py` 연동 완료

### Phase 2 — DB 모델 & 마이그레이션 ✅
- `app/domain/enums.py` — 전체 Enum 클래스 정의 완료
  - WorkloadType, PrecisionType, ComputeIntensity, RuntimeEngine
  - GpuType, HpaMetric, RoutingPolicy
  - ScenarioStatus, ObjectiveType, RecommendationType
  - RiskLevel, FeedbackSource
- SQLAlchemy 모델 9개 모두 구현
  - `workload_profile`, `model_profile`, `infra_profile`, `policy_profile`
  - `scenario`, `scenario_version` (버전 스냅샷용)
  - `simulation_result`, `recommendation`
  - `benchmark_record`, `feedback_record`
- Alembic 마이그레이션 2개
  - `a12c12acc4ef` — 초기 스키마
  - `b7f3e9d1a2c4` — 시나리오 버전 관리 테이블 추가

### Phase 3 — Pydantic 스키마 ✅
- 프로파일 스키마 4종 (Create / Update / Response)
- `scenario.py` — Create / Update / Response / DetailResponse / ScenarioVersionResponse
- `simulation_result.py` — PerformanceResult, ResourceResult, CostResult, RiskResult, BottleneckItem, SimulationResultResponse, SimulateResponse
- `comparison.py`, `benchmark_record.py`, `feedback_record.py`, `common.py`

### Phase 4 — Repository 계층 ✅
- `base.py` — 공통 CRUD 베이스 (get / list / create / update / delete)
- 프로파일 repo 4종 + `scenario_repo`, `scenario_version_repo`, `simulation_result_repo`, `benchmark_repo`, `feedback_repo`

### Phase 5 — 프로파일 서비스 & API ✅
- `profile_service.py` — CRUD + 삭제 시 연결 시나리오 검증
- API: `profiles/workloads.py`, `profiles/models.py`, `profiles/infra.py`, `profiles/policies.py`
- `router.py` — 전체 라우터 통합

### Phase 6 — 시나리오 서비스 & API ✅
- `domain/validators/scenario_validator.py` — GPU 메모리 적합성, replica min≤max, 입력 범위 검사
- `scenario_service.py` — CRUD + RUNNING 상태 수정·삭제 차단 + 버전 스냅샷 자동 저장 + 변경 이력(changes) 추적
- API: POST/GET/PUT/DELETE `/scenarios` + GET `/scenarios/{id}/versions`

> **계획 대비 추가 구현:** 버전 스냅샷(`scenario_version`) 및 변경 이력 추적이 설계 문서에 없던 기능으로 추가됨.

### Phase 7 — 예측 엔진 ✅

설계 문서에서는 파일을 세분화하도록 계획했지만, 실제 구현은 아래와 같이 통합·단순화됨.

| 계획 파일 | 실제 구현 위치 |
|---|---|
| `pre_validator.py` | `engine/rules/pre_validator.py` ✅ |
| `gpu_memory_estimator.py`, `replica_estimator.py`, `timeout_risk_detector.py`, `batch_risk_detector.py`, `rule_engine.py` | `engine/rules/rule_engine.py`에 통합 ✅ |
| `erlang_c.py`, `response_time_estimator.py`, `saturation_detector.py`, `scaling_simulator.py`, `queueing_model.py` | `engine/queueing/mmc_model.py`에 통합 ✅ |
| `risk_analyzer.py` | `engine/rules/risk_analyzer.py` ✅ |
| `cost_estimator.py`, `confidence_calculator.py`, `prediction_pipeline.py` | `engine/simulation_runner.py`에 통합 ✅ |

**구현 내용:**
- PreValidator — GPU 메모리 적합성, Benchmark 충분성 (최소 3개), 입력 범위 검사
- RuleEngine — GPU 메모리 사용률, GPU/CPU 이용률, 최소 replica 추정, timeout 위험, batch size 위험 탐지
- MMCModel — M/M/c 큐잉 모델, Erlang C 공식, p50/p95/p99 latency 추정, Autoscaling 시뮬레이션, saturation 처리
- RiskAnalyzer — OOM Risk, SLA Violation Probability, Scaling Miss Risk, Instability Risk, Bottleneck 분류
- SimulationRunner — 전체 파이프라인 통합 + 비용 추정 + 신뢰도 점수 계산

### Phase 8 — 추천 엔진 ✅

| 계획 파일 | 실제 구현 위치 |
|---|---|
| `search_space.py`, `pareto.py`, `ranker.py`, `recommendation_engine.py` | `engine/recommendation/recommendation_engine.py`에 통합 ✅ |

**구현 내용:**
- 탐색 공간: batch_size (×0.5, ×1, ×2) × replica (±1, ±2) × hpa_threshold (5종) 조합
- Pareto optimal 필터 (latency_p95 vs cost_per_hour 2-objective)
- ObjectiveType별 랭킹: COST_MINIMIZE, PERF_MAXIMIZE, BALANCED, SLA_FIRST
- 추천 이유 (rationale) 자동 생성

### Phase 9 — 시뮬레이션 API ✅
- `POST /scenarios/{id}/simulate` — SimulationRunner 실행 + 추천 반환
- `GET /scenarios/{id}/results` — 결과 목록
- `GET /results/{result_id}` — 결과 상세 + 추천 포함

> **미구현:** `POST /comparisons` 엔드포인트 (백엔드 비교 API). 프론트엔드에서 결과 ID별로 개별 조회 후 클라이언트 사이드 비교로 처리 중.

### Phase 10 — Benchmark & Feedback API ✅
- `benchmarks.py` — BenchmarkRecord CRUD
- Feedback: `simulations.py`에 통합
  - `POST /simulations/{result_id}/feedback` — 오차율 자동 계산, drift 탐지 (>20% 오차 시)
  - `GET /simulations/{result_id}/feedback`

> **미구현:** 별도 `feedback_service.py` 파일 (API 핸들러에서 직접 처리). 기능상 동등.

---

## 프론트엔드

### 구현 완료
| 파일 | 내용 |
|---|---|
| `pages/ScenarioListPage.tsx` | 시나리오 목록, 상태 필터, 시뮬레이션 실행 버튼 |
| `pages/ScenarioCreatePage.tsx` | 시나리오 생성 폼 (프로파일 4종 선택) |
| `pages/ScenarioDetailPage.tsx` | 시나리오 상세 + 결과 목록 + 버전 이력 |
| `pages/ScenarioEditPage.tsx` | 시나리오 수정 폼 |
| `pages/SimulationResultPage.tsx` | 시뮬레이션 결과 대시보드 + 추천 + 피드백 입력 |
| `pages/ProfilesPage.tsx` | 4개 프로파일 CRUD 탭 UI |
| `pages/BenchmarksPage.tsx` | 벤치마크 레코드 등록·조회 |
| `pages/CompareResultsPage.tsx` | 다중 결과 비교 (클라이언트 사이드) |
| `components/Layout.tsx` | 사이드바 네비게이션 |
| `components/RiskBadge.tsx` | RiskLevel 뱃지 |
| `components/BottleneckList.tsx` | 병목 목록 표시 |
| `components/charts/LatencyChart.tsx` | p50/p95/p99 latency 바 차트 |
| `components/charts/ResourceChart.tsx` | GPU/CPU 사용률 차트 |
| `api/` | client, scenarios, simulations, profiles, benchmarks, feedback |
| `types/` | scenario, simulation, profiles, benchmark, feedback, common |

### 라우팅
```
/                    → /scenarios (리다이렉트)
/scenarios           → ScenarioListPage
/scenarios/new       → ScenarioCreatePage
/scenarios/:id       → ScenarioDetailPage
/results/:resultId   → SimulationResultPage
/profiles            → ProfilesPage
/benchmarks          → BenchmarksPage
/compare             → CompareResultsPage
```

---

## 테스트

| 영역 | 파일 | 라인 수 |
|---|---|---|
| API — 프로파일 4종 | test_workload/model/infra/policy_profiles.py | 285 |
| API — 시나리오 | test_scenarios.py | 212 |
| API — 시뮬레이션 | test_simulations.py | 209 |
| API — 벤치마크 | test_benchmarks.py | 104 |
| Engine — Rule Engine | test_rule_engine.py | 109 |
| Engine — MMC Model | test_mmc_model.py | 66 |
| Engine — Risk Analyzer | test_risk_analyzer.py | 105 |
| Engine — 추천 엔진 | test_recommendation_engine.py | 153 |
| Domain — 모델 / Enum / 예외 / Validator | 4개 파일 | 519 |
| 기타 (health, schemas, repos) | 3개 파일 | ~150 |

> **미작성:** `test_comparisons.py`, `test_prediction_pipeline.py` (통합 테스트)

---

## MVP 완료 기준 대비 현황

| 기준 | 상태 |
|---|---|
| 4개 프로파일 CRUD 동작 | ✅ |
| 시나리오 생성 시 GPU 메모리 유효성 검증 | ✅ |
| BenchmarkRecord 3개 이상 시 시뮬레이션 실행 | ✅ |
| 결과에 latency / utilization / cost / risk / bottleneck 포함 | ✅ |
| 추천안 1개 이상 생성 | ✅ (4가지 목표별 추천) |
| 2개 이상 시나리오 비교 동작 | ✅ 백엔드 POST /comparisons + 프론트 클라이언트 사이드 비교 모두 동작 |
| Feedback 등록 시 오차율 자동 계산 | ✅ |

---

## 잔여 작업 (우선순위 순)

### 완료 (2026-04-01)
- ~~`POST /comparisons` 백엔드 API~~ → `api/v1/comparisons.py` 구현, `test_comparisons.py` 6개 테스트 통과
- ~~`ScenarioEditPage` 라우트 누락~~ → `App.tsx`에 `/scenarios/:id/edit` 라우트 추가
- ~~`test_prediction_pipeline.py`~~ → SimulationRunner 통합 테스트 18개 통과 (총 195개)

### 낮음 (확장 단계)
2. **ML 엔진** (`engine/ml/`) — 설계 문서 기준 Phase 2 확장 항목
3. **피드백 drift 재보정 파이프라인** — 현재 drift 탐지만 있고 재학습 로직 없음