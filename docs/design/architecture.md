# 아키텍처 설계서

## 1. 개요

Infra Simulation Engine은 배포 전 인프라 구성의 성능·비용·리스크를 예측하고 최적 구성을 추천하는 웹 기반 시뮬레이션 플랫폼이다. 본 문서는 전체 시스템의 구조, 컴포넌트 간 관계, 데이터 흐름을 정의한다.

---

## 2. 시스템 전체 구조

```
┌─────────────────────────────────────────────────────────┐
│                        Client                           │
│                 React + TypeScript (SPA)                │
└──────────────────────────┬──────────────────────────────┘
                           │ HTTP/REST
┌──────────────────────────▼──────────────────────────────┐
│                      API Gateway                        │
│                  FastAPI (Python)                       │
├──────────────┬───────────┬──────────────┬───────────────┤
│   Scenario   │  Profile  │  Prediction  │ Recommendation│
│   Service    │  Service  │   Service    │    Service    │
└──────┬───────┴─────┬─────┴──────┬───────┴───────┬───────┘
       │             │            │               │
┌──────▼─────────────▼────────────▼───────────────▼───────┐
│                    Domain Layer                         │
│           Entities / Business Logic / Rules             │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│                  Infrastructure Layer                   │
│              PostgreSQL / Cache / Storage               │
└─────────────────────────────────────────────────────────┘
```

---

## 3. 레이어 구조

시스템은 기능 책임에 따라 5개 레이어로 분리된다.

### 3.1. Scenario Layer

사용자가 정의한 시뮬레이션 조건의 생명주기를 관리한다.

**책임:**
- 시나리오 생성 / 수정 / 삭제
- 입력값 유효성 검증 (GPU 메모리 초과 여부, replica 범위 등)
- 시나리오 템플릿 관리
- 비교 대상 시나리오 그룹 관리

**외부 인터페이스:**
- 프론트엔드로부터 시나리오 입력을 받는다
- 검증된 시나리오를 Prediction Layer로 전달한다

### 3.2. Data & Profile Layer

예측의 기반이 되는 실측 데이터와 프로파일을 관리한다.

**책임:**
- Workload / Model / Infra / Policy 프로파일 저장 및 조회
- Benchmark 결과 저장 (실험 이력 포함)
- 예측 결과 및 실제 운영 결과 저장
- 프로파일 버전 관리

**외부 인터페이스:**
- Prediction Layer에 학습 데이터 및 프로파일을 제공한다
- Feedback Layer로부터 실제 운영 결과를 수신한다

### 3.3. Prediction Layer

시나리오와 프로파일을 입력받아 예측 결과를 산출하는 핵심 엔진이다.

**책임:**
- latency / throughput / utilization / cost 예측
- risk score 산출 (OOM, SLA 위반, instability)
- 병목 요인 분석 및 설명 생성
- 예측 신뢰도 계산

**예측 방식 (MVP → 확장):**

```
MVP 단계
├── Rule Engine     : 메모리 적합성, replica 최소 요구량, timeout 위험성
└── Queueing Model  : M/M/c 큐 기반 응답시간 추정, saturation 구간 탐지

ML 확장 단계
└── ML Model        : p95 latency 회귀, SLA 위반 분류, 비용 예측
```

**외부 인터페이스:**
- Scenario Layer로부터 시나리오를 수신한다
- Data & Profile Layer로부터 프로파일과 benchmark 데이터를 조회한다
- Recommendation Layer에 예측 결과를 전달한다

### 3.4. Recommendation Layer

예측 결과를 바탕으로 사용자 목표에 맞는 최적 구성안을 탐색하고 추천한다.

**책임:**
- 목표 함수 기반 후보 구성 탐색 (비용 최소 / 성능 최대 / 균형)
- Pareto optimal 후보 추출
- 구성안 간 trade-off 설명 생성
- 추천안 랭킹 및 개선 효과 예측

**외부 인터페이스:**
- Prediction Layer로부터 예측 결과를 수신한다
- 추천 결과를 API를 통해 프론트엔드에 반환한다

### 3.5. Feedback Layer

실제 배포 결과를 수집하여 예측 모델의 정확도를 지속 개선한다.

**책임:**
- 실제 운영 metric 수집 (외부 연동 또는 수동 입력)
- 예측값과 실제값 오차 분석
- 환경 변화에 따른 drift 탐지
- 모델 재보정 트리거 (MVP에서는 수동, 이후 자동화)

**외부 인터페이스:**
- 외부 모니터링 시스템 (Prometheus, Datadog 등)과 연동 가능
- Data & Profile Layer에 실제 결과를 저장한다

---

## 4. 컴포넌트 다이어그램

```
┌──────────────────── Frontend ────────────────────────────┐
│  ScenarioForm  │  ResultDashboard  │  ComparisonView     │
└────────────────────────┬─────────────────────────────────┘
                         │
┌────────────────── API Layer ─────────────────────────────┐
│  /scenarios  │  /simulations  │  /recommendations        │
│  /profiles   │  /benchmarks   │  /feedback               │
└──────┬───────┴──────┬──────────┴──────────┬──────────────┘
       │              │                     │
┌──────▼──────┐ ┌─────▼──────┐ ┌───────────▼─────────────┐
│  Scenario   │ │  Profile   │ │     Simulation Runner    │
│  Service    │ │  Service   │ │  Prediction + Recommend  │
└──────┬──────┘ └─────┬──────┘ └───────────┬─────────────┘
       │              │                    │
┌──────▼──────────────▼────────────────────▼──────────────┐
│                   Repository Layer                      │
│     ScenarioRepo │ ProfileRepo │ ResultRepo             │
└─────────────────────────┬───────────────────────────────┘
                          │
                   ┌──────▼──────┐
                   │ PostgreSQL  │
                   └─────────────┘
```

---

## 5. 데이터 흐름

### 5.1. 시뮬레이션 실행 흐름

```
1. 사용자가 시나리오 입력 (워크로드 / 인프라 / 정책 프로파일)
2. Scenario Service → 입력값 유효성 검증
3. Simulation Runner → Profile Service에서 관련 프로파일 조회
4. Prediction Engine → 예측 결과 산출
   a. Rule Engine: 메모리 적합성, 기본 위험성 판단
   b. Queueing Model: 응답시간, saturation 추정
5. Recommendation Engine → Pareto 후보 탐색 및 추천안 생성
6. 결과 저장 (Result Repository)
7. 프론트엔드에 예측 결과 + 추천안 반환
```

### 5.2. 피드백 수집 흐름

```
1. 실제 배포 후 운영 metric 수집 (수동 입력 or 외부 연동)
2. Feedback Service → 해당 시나리오의 예측값과 대조
3. 오차 계산 및 drift 여부 판단
4. 오차 데이터 저장 → 추후 모델 보정에 활용
```

---

## 6. 기술 스택

| 영역 | 기술 | 선택 이유 |
|------|------|-----------|
| Backend | Python 3.11 + FastAPI | 규칙 기반 MVP에서 ML 확장까지 언어 변경 없이 가능 |
| Data Validation | Pydantic v2 | 복잡한 입력/출력 스키마를 타입 안전하게 정의 |
| ORM | SQLAlchemy 2.0 | 비동기 지원, PostgreSQL과 궁합 우수 |
| Database | PostgreSQL 16 | 시나리오/프로파일/결과 이력 관계형 관리 |
| Frontend | React 18 + TypeScript | 데이터 시각화 및 비교 UI에 강함 |
| UI Framework | Tailwind CSS | 빠른 대시보드 스타일링 |
| Chart | Recharts | latency 분포, utilization 그래프 |
| Containerization | Docker + Docker Compose | 로컬 개발 환경 일관성 |

---

## 7. 디렉토리 구조

```
infra-simulator/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI 라우터 (엔드포인트 정의)
│   │   ├── services/       # 비즈니스 로직 (Scenario, Prediction, Recommendation)
│   │   ├── domain/         # 엔티티, 값 객체, 도메인 규칙
│   │   ├── engine/
│   │   │   ├── rules/      # 규칙 기반 예측 로직
│   │   │   ├── queueing/   # 큐잉 모델 기반 추정
│   │   │   └── ml/         # ML 모델 (확장 단계)
│   │   ├── repositories/   # DB 접근 계층
│   │   └── schemas/        # Pydantic 입출력 스키마
│   ├── tests/
│   └── pyproject.toml
├── frontend/
│   ├── src/
│   │   ├── components/     # UI 컴포넌트
│   │   ├── pages/          # 화면 단위 구성
│   │   ├── api/            # 백엔드 API 호출
│   │   └── types/          # TypeScript 타입 정의
│   └── package.json
└── docs/
    └── design/
```

---

## 8. MVP 제약 및 확장 경로

### MVP 단계 제약

- 예측 엔진은 Rule Engine + Queueing Model만 사용
- GPU 타입은 A100 단일 지원
- 피드백 수집은 수동 입력만 지원
- 단일 클러스터 환경 가정

### 확장 경로

```
MVP
 └─▶ ML 예측 모델 추가 (scikit-learn → 이후 PyTorch)
      └─▶ 다중 GPU 타입 지원
           └─▶ 외부 모니터링 자동 연동 (Prometheus)
                └─▶ 자동 모델 재보정 파이프라인
```
