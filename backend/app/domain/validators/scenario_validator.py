from app.core.exceptions import GpuMemoryExceededException, InvalidReplicaRangeException
from app.domain.enums import GpuType
from app.domain.models.infra_profile import InfraProfile
from app.domain.models.model_profile import ModelProfile
from app.domain.models.policy_profile import PolicyProfile

GPU_MEMORY_MAP = {
    GpuType.A100_40G: 40.0,
    GpuType.A100_80G: 80.0,
    GpuType.H100: 80.0,
    GpuType.V100: 32.0,
}


def validate_gpu_memory(
    model_profile: ModelProfile,
    infra_profile: InfraProfile,
    policy_profile: PolicyProfile,
) -> None:
    """GPU 메모리 적합성 검사 — 5% 운영 여유 포함"""
    required_gb = model_profile.memory_footprint_gb * policy_profile.concurrency_per_replica
    gpu_memory_per_gpu = GPU_MEMORY_MAP.get(GpuType(infra_profile.gpu_type), 0)
    available_gb = gpu_memory_per_gpu * infra_profile.gpu_count_per_node
    safe_available_gb = available_gb * 0.95

    if required_gb > safe_available_gb:
        raise GpuMemoryExceededException(
            detail={
                "required_gb": required_gb,
                "available_gb": available_gb,
                "safe_available_gb": round(safe_available_gb, 2),
            }
        )


def validate_replica_range(policy_profile: PolicyProfile) -> None:
    if policy_profile.replica_min > policy_profile.replica_max:
        raise InvalidReplicaRangeException(
            detail={
                "replica_min": policy_profile.replica_min,
                "replica_max": policy_profile.replica_max,
            }
        )


def validate_scenario_profiles(
    model_profile: ModelProfile,
    infra_profile: InfraProfile,
    policy_profile: PolicyProfile,
) -> None:
    """시나리오 생성/수정 시 전체 유효성 검증"""
    validate_replica_range(policy_profile)
    validate_gpu_memory(model_profile, infra_profile, policy_profile)
