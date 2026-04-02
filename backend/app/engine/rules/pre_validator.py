import re
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    GpuMemoryExceededException,
    InsufficientBenchmarkException,
    ValidationException,
)
from app.domain.models.benchmark_record import BenchmarkRecord
from app.domain.models.infra_profile import InfraProfile
from app.domain.models.model_profile import ModelProfile
from app.domain.models.policy_profile import PolicyProfile
from app.domain.models.workload_profile import WorkloadProfile
from app.repositories.benchmark_repo import BenchmarkRepository

GPU_MEMORY_GB: dict[str, float] = {
    "A100_40G": 40.0,
    "A100_80G": 80.0,
    "H100": 80.0,
    "V100": 16.0,
}

# GPU 타입별 유효한 MIG 프로파일 (슬라이스 메모리 크기 오름차순)
VALID_MIG_PROFILES: dict[str, list[str]] = {
    "A100_40G": ["1g.5gb", "2g.10gb", "3g.20gb"],
    "A100_80G": ["1g.10gb", "2g.20gb", "3g.40gb", "4g.40gb", "7g.80gb"],
    "H100":     ["1g.10gb", "2g.20gb", "3g.40gb", "4g.40gb", "7g.80gb"],
    "V100":     [],  # V100은 MIG 미지원
}

MIN_BENCHMARK_COUNT = 3


def parse_mig_memory_gb(mig_profile: str) -> float:
    """MIG 프로파일 문자열에서 메모리(GB)를 파싱합니다. 예: '3g.40gb' → 40.0"""
    match = re.match(r"\d+g\.(\d+)gb", mig_profile.lower().strip())
    if not match:
        raise ValidationException(message=f"MIG 프로파일 형식이 올바르지 않습니다: {mig_profile}")
    return float(match.group(1))


@dataclass
class PreValidationResult:
    benchmark_records: list[BenchmarkRecord]
    benchmark_count: int
    min_batch_size: int | None
    max_batch_size: int | None


class PreValidator:
    def __init__(self, session: AsyncSession):
        self.benchmark_repo = BenchmarkRepository(session)

    async def validate(
        self,
        workload: WorkloadProfile,
        model: ModelProfile,
        infra: InfraProfile,
        policy: PolicyProfile,
    ) -> PreValidationResult:
        # 1. GPU 메모리 적합성 검사 (MIG 활성 여부 반영)
        mig_profile: str | None = infra.mig_profile if infra.mig_enabled else None

        if infra.mig_enabled:
            if not infra.mig_profile:
                raise ValidationException(message="mig_enabled가 True이면 mig_profile을 지정해야 합니다.")
            gpu_type_str = str(infra.gpu_type)
            valid_profiles = VALID_MIG_PROFILES.get(gpu_type_str, [])
            if not valid_profiles:
                raise ValidationException(message=f"{gpu_type_str}은(는) MIG를 지원하지 않습니다.")
            if infra.mig_profile not in valid_profiles:
                raise ValidationException(
                    message=f"'{infra.mig_profile}'은(는) {gpu_type_str}에서 지원하지 않는 MIG 프로파일입니다.",
                    detail={"valid_profiles": valid_profiles},
                )
            # MIG 활성 시: 인스턴스 하나의 메모리만 사용 가능
            instance_memory_gb = parse_mig_memory_gb(infra.mig_profile)
            required_memory = model.memory_footprint_gb * policy.concurrency_per_replica
            available_memory = instance_memory_gb * 0.95
        else:
            gpu_memory_gb = GPU_MEMORY_GB.get(str(infra.gpu_type), 40.0)
            required_memory = model.memory_footprint_gb * policy.concurrency_per_replica
            available_memory = gpu_memory_gb * infra.gpu_count_per_node * 0.95

        if required_memory > available_memory:
            raise GpuMemoryExceededException(
                detail={
                    "required_gb": round(required_memory, 2),
                    "available_gb": round(available_memory, 2),
                    "gpu_type": str(infra.gpu_type),
                    "mig_profile": mig_profile,
                }
            )

        # 2. Benchmark 데이터 충분성 검사 (MIG 프로파일 포함 → 없으면 MIG 없는 것으로 폴백)
        count = await self.benchmark_repo.count_by_gpu_and_model(
            infra.gpu_type, model.model_family, mig_profile=mig_profile
        )
        if count < MIN_BENCHMARK_COUNT:
            # MIG 프로파일 지정 시 폴백: MIG 없는 벤치마크도 허용
            if mig_profile is not None:
                count = await self.benchmark_repo.count_by_gpu_and_model(
                    infra.gpu_type, model.model_family, mig_profile=None
                )
            if count < MIN_BENCHMARK_COUNT:
                raise InsufficientBenchmarkException(
                    detail={
                        "found": count,
                        "required": MIN_BENCHMARK_COUNT,
                        "gpu_type": str(infra.gpu_type),
                        "model_family": model.model_family,
                        "mig_profile": mig_profile,
                    }
                )

        # 3. 입력 범위 경계 검사
        if workload.request_rate_rps <= 0:
            raise ValidationException(message="request_rate_rps는 0 초과여야 합니다.")
        if policy.replica_min > policy.replica_max:
            raise ValidationException(message="replica_min은 replica_max보다 클 수 없습니다.")
        if policy.concurrency_per_replica < 1:
            raise ValidationException(message="concurrency_per_replica는 1 이상이어야 합니다.")

        records = await self.benchmark_repo.find_by_conditions(
            infra.gpu_type, model.model_family, mig_profile=mig_profile
        )
        # MIG 벤치마크 없으면 일반 벤치마크로 폴백
        if not records and mig_profile is not None:
            records = await self.benchmark_repo.find_by_conditions(
                infra.gpu_type, model.model_family, mig_profile=None
            )

        min_batch, max_batch = await self.benchmark_repo.get_batch_size_range(
            infra.gpu_type, model.model_family
        )

        return PreValidationResult(
            benchmark_records=list(records),
            benchmark_count=count,
            min_batch_size=min_batch,
            max_batch_size=max_batch,
        )
