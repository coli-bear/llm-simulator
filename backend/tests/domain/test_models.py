import uuid
import pytest
import pytest_asyncio

from app.domain.models import (
    BenchmarkRecord,
    FeedbackRecord,
    InfraProfile,
    ModelProfile,
    PolicyProfile,
    Recommendation,
    Scenario,
    SimulationResult,
    WorkloadProfile,
)
from app.domain.enums import (
    ComputeIntensity,
    GpuType,
    HpaMetric,
    ObjectiveType,
    PrecisionType,
    RecommendationType,
    RiskLevel,
    RoutingPolicy,
    RuntimeEngine,
    ScenarioStatus,
    WorkloadType,
    FeedbackSource,
)


@pytest_asyncio.fixture
async def workload_profile(db_session):
    profile = WorkloadProfile(
        name="테스트 워크로드",
        workload_type=WorkloadType.LLM_INFERENCE,
        request_rate_rps=50.0,
        burstiness=2.0,
        timeout_ms=3000,
    )
    db_session.add(profile)
    await db_session.flush()
    return profile


@pytest_asyncio.fixture
async def model_profile(db_session):
    profile = ModelProfile(
        name="테스트 모델",
        model_family="llama3",
        model_size_b=70.0,
        precision=PrecisionType.FP16,
        memory_footprint_gb=140.0,
        compute_intensity=ComputeIntensity.HIGH,
        runtime_engine=RuntimeEngine.VLLM,
        supports_dynamic_batching=True,
    )
    db_session.add(profile)
    await db_session.flush()
    return profile


@pytest_asyncio.fixture
async def infra_profile(db_session):
    profile = InfraProfile(
        name="테스트 인프라",
        gpu_type=GpuType.A100_80G,
        gpu_count_per_node=4,
        mig_enabled=False,
        cpu_cores_per_node=96,
        memory_gb_per_node=512,
        node_count=2,
        cost_per_hour=12.0,
    )
    db_session.add(profile)
    await db_session.flush()
    return profile


@pytest_asyncio.fixture
async def policy_profile(db_session):
    profile = PolicyProfile(
        name="테스트 정책",
        replica_min=2,
        replica_max=8,
        hpa_metric=HpaMetric.GPU_UTIL,
        hpa_threshold=75.0,
        batch_size=16,
        concurrency_per_replica=4,
        routing_policy=RoutingPolicy.LEAST_CONN,
    )
    db_session.add(profile)
    await db_session.flush()
    return profile


@pytest_asyncio.fixture
async def scenario(db_session, workload_profile, model_profile, infra_profile, policy_profile):
    s = Scenario(
        name="테스트 시나리오",
        status=ScenarioStatus.READY,
        workload_profile_id=workload_profile.id,
        model_profile_id=model_profile.id,
        infra_profile_id=infra_profile.id,
        policy_profile_id=policy_profile.id,
        objective=ObjectiveType.BALANCED,
        sla_target_p95_ms=2000,
    )
    db_session.add(s)
    await db_session.flush()
    return s


# ── 모델 생성 테스트 ──────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_workload_profile_creation(db_session):
    profile = WorkloadProfile(
        name="생성 테스트",
        workload_type=WorkloadType.EMBEDDING,
        request_rate_rps=10.0,
        burstiness=1.0,
        timeout_ms=5000,
    )
    db_session.add(profile)
    await db_session.flush()

    assert profile.id is not None
    assert isinstance(profile.id, uuid.UUID)
    assert profile.name == "생성 테스트"
    assert profile.workload_type == WorkloadType.EMBEDDING


@pytest.mark.asyncio
async def test_model_profile_creation(db_session):
    profile = ModelProfile(
        name="모델 테스트",
        model_family="mistral",
        model_size_b=7.0,
        precision=PrecisionType.INT8,
        memory_footprint_gb=7.0,
        compute_intensity=ComputeIntensity.MEDIUM,
        runtime_engine=RuntimeEngine.TRITON,
    )
    db_session.add(profile)
    await db_session.flush()

    assert profile.id is not None
    assert profile.supports_dynamic_batching is False  # 기본값 확인


@pytest.mark.asyncio
async def test_infra_profile_defaults(db_session):
    profile = InfraProfile(
        name="인프라 기본값 테스트",
        gpu_type=GpuType.A100_40G,
        gpu_count_per_node=2,
        cpu_cores_per_node=32,
        memory_gb_per_node=256,
        cost_per_hour=8.0,
    )
    db_session.add(profile)
    await db_session.flush()

    assert profile.node_count == 1       # 기본값
    assert profile.mig_enabled is False  # 기본값


@pytest.mark.asyncio
async def test_policy_profile_defaults(db_session):
    profile = PolicyProfile(
        name="정책 기본값 테스트",
        replica_min=1,
        replica_max=4,
        hpa_metric=HpaMetric.CPU,
        hpa_threshold=80.0,
    )
    db_session.add(profile)
    await db_session.flush()

    assert profile.batch_size == 1
    assert profile.concurrency_per_replica == 1
    assert profile.scale_up_cooldown_sec == 60
    assert profile.scale_down_cooldown_sec == 300
    assert profile.routing_policy == RoutingPolicy.ROUND_ROBIN


@pytest.mark.asyncio
async def test_scenario_creation(db_session, scenario):
    assert scenario.id is not None
    assert scenario.status == ScenarioStatus.READY
    assert scenario.objective == ObjectiveType.BALANCED


@pytest.mark.asyncio
async def test_simulation_result_creation(db_session, scenario):
    result = SimulationResult(
        scenario_id=scenario.id,
        engine_version="0.1.0",
        latency_p95_ms=890.0,
        throughput_rps=45.2,
        gpu_utilization_pct=82.0,
        gpu_memory_usage_pct=91.0,
        cost_per_hour=9.6,
        oom_risk=RiskLevel.HIGH,
        sla_violation_probability=0.23,
        confidence_score=0.78,
        bottlenecks=[{"type": "GPU_MEMORY", "severity": "HIGH"}],
    )
    db_session.add(result)
    await db_session.flush()

    assert result.id is not None
    assert result.oom_risk == RiskLevel.HIGH
    assert result.bottlenecks[0]["type"] == "GPU_MEMORY"


@pytest.mark.asyncio
async def test_recommendation_creation(db_session, scenario):
    result = SimulationResult(
        scenario_id=scenario.id,
        engine_version="0.1.0",
    )
    db_session.add(result)
    await db_session.flush()

    rec = Recommendation(
        simulation_result_id=result.id,
        recommendation_type=RecommendationType.COST_MINIMIZE,
        recommended_batch_size=8,
        recommended_replica_count=3,
        rank=1,
        rationale="batch_size 축소로 GPU 메모리 여유 확보",
        expected_improvement={"latency_p95_delta_ms": -210.0, "cost_delta_per_hour": 2.4},
    )
    db_session.add(rec)
    await db_session.flush()

    assert rec.id is not None
    assert rec.rank == 1
    assert rec.expected_improvement["cost_delta_per_hour"] == 2.4


@pytest.mark.asyncio
async def test_benchmark_record_creation(db_session):
    record = BenchmarkRecord(
        gpu_type=GpuType.A100_80G,
        model_family="llama3",
        batch_size=16,
        concurrency=4,
        measured_latency_p95_ms=870.0,
        measured_throughput_rps=44.5,
        measured_gpu_util_pct=80.0,
        measured_gpu_memory_pct=88.0,
        runtime_engine=RuntimeEngine.VLLM,
        environment_tag="lab-a100-01",
    )
    db_session.add(record)
    await db_session.flush()

    assert record.id is not None
    assert record.gpu_type == GpuType.A100_80G


@pytest.mark.asyncio
async def test_feedback_record_creation(db_session, scenario):
    result = SimulationResult(
        scenario_id=scenario.id,
        engine_version="0.1.0",
        latency_p95_ms=890.0,
    )
    db_session.add(result)
    await db_session.flush()

    feedback = FeedbackRecord(
        simulation_result_id=result.id,
        actual_latency_p95_ms=950.0,
        actual_throughput_rps=43.1,
        latency_error_pct=6.7,
        sla_violated=False,
        drift_detected=False,
        source=FeedbackSource.MANUAL,
    )
    db_session.add(feedback)
    await db_session.flush()

    assert feedback.id is not None
    assert feedback.latency_error_pct == 6.7
    assert feedback.sla_violated is False
