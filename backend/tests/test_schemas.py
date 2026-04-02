import pytest
from pydantic import ValidationError

from app.schemas.workload_profile import WorkloadProfileCreate, WorkloadProfileUpdate
from app.schemas.model_profile import ModelProfileCreate
from app.schemas.infra_profile import InfraProfileCreate
from app.schemas.policy_profile import PolicyProfileCreate
from app.schemas.scenario import ScenarioCreate
from app.schemas.benchmark_record import BenchmarkRecordCreate
from app.schemas.feedback_record import FeedbackRecordCreate
from app.schemas.comparison import ComparisonRequest
from app.schemas.simulation_result import BottleneckItem, ImprovementDelta


# ── WorkloadProfile ───────────────────────────────────────────────────────────

def test_workload_profile_create_valid(workload_profile_data):
    schema = WorkloadProfileCreate(**workload_profile_data)
    assert schema.name == "LLM 일반 트래픽"
    assert schema.request_rate_rps == 50.0


def test_workload_profile_llm_requires_token_lengths():
    with pytest.raises(ValidationError) as exc:
        WorkloadProfileCreate(
            name="LLM 테스트",
            workload_type="LLM_INFERENCE",
            request_rate_rps=10.0,
            timeout_ms=3000,
            # input/output_token_length 누락
        )
    assert "input_token_length" in str(exc.value)


def test_workload_profile_request_rate_must_be_positive():
    with pytest.raises(ValidationError):
        WorkloadProfileCreate(
            name="테스트",
            workload_type="EMBEDDING",
            request_rate_rps=0,  # gt=0 위반
            timeout_ms=3000,
        )


def test_workload_profile_burstiness_minimum():
    with pytest.raises(ValidationError):
        WorkloadProfileCreate(
            name="테스트",
            workload_type="EMBEDDING",
            request_rate_rps=10.0,
            burstiness=0.5,  # ge=1.0 위반
            timeout_ms=3000,
        )


def test_workload_profile_update_partial():
    schema = WorkloadProfileUpdate(request_rate_rps=100.0)
    assert schema.request_rate_rps == 100.0
    assert schema.name is None  # 나머지 None


# ── ModelProfile ──────────────────────────────────────────────────────────────

def test_model_profile_create_valid(model_profile_data):
    schema = ModelProfileCreate(**model_profile_data)
    assert schema.model_family == "llama3"
    assert schema.supports_dynamic_batching is True


def test_model_profile_size_must_be_positive():
    with pytest.raises(ValidationError):
        ModelProfileCreate(
            name="테스트",
            model_family="llama3",
            model_size_b=0,  # gt=0 위반
            precision="FP16",
            memory_footprint_gb=140.0,
            compute_intensity="HIGH",
            runtime_engine="VLLM",
        )


def test_model_profile_invalid_precision():
    with pytest.raises(ValidationError):
        ModelProfileCreate(
            name="테스트",
            model_family="llama3",
            model_size_b=7.0,
            precision="FP8",  # 존재하지 않는 enum
            memory_footprint_gb=7.0,
            compute_intensity="HIGH",
            runtime_engine="VLLM",
        )


# ── InfraProfile ──────────────────────────────────────────────────────────────

def test_infra_profile_create_valid(infra_profile_data):
    schema = InfraProfileCreate(**infra_profile_data)
    assert schema.gpu_type == "A100_80G"
    assert schema.mig_enabled is False


def test_infra_profile_mig_enabled_requires_profile():
    with pytest.raises(ValidationError) as exc:
        InfraProfileCreate(
            name="테스트",
            gpu_type="A100_80G",
            gpu_count_per_node=4,
            mig_enabled=True,
            mig_profile=None,  # mig_enabled=True인데 profile 없음
            cpu_cores_per_node=96,
            memory_gb_per_node=512,
            cost_per_hour=12.0,
        )
    assert "mig_profile" in str(exc.value)


def test_infra_profile_mig_disabled_no_profile():
    with pytest.raises(ValidationError) as exc:
        InfraProfileCreate(
            name="테스트",
            gpu_type="A100_80G",
            gpu_count_per_node=4,
            mig_enabled=False,
            mig_profile="3g.40gb",  # mig_enabled=False인데 profile 있음
            cpu_cores_per_node=96,
            memory_gb_per_node=512,
            cost_per_hour=12.0,
        )
    assert "mig_profile" in str(exc.value)


def test_infra_profile_cost_cannot_be_negative():
    with pytest.raises(ValidationError):
        InfraProfileCreate(
            name="테스트",
            gpu_type="A100_80G",
            gpu_count_per_node=4,
            cpu_cores_per_node=96,
            memory_gb_per_node=512,
            cost_per_hour=-1.0,  # ge=0 위반
        )


# ── PolicyProfile ─────────────────────────────────────────────────────────────

def test_policy_profile_create_valid(policy_profile_data):
    schema = PolicyProfileCreate(**policy_profile_data)
    assert schema.replica_min == 2
    assert schema.replica_max == 8


def test_policy_profile_replica_min_gt_max():
    with pytest.raises(ValidationError) as exc:
        PolicyProfileCreate(
            name="테스트",
            replica_min=8,
            replica_max=2,  # min > max 위반
            hpa_metric="GPU_UTIL",
            hpa_threshold=75.0,
        )
    assert "replica_min" in str(exc.value)


def test_policy_profile_hpa_threshold_range():
    with pytest.raises(ValidationError):
        PolicyProfileCreate(
            name="테스트",
            replica_min=1,
            replica_max=4,
            hpa_metric="GPU_UTIL",
            hpa_threshold=110.0,  # le=100 위반
        )


def test_policy_profile_defaults():
    schema = PolicyProfileCreate(
        name="기본값 테스트",
        replica_min=1,
        replica_max=4,
        hpa_metric="CPU",
        hpa_threshold=80.0,
    )
    assert schema.batch_size == 1
    assert schema.concurrency_per_replica == 1
    assert schema.routing_policy == "ROUND_ROBIN"


# ── Scenario ──────────────────────────────────────────────────────────────────

def test_scenario_create_valid():
    import uuid
    schema = ScenarioCreate(
        name="테스트 시나리오",
        workload_profile_id=uuid.uuid4(),
        model_profile_id=uuid.uuid4(),
        infra_profile_id=uuid.uuid4(),
        policy_profile_id=uuid.uuid4(),
        sla_target_p95_ms=2000,
    )
    assert schema.objective == "BALANCED"  # 기본값


def test_scenario_sla_must_be_positive():
    import uuid
    with pytest.raises(ValidationError):
        ScenarioCreate(
            name="테스트",
            workload_profile_id=uuid.uuid4(),
            model_profile_id=uuid.uuid4(),
            infra_profile_id=uuid.uuid4(),
            policy_profile_id=uuid.uuid4(),
            sla_target_p95_ms=0,  # gt=0 위반
        )


# ── BenchmarkRecord ───────────────────────────────────────────────────────────

def test_benchmark_record_valid():
    schema = BenchmarkRecordCreate(
        gpu_type="A100_80G",
        model_family="llama3",
        batch_size=16,
        concurrency=4,
        measured_latency_p95_ms=870.0,
        measured_throughput_rps=44.5,
        measured_gpu_util_pct=80.0,
        measured_gpu_memory_pct=88.0,
        runtime_engine="VLLM",
    )
    assert schema.batch_size == 16


def test_benchmark_gpu_util_range():
    with pytest.raises(ValidationError):
        BenchmarkRecordCreate(
            gpu_type="A100_80G",
            model_family="llama3",
            batch_size=16,
            concurrency=4,
            measured_latency_p95_ms=870.0,
            measured_throughput_rps=44.5,
            measured_gpu_util_pct=110.0,  # le=100 위반
            measured_gpu_memory_pct=88.0,
            runtime_engine="VLLM",
        )


# ── FeedbackRecord ────────────────────────────────────────────────────────────

def test_feedback_record_defaults():
    schema = FeedbackRecordCreate()
    assert schema.sla_violated is False
    assert schema.source == "MANUAL"


def test_feedback_latency_must_be_positive():
    with pytest.raises(ValidationError):
        FeedbackRecordCreate(actual_latency_p95_ms=0)  # gt=0 위반


# ── Comparison ────────────────────────────────────────────────────────────────

def test_comparison_requires_at_least_two_scenarios():
    import uuid
    with pytest.raises(ValidationError):
        ComparisonRequest(
            name="비교",
            scenario_ids=[uuid.uuid4()],  # min_length=2 위반
        )


def test_comparison_valid():
    import uuid
    schema = ComparisonRequest(
        name="batch size 비교",
        scenario_ids=[uuid.uuid4(), uuid.uuid4()],
    )
    assert len(schema.scenario_ids) == 2


# ── BottleneckItem / ImprovementDelta ─────────────────────────────────────────

def test_bottleneck_item_valid():
    item = BottleneckItem(
        type="GPU_MEMORY",
        severity="HIGH",
        description="GPU 메모리 부족",
        affected_metric="gpu_memory_usage_pct",
        suggestion="batch_size를 줄이세요",
    )
    assert item.severity == "HIGH"


def test_improvement_delta_all_none():
    delta = ImprovementDelta()
    assert delta.latency_p95_delta_ms is None
    assert delta.cost_delta_per_hour is None
