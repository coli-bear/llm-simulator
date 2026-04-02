import pytest
from types import SimpleNamespace

from app.core.exceptions import GpuMemoryExceededException, InvalidReplicaRangeException
from app.domain.validators.scenario_validator import (
    validate_gpu_memory,
    validate_replica_range,
    validate_scenario_profiles,
)


def _model(memory_gb=14.0):
    return SimpleNamespace(memory_footprint_gb=memory_gb)


def _infra(gpu_type="A100_80G", gpu_count=4):
    return SimpleNamespace(gpu_type=gpu_type, gpu_count_per_node=gpu_count)


def _policy(concurrency=4, replica_min=2, replica_max=8):
    return SimpleNamespace(
        concurrency_per_replica=concurrency,
        replica_min=replica_min,
        replica_max=replica_max,
    )


# ── GPU 메모리 검증 ────────────────────────────────────────────────────────


class TestValidateGpuMemory:
    def test_pass_within_limit(self):
        # 14 * 4 = 56 GB required, 80 * 4 * 0.95 = 304 GB available
        validate_gpu_memory(_model(14.0), _infra(), _policy())

    def test_fail_exceeds_limit(self):
        # 140 * 4 = 560 GB required, 80 * 1 * 0.95 = 76 GB available
        with pytest.raises(GpuMemoryExceededException) as exc_info:
            validate_gpu_memory(_model(140.0), _infra(gpu_count=1), _policy())
        assert exc_info.value.detail["required_gb"] == 560.0

    def test_edge_exactly_at_limit(self):
        # 80 * 1 * 0.95 = 76 GB, required = 76 → should pass
        validate_gpu_memory(_model(76.0), _infra(gpu_count=1), _policy(concurrency=1))

    def test_edge_just_over_limit(self):
        # required = 76.01, available = 76 → fail
        with pytest.raises(GpuMemoryExceededException):
            validate_gpu_memory(_model(76.01), _infra(gpu_count=1), _policy(concurrency=1))

    def test_v100_gpu_memory(self):
        # V100: 32 * 2 * 0.95 = 60.8 GB, required = 10 * 4 = 40 → pass
        validate_gpu_memory(_model(10.0), _infra("V100", 2), _policy())

    def test_unknown_gpu_type_raises(self):
        with pytest.raises(ValueError):
            validate_gpu_memory(_model(10.0), _infra("UNKNOWN", 1), _policy())


# ── Replica Range 검증 ─────────────────────────────────────────────────────


class TestValidateReplicaRange:
    def test_valid_range(self):
        validate_replica_range(_policy(replica_min=1, replica_max=10))

    def test_equal_min_max(self):
        validate_replica_range(_policy(replica_min=5, replica_max=5))

    def test_invalid_range(self):
        with pytest.raises(InvalidReplicaRangeException) as exc_info:
            validate_replica_range(_policy(replica_min=10, replica_max=3))
        assert exc_info.value.detail["replica_min"] == 10
        assert exc_info.value.detail["replica_max"] == 3


# ── 통합 검증 ──────────────────────────────────────────────────────────────


class TestValidateScenarioProfiles:
    def test_all_valid(self):
        validate_scenario_profiles(_model(), _infra(), _policy())

    def test_replica_invalid_checked_first(self):
        with pytest.raises(InvalidReplicaRangeException):
            validate_scenario_profiles(
                _model(), _infra(), _policy(replica_min=10, replica_max=2)
            )

    def test_gpu_memory_checked(self):
        with pytest.raises(GpuMemoryExceededException):
            validate_scenario_profiles(
                _model(500.0), _infra(gpu_count=1), _policy()
            )
