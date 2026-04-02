from typing import Any


class AppException(Exception):
    """모든 애플리케이션 예외의 베이스 클래스"""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"
    message: str = "내부 서버 오류가 발생했습니다."

    def __init__(self, message: str | None = None, detail: Any = None):
        self.message = message or self.__class__.message
        self.detail = detail
        super().__init__(self.message)


# ── 404 ──────────────────────────────────────────────────────────────────────

class NotFoundException(AppException):
    status_code = 404
    error_code = "NOT_FOUND"
    message = "리소스를 찾을 수 없습니다."


class WorkloadProfileNotFoundException(NotFoundException):
    error_code = "WORKLOAD_PROFILE_NOT_FOUND"
    message = "워크로드 프로파일을 찾을 수 없습니다."


class ModelProfileNotFoundException(NotFoundException):
    error_code = "MODEL_PROFILE_NOT_FOUND"
    message = "모델 프로파일을 찾을 수 없습니다."


class InfraProfileNotFoundException(NotFoundException):
    error_code = "INFRA_PROFILE_NOT_FOUND"
    message = "인프라 프로파일을 찾을 수 없습니다."


class PolicyProfileNotFoundException(NotFoundException):
    error_code = "POLICY_PROFILE_NOT_FOUND"
    message = "정책 프로파일을 찾을 수 없습니다."


class ScenarioNotFoundException(NotFoundException):
    error_code = "SCENARIO_NOT_FOUND"
    message = "시나리오를 찾을 수 없습니다."


class SimulationResultNotFoundException(NotFoundException):
    error_code = "SIMULATION_RESULT_NOT_FOUND"
    message = "시뮬레이션 결과를 찾을 수 없습니다."


class BenchmarkRecordNotFoundException(NotFoundException):
    error_code = "BENCHMARK_RECORD_NOT_FOUND"
    message = "Benchmark 레코드를 찾을 수 없습니다."


class FeedbackRecordNotFoundException(NotFoundException):
    error_code = "FEEDBACK_RECORD_NOT_FOUND"
    message = "Feedback 레코드를 찾을 수 없습니다."


# ── 409 ──────────────────────────────────────────────────────────────────────

class ConflictException(AppException):
    status_code = 409
    error_code = "CONFLICT"
    message = "요청이 현재 상태와 충돌합니다."


class ProfileInUseException(ConflictException):
    error_code = "PROFILE_IN_USE"
    message = "연결된 시나리오가 있어 삭제할 수 없습니다."


class ScenarioNotEditableException(ConflictException):
    error_code = "SCENARIO_NOT_EDITABLE"
    message = "RUNNING 상태의 시나리오는 수정할 수 없습니다."


# ── 422 ──────────────────────────────────────────────────────────────────────

class ValidationException(AppException):
    status_code = 422
    error_code = "VALIDATION_ERROR"
    message = "입력값 유효성 검증에 실패했습니다."


class GpuMemoryExceededException(ValidationException):
    error_code = "GPU_MEMORY_EXCEEDED"
    message = "GPU 메모리가 부족합니다."


class InsufficientBenchmarkException(ValidationException):
    error_code = "INSUFFICIENT_BENCHMARK"
    message = "해당 GPU 타입에 대한 benchmark 데이터가 부족합니다."


class InvalidReplicaRangeException(ValidationException):
    error_code = "INVALID_REPLICA_RANGE"
    message = "replica_min은 replica_max보다 클 수 없습니다."


# ── 500 ──────────────────────────────────────────────────────────────────────

class SimulationFailedException(AppException):
    status_code = 500
    error_code = "SIMULATION_FAILED"
    message = "시뮬레이션 실행 중 오류가 발생했습니다."
