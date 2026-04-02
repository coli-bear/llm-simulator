import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.main import app

# 테스트용 인메모리 SQLite
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="session")
async def engine():
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(engine):
    """각 테스트마다 독립적인 세션 (롤백으로 격리)"""
    async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        async with session.begin():
            yield session
            await session.rollback()


@pytest_asyncio.fixture
async def client(db_session):
    """FastAPI 테스트 클라이언트 — DB 세션을 오버라이드"""
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


# ── 공통 픽스처 ───────────────────────────────────────────────────────────────

@pytest.fixture
def workload_profile_data():
    return {
        "name": "LLM 일반 트래픽",
        "workload_type": "LLM_INFERENCE",
        "request_rate_rps": 50.0,
        "burstiness": 2.5,
        "input_token_length": 512,
        "output_token_length": 256,
        "timeout_ms": 3000,
    }


@pytest.fixture
def model_profile_data():
    return {
        "name": "Llama3-70B FP16",
        "model_family": "llama3",
        "model_size_b": 70.0,
        "precision": "FP16",
        "memory_footprint_gb": 140.0,
        "compute_intensity": "HIGH",
        "runtime_engine": "VLLM",
        "supports_dynamic_batching": True,
    }


@pytest.fixture
def infra_profile_data():
    return {
        "name": "A100 x4 노드",
        "gpu_type": "A100_80G",
        "gpu_count_per_node": 4,
        "mig_enabled": False,
        "cpu_cores_per_node": 96,
        "memory_gb_per_node": 512,
        "node_count": 2,
        "cost_per_hour": 12.0,
    }


@pytest.fixture
def policy_profile_data():
    return {
        "name": "HPA GPU 75% 정책",
        "replica_min": 2,
        "replica_max": 8,
        "hpa_metric": "GPU_UTIL",
        "hpa_threshold": 75.0,
        "scale_up_cooldown_sec": 60,
        "scale_down_cooldown_sec": 300,
        "batch_size": 16,
        "concurrency_per_replica": 4,
        "routing_policy": "LEAST_CONN",
    }
