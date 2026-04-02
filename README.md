# Infra Simulator

GPU 인프라 구성의 성능·비용·리스크를 시뮬레이션하는 토이 프로젝트입니다.  
Rule Engine + M/M/c 큐잉 모델을 기반으로 LLM 서빙 워크로드의 지연시간, 처리량, OOM 리스크를 예측합니다.

## 주요 기능

- **시나리오 관리** — 워크로드·모델·인프라·정책 프로파일을 조합해 시나리오 생성 및 버전 관리
- **시뮬레이션 엔진** — Rule Engine + M/M/c 큐잉 모델 기반 예측 (Latency P50/P95/P99, Throughput, 비용)
- **리스크 분석** — OOM / SLA 위반 / Scaling Miss / 불안정성 리스크 자동 평가
- **최적화 추천** — Pareto 기반 Batch Size / Replica / HPA 임계값 추천
- **비교 분석** — 여러 시뮬레이션 결과 나란히 비교
- **실측 피드백** — 실제 운영 지표 입력 → 예측 오차율 및 Drift 자동 계산
- **벤치마크 관리** — CSV 일괄 업로드, 신뢰도 점수 산출에 활용
- **대시보드** — 전체 현황 통계, 최근 결과, Drift 경고 한눈에 확인
- **통화 설정** — 인프라 프로파일별 USD / KRW 개별 설정

## 기술 스택

| 영역 | 기술 |
|---|---|
| Frontend | React 18, TypeScript, Vite, Tailwind CSS, Recharts |
| Backend | FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, Alembic |
| Database | PostgreSQL 16 |
| 인프라 | Docker Compose |

## 시작하기

### 사전 준비

- [Docker](https://www.docker.com/) 및 Docker Compose 설치

### 1. 저장소 클론

```bash
git clone https://github.com/coli-bear/llm-simulator.git
cd llm-simulator
```

### 2. 환경 변수 설정

```bash
cp .env.example .env
```

기본값으로 바로 실행 가능합니다. 필요 시 `.env`에서 수정하세요.

```env
APP_ENV=development

POSTGRES_USER=infra
POSTGRES_PASSWORD=infra
POSTGRES_DB=infra_simulator
```

### 3. 실행

```bash
docker compose up -d
```

서비스가 모두 올라오면 (약 30초):

| 서비스 | URL |
|---|---|
| 프론트엔드 | http://localhost:3000 |
| 백엔드 API | http://localhost:8000 |
| API 문서 (Swagger) | http://localhost:8000/docs |

### 4. DB 마이그레이션

최초 실행 또는 신규 마이그레이션 적용 시:

```bash
docker compose exec backend alembic upgrade head
```

### 5. 종료

```bash
docker compose down
```

데이터를 초기화하려면:

```bash
docker compose down -v
```

---

## 로컬 개발 환경 (선택)

Docker 없이 직접 실행하는 경우입니다.

### Backend

```bash
cd backend

# 의존성 설치
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 환경 변수 설정
cp ../.env.example .env
# .env의 DATABASE_URL을 로컬 PostgreSQL로 수정

# DB 마이그레이션
alembic upgrade head

# 서버 실행
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend

npm install
npm run dev
```

브라우저에서 http://localhost:5173 접속

---

## 프로젝트 구조

```
infra-simulator/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # REST API 라우터
│   │   ├── domain/          # SQLAlchemy 모델, Enum
│   │   ├── engine/          # 시뮬레이션 엔진 (Rule + M/M/c)
│   │   ├── repositories/    # DB 접근 레이어
│   │   ├── schemas/         # Pydantic 스키마
│   │   └── services/        # 비즈니스 로직
│   ├── alembic/             # DB 마이그레이션
│   └── tests/
├── frontend/
│   └── src/
│       ├── api/             # API 클라이언트
│       ├── components/      # 공통 컴포넌트
│       ├── i18n/            # 다국어 (한국어/영어)
│       ├── pages/           # 페이지 컴포넌트
│       ├── types/           # TypeScript 타입
│       └── utils/
├── docs/
├── docker-compose.yml
└── .env.example
```

## 릴리스 노트

앱 내 **문서 > 릴리스 노트** 메뉴에서 확인하세요.

## 라이선스

MIT License — [LICENSE](./LICENSE) 참조

© 2026 infra-simulator contributors

---

> 이 프로젝트는 [Claude](https://claude.ai) (Anthropic)의 도움을 받아 개발되었습니다.
