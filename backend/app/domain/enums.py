import enum


class WorkloadType(str, enum.Enum):
    LLM_INFERENCE = "LLM_INFERENCE"
    IMAGE_INFERENCE = "IMAGE_INFERENCE"
    EMBEDDING = "EMBEDDING"
    CUSTOM = "CUSTOM"


class PrecisionType(str, enum.Enum):
    FP32 = "FP32"
    FP16 = "FP16"
    BF16 = "BF16"
    INT8 = "INT8"
    INT4 = "INT4"


class ComputeIntensity(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class RuntimeEngine(str, enum.Enum):
    TRITON = "TRITON"
    VLLM = "VLLM"
    TGI = "TGI"
    CUSTOM = "CUSTOM"


class GpuType(str, enum.Enum):
    A100_40G = "A100_40G"
    A100_80G = "A100_80G"
    H100 = "H100"
    V100 = "V100"


class HpaMetric(str, enum.Enum):
    CPU = "CPU"
    GPU_UTIL = "GPU_UTIL"
    RPS = "RPS"
    QUEUE_LENGTH = "QUEUE_LENGTH"


class RoutingPolicy(str, enum.Enum):
    ROUND_ROBIN = "ROUND_ROBIN"
    LEAST_CONN = "LEAST_CONN"
    RANDOM = "RANDOM"


class ScenarioStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    READY = "READY"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class ObjectiveType(str, enum.Enum):
    COST_MINIMIZE = "COST_MINIMIZE"
    PERF_MAXIMIZE = "PERF_MAXIMIZE"
    BALANCED = "BALANCED"
    SLA_FIRST = "SLA_FIRST"


class RecommendationType(str, enum.Enum):
    COST_MINIMIZE = "COST_MINIMIZE"
    PERF_MAXIMIZE = "PERF_MAXIMIZE"
    BALANCED = "BALANCED"
    SLA_FIRST = "SLA_FIRST"


class RiskLevel(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class FeedbackSource(str, enum.Enum):
    MANUAL = "MANUAL"
    PROMETHEUS = "PROMETHEUS"
    DATADOG = "DATADOG"
