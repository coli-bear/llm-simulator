export type WorkloadType = 'LLM_INFERENCE' | 'IMAGE_INFERENCE' | 'EMBEDDING' | 'CUSTOM'
export type PrecisionType = 'FP32' | 'FP16' | 'BF16' | 'INT8' | 'INT4'
export type ComputeIntensity = 'LOW' | 'MEDIUM' | 'HIGH'
export type RuntimeEngine = 'TRITON' | 'VLLM' | 'TGI' | 'CUSTOM'
export type GpuType = 'A100_40G' | 'A100_80G' | 'H100' | 'V100'
export type HpaMetric = 'CPU' | 'GPU_UTIL' | 'RPS' | 'QUEUE_LENGTH'
export type RoutingPolicy = 'ROUND_ROBIN' | 'LEAST_CONN' | 'RANDOM'

export interface WorkloadProfile {
  id: string
  name: string
  workload_type: WorkloadType
  request_rate_rps: number
  burstiness: number
  payload_size_kb: number | null
  input_token_length: number | null
  output_token_length: number | null
  timeout_ms: number
  created_at: string
}

export interface ModelProfile {
  id: string
  name: string
  model_family: string
  model_size_b: number
  precision: PrecisionType
  memory_footprint_gb: number
  compute_intensity: ComputeIntensity
  runtime_engine: RuntimeEngine
  supports_dynamic_batching: boolean
  created_at: string
}

export interface InfraProfile {
  id: string
  name: string
  gpu_type: GpuType
  gpu_count_per_node: number
  mig_enabled: boolean
  mig_profile: string | null
  cpu_cores_per_node: number
  memory_gb_per_node: number
  node_count: number
  cost_per_hour: number
  currency: 'USD' | 'KRW'
  created_at: string
}

export interface PolicyProfile {
  id: string
  name: string
  replica_min: number
  replica_max: number
  hpa_metric: HpaMetric
  hpa_threshold: number
  scale_up_cooldown_sec: number
  scale_down_cooldown_sec: number
  batch_size: number
  concurrency_per_replica: number
  routing_policy: RoutingPolicy
  created_at: string
}
