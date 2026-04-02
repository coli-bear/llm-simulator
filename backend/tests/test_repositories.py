import pytest

from app.domain.enums import (
    ComputeIntensity, FeedbackSource, GpuType, HpaMetric,
    ObjectiveType, PrecisionType, RiskLevel, RoutingPolicy,
    RuntimeEngine, ScenarioStatus, WorkloadType,
)
from app.repositories.workload_profile_repo import WorkloadProfileRepository
from app.repositories.model_profile_repo import ModelProfileRepository
from app.repositories.infra_profile_repo import InfraProfileRepository
from app.repositories.policy_profile_repo import PolicyProfileRepository
from app.repositories.scenario_repo import ScenarioRepository
from app.repositories.simulation_result_repo import SimulationResultRepository
from app.repositories.benchmark_repo import BenchmarkRepository
from app.repositories.feedback_repo import FeedbackRepository


# ── BaseRepository CRUD ──────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_create_and_get(db_session):
    repo = WorkloadProfileRepository(db_session)
    profile = await repo.create(
        name="CRUD 테스트",
        workload_type=WorkloadType.EMBEDDING,
        request_rate_rps=10.0,
        burstiness=1.0,
        timeout_ms=3000,
    )
    assert profile.id is not None

    fetched = await repo.get(profile.id)
    assert fetched is not None
    assert fetched.name == "CRUD 테스트"


@pytest.mark.asyncio
async def test_list_with_filters(db_session):
    repo = WorkloadProfileRepository(db_session)
    await repo.create(name="A", workload_type=WorkloadType.LLM_INFERENCE,
                      request_rate_rps=10.0, burstiness=1.0, timeout_ms=3000)
    await repo.create(name="B", workload_type=WorkloadType.EMBEDDING,
                      request_rate_rps=20.0, burstiness=1.0, timeout_ms=3000)
    await repo.create(name="C", workload_type=WorkloadType.LLM_INFERENCE,
                      request_rate_rps=30.0, burstiness=1.0, timeout_ms=3000)

    items, total = await repo.list(filters={"workload_type": WorkloadType.LLM_INFERENCE})
    assert total == 2
    assert len(items) == 2


@pytest.mark.asyncio
async def test_list_pagination(db_session):
    repo = WorkloadProfileRepository(db_session)
    for i in range(5):
        await repo.create(name=f"P{i}", workload_type=WorkloadType.EMBEDDING,
                          request_rate_rps=10.0, burstiness=1.0, timeout_ms=3000)

    items, total = await repo.list(offset=0, limit=2)
    assert total == 5
    assert len(items) == 2

    items2, _ = await repo.list(offset=2, limit=2)
    assert len(items2) == 2


@pytest.mark.asyncio
async def test_update(db_session):
    repo = WorkloadProfileRepository(db_session)
    profile = await repo.create(
        name="수정 전", workload_type=WorkloadType.EMBEDDING,
        request_rate_rps=10.0, burstiness=1.0, timeout_ms=3000,
    )
    updated = await repo.update(profile, name="수정 후", request_rate_rps=50.0)
    assert updated.name == "수정 후"
    assert updated.request_rate_rps == 50.0


@pytest.mark.asyncio
async def test_delete(db_session):
    repo = WorkloadProfileRepository(db_session)
    profile = await repo.create(
        name="삭제 테스트", workload_type=WorkloadType.EMBEDDING,
        request_rate_rps=10.0, burstiness=1.0, timeout_ms=3000,
    )
    pid = profile.id
    await repo.delete(profile)
    assert await repo.get(pid) is None


@pytest.mark.asyncio
async def test_get_not_found(db_session):
    import uuid
    repo = WorkloadProfileRepository(db_session)
    result = await repo.get(uuid.uuid4())
    assert result is None


# ── ScenarioRepository ────────────────────────────────────────────────────────

async def _create_all_profiles(db_session):
    w = await WorkloadProfileRepository(db_session).create(
        name="W", workload_type=WorkloadType.EMBEDDING,
        request_rate_rps=10.0, burstiness=1.0, timeout_ms=3000,
    )
    m = await ModelProfileRepository(db_session).create(
        name="M", model_family="test", model_size_b=7.0,
        precision=PrecisionType.FP16, memory_footprint_gb=7.0,
        compute_intensity=ComputeIntensity.LOW, runtime_engine=RuntimeEngine.TRITON,
    )
    i = await InfraProfileRepository(db_session).create(
        name="I", gpu_type=GpuType.A100_80G, gpu_count_per_node=1,
        cpu_cores_per_node=32, memory_gb_per_node=256, cost_per_hour=4.0,
    )
    p = await PolicyProfileRepository(db_session).create(
        name="P", replica_min=1, replica_max=4,
        hpa_metric=HpaMetric.CPU, hpa_threshold=80.0,
    )
    return w, m, i, p


@pytest.mark.asyncio
async def test_scenario_has_profile_reference(db_session):
    w, m, i, p = await _create_all_profiles(db_session)
    repo = ScenarioRepository(db_session)
    await repo.create(
        name="참조 테스트", status=ScenarioStatus.READY,
        workload_profile_id=w.id, model_profile_id=m.id,
        infra_profile_id=i.id, policy_profile_id=p.id,
        objective=ObjectiveType.BALANCED,
    )
    assert await repo.has_profile_reference("workload_profiles", w.id) is True
    assert await repo.has_profile_reference("model_profiles", m.id) is True

    import uuid
    assert await repo.has_profile_reference("workload_profiles", uuid.uuid4()) is False


@pytest.mark.asyncio
async def test_scenario_get_with_profiles(db_session):
    w, m, i, p = await _create_all_profiles(db_session)
    repo = ScenarioRepository(db_session)
    scenario = await repo.create(
        name="프로파일 로드", status=ScenarioStatus.READY,
        workload_profile_id=w.id, model_profile_id=m.id,
        infra_profile_id=i.id, policy_profile_id=p.id,
        objective=ObjectiveType.BALANCED,
    )
    loaded = await repo.get_with_profiles(scenario.id)
    assert loaded is not None
    assert loaded.workload_profile.name == "W"
    assert loaded.model_profile.name == "M"


# ── BenchmarkRepository ──────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_benchmark_count_and_find(db_session):
    repo = BenchmarkRepository(db_session)
    for bs in [8, 16, 32]:
        await repo.create(
            gpu_type=GpuType.A100_80G, model_family="llama3",
            batch_size=bs, concurrency=4,
            measured_latency_p95_ms=100.0 * bs,
            measured_throughput_rps=50.0 / bs,
            measured_gpu_util_pct=70.0, measured_gpu_memory_pct=80.0,
            runtime_engine=RuntimeEngine.VLLM,
        )

    count = await repo.count_by_gpu_and_model(GpuType.A100_80G, "llama3")
    assert count == 3

    records = await repo.find_by_conditions(GpuType.A100_80G, "llama3", batch_size=16)
    assert len(records) == 1
    assert records[0].batch_size == 16


@pytest.mark.asyncio
async def test_benchmark_batch_size_range(db_session):
    repo = BenchmarkRepository(db_session)
    for bs in [4, 8, 16, 32]:
        await repo.create(
            gpu_type=GpuType.A100_80G, model_family="mistral",
            batch_size=bs, concurrency=2,
            measured_latency_p95_ms=100.0,
            measured_throughput_rps=50.0,
            measured_gpu_util_pct=70.0, measured_gpu_memory_pct=60.0,
            runtime_engine=RuntimeEngine.TRITON,
        )

    min_bs, max_bs = await repo.get_batch_size_range(GpuType.A100_80G, "mistral")
    assert min_bs == 4
    assert max_bs == 32


# ── SimulationResultRepository ────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_simulation_result_list_by_scenario(db_session):
    w, m, i, p = await _create_all_profiles(db_session)
    s_repo = ScenarioRepository(db_session)
    r_repo = SimulationResultRepository(db_session)

    scenario = await s_repo.create(
        name="결과 이력", status=ScenarioStatus.COMPLETED,
        workload_profile_id=w.id, model_profile_id=m.id,
        infra_profile_id=i.id, policy_profile_id=p.id,
        objective=ObjectiveType.BALANCED,
    )

    for v in ["0.1.0", "0.1.1"]:
        await r_repo.create(scenario_id=scenario.id, engine_version=v)

    results = await r_repo.list_by_scenario(scenario.id)
    assert len(results) == 2


@pytest.mark.asyncio
async def test_simulation_result_get_latest(db_session):
    w, m, i, p = await _create_all_profiles(db_session)
    s_repo = ScenarioRepository(db_session)
    r_repo = SimulationResultRepository(db_session)

    scenario = await s_repo.create(
        name="최신 결과", status=ScenarioStatus.COMPLETED,
        workload_profile_id=w.id, model_profile_id=m.id,
        infra_profile_id=i.id, policy_profile_id=p.id,
        objective=ObjectiveType.BALANCED,
    )
    await r_repo.create(scenario_id=scenario.id, engine_version="0.1.0")
    await r_repo.create(scenario_id=scenario.id, engine_version="0.2.0")

    latest = await r_repo.get_latest_by_scenario(scenario.id)
    assert latest is not None


# ── FeedbackRepository ────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_feedback_by_simulation_result(db_session):
    w, m, i, p = await _create_all_profiles(db_session)
    s_repo = ScenarioRepository(db_session)
    r_repo = SimulationResultRepository(db_session)
    f_repo = FeedbackRepository(db_session)

    scenario = await s_repo.create(
        name="피드백", status=ScenarioStatus.COMPLETED,
        workload_profile_id=w.id, model_profile_id=m.id,
        infra_profile_id=i.id, policy_profile_id=p.id,
        objective=ObjectiveType.BALANCED,
    )
    result = await r_repo.create(scenario_id=scenario.id, engine_version="0.1.0")
    await f_repo.create(
        simulation_result_id=result.id,
        actual_latency_p95_ms=100.0,
        source=FeedbackSource.MANUAL,
    )

    feedbacks = await f_repo.get_by_simulation_result(result.id)
    assert len(feedbacks) == 1
    assert feedbacks[0].actual_latency_p95_ms == 100.0
