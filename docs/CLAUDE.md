# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

`infra-simulator` — 배포 전 인프라 구성의 성능·비용·리스크를 예측하고 최적 구성을 추천하는 웹 기반 시뮬레이션 플랫폼 (Infra Digital Twin).

**핵심 컨셉:** 시나리오 입력 → 예측 → 비교 → 추천 → 피드백 → 모델 재보정의 선순환 구조.

## Tech Stack

| 영역 | 기술 |
|------|------|
| Backend | Python 3.11 + FastAPI + Pydantic v2 + SQLAlchemy 2.0 |
| Database | PostgreSQL 16 |
| Frontend | React 18 + TypeScript + Recharts + Tailwind CSS |
| Infra | Docker + Docker Compose |

## Project Structure

```
infra-simulator/
├── backend/
│   ├── app/
│   │   ├── api/            # FastAPI 라우터
│   │   ├── services/       # 비즈니스 로직
│   │   ├── domain/         # 엔티티, 값 객체, 도메인 규칙
│   │   ├── engine/
│   │   │   ├── rules/      # 규칙 기반 예측 (MVP 핵심)
│   │   │   ├── queueing/   # M/M/c 큐잉 모델
│   │   │   └── ml/         # ML 모델 (확장 단계)
│   │   ├── repositories/   # DB 접근 계층
│   │   └── schemas/        # Pydantic 입출력 스키마
│   ├── alembic/            # DB 마이그레이션
│   └── tests/
├── frontend/
│   └── src/
│       ├── components/
│       ├── pages/
│       ├── api/
│       └── types/
└── docs/
    └── design/             # 설계 문서
```

## Design Documents

| 문서 | 내용 |
|------|------|
| `docs/design/planning.md` | 기획안 (프로젝트 목표, 주요 기능, 로드맵) |
| `docs/design/architecture.md` | 시스템 아키텍처 (5개 레이어 구조, 데이터 흐름) |
| `docs/design/domain-model.md` | 도메인 모델 (9개 엔티티, 관계, 도메인 규칙) |
| `docs/design/api-spec.md` | REST API 명세 (엔드포인트, 요청/응답 스키마) |
| `docs/design/db-schema.md` | DB 스키마 (테이블 DDL, 인덱스 전략) |
| `docs/design/prediction-engine.md` | 예측 엔진 설계 (Rule Engine, 큐잉 모델, 리스크 산출) |

## Architecture Key Points

**5개 레이어:** Scenario → Data & Profile → Prediction → Recommendation → Feedback

**예측 엔진 (MVP):** PreValidator → RuleEngine → QueuingModel(M/M/c) → RiskAnalyzer → ResultAggregator

**MVP 제약:**
- GPU 타입은 A100 단일 지원
- 예측 엔진은 Rule + Queueing Model만 사용 (ML은 이후 단계)
- 피드백 수집은 수동 입력만 지원

**API Base URL:** `http://localhost:8000/api/v1`

## Development Commands

### Full Stack (Docker)
```bash
docker-compose up --build   # Start all services (db:5432, backend:8000, frontend:3000)
docker-compose down
```

### Backend
```bash
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload  # local dev server

# Tests
pytest                                              # all tests
pytest tests/api/test_scenarios.py::test_create_scenario_valid  # single test
pytest -k "test_health" -v                         # pattern match

# DB migrations
alembic upgrade head
alembic revision --autogenerate -m "description"

# Seed data
python seed.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev    # dev server on :3000 (proxies /api → :8000)
npm run build  # tsc + vite build
```

## Testing Notes

Backend tests use in-memory SQLite with transaction rollback (configured in `tests/conftest.py`). Tests are `asyncio_mode = "auto"` — no manual `@pytest.mark.asyncio` needed. Test layout mirrors `app/` structure under `tests/api/`, `tests/domain/`, and `tests/engine/`.
