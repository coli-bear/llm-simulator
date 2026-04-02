import pytest
from app.core.exceptions import (
    AppException,
    ConflictException,
    GpuMemoryExceededException,
    InsufficientBenchmarkException,
    InvalidReplicaRangeException,
    NotFoundException,
    ProfileInUseException,
    ScenarioNotFoundException,
    ScenarioNotEditableException,
    SimulationFailedException,
    ValidationException,
)


def test_base_exception_defaults():
    exc = AppException()
    assert exc.status_code == 500
    assert exc.error_code == "INTERNAL_ERROR"


def test_not_found_exception():
    exc = ScenarioNotFoundException()
    assert exc.status_code == 404
    assert exc.error_code == "SCENARIO_NOT_FOUND"


def test_conflict_exception():
    exc = ScenarioNotEditableException()
    assert exc.status_code == 409
    assert exc.error_code == "SCENARIO_NOT_EDITABLE"


def test_profile_in_use_exception():
    exc = ProfileInUseException()
    assert exc.status_code == 409


def test_gpu_memory_exceeded_with_detail():
    exc = GpuMemoryExceededException(
        detail={"required_gb": 560.0, "available_gb": 320.0}
    )
    assert exc.status_code == 422
    assert exc.error_code == "GPU_MEMORY_EXCEEDED"
    assert exc.detail["required_gb"] == 560.0


def test_insufficient_benchmark_exception():
    exc = InsufficientBenchmarkException(
        detail={"gpu_type": "A100_80G", "available_records": 1, "required_minimum": 3}
    )
    assert exc.status_code == 422
    assert exc.detail["available_records"] == 1


def test_invalid_replica_range():
    exc = InvalidReplicaRangeException()
    assert exc.status_code == 422
    assert exc.error_code == "INVALID_REPLICA_RANGE"


def test_simulation_failed_exception():
    exc = SimulationFailedException(message="큐잉 모델 계산 실패")
    assert exc.status_code == 500
    assert "큐잉" in exc.message


def test_custom_message_override():
    exc = NotFoundException(message="특정 리소스를 찾을 수 없습니다.")
    assert exc.message == "특정 리소스를 찾을 수 없습니다."
    assert exc.status_code == 404


def test_exception_hierarchy():
    assert issubclass(ScenarioNotFoundException, NotFoundException)
    assert issubclass(NotFoundException, AppException)
    assert issubclass(GpuMemoryExceededException, ValidationException)
    assert issubclass(ValidationException, AppException)
    assert issubclass(ProfileInUseException, ConflictException)
