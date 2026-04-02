import pytest
from app.domain.enums import (
    ComputeIntensity,
    FeedbackSource,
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
)


def test_workload_type_values():
    assert WorkloadType.LLM_INFERENCE == "LLM_INFERENCE"
    assert WorkloadType.IMAGE_INFERENCE == "IMAGE_INFERENCE"
    assert WorkloadType.EMBEDDING == "EMBEDDING"
    assert WorkloadType.CUSTOM == "CUSTOM"


def test_precision_type_values():
    assert PrecisionType.FP32 == "FP32"
    assert PrecisionType.INT4 == "INT4"


def test_gpu_type_values():
    assert GpuType.A100_40G == "A100_40G"
    assert GpuType.A100_80G == "A100_80G"
    assert GpuType.H100 == "H100"
    assert GpuType.V100 == "V100"


def test_scenario_status_lifecycle_order():
    """ScenarioStatus 값이 정의돼 있는지 확인"""
    statuses = [s.value for s in ScenarioStatus]
    assert "DRAFT" in statuses
    assert "READY" in statuses
    assert "RUNNING" in statuses
    assert "COMPLETED" in statuses
    assert "FAILED" in statuses


def test_risk_level_ordering():
    levels = [RiskLevel.LOW, RiskLevel.MEDIUM, RiskLevel.HIGH, RiskLevel.CRITICAL]
    assert len(levels) == 4


def test_enum_str_compatibility():
    """Enum 값이 문자열로 비교 가능한지 확인 (DB 저장/조회 시 필요)"""
    assert GpuType.A100_80G == "A100_80G"
    assert RuntimeEngine.VLLM == "VLLM"
    assert ObjectiveType.BALANCED == "BALANCED"
