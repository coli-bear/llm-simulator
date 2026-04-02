import type { GpuType, RuntimeEngine } from './profiles'

export interface BenchmarkRecord {
  id: string
  gpu_type: GpuType
  model_family: string
  batch_size: number
  concurrency: number
  mig_profile: string | null
  measured_latency_p95_ms: number
  measured_throughput_rps: number
  measured_gpu_util_pct: number
  measured_gpu_memory_pct: number
  runtime_engine: RuntimeEngine
  environment_tag: string | null
  measured_at: string
  created_at: string
}

export interface BenchmarkCreate {
  gpu_type: GpuType
  model_family: string
  batch_size: number
  concurrency: number
  measured_latency_p95_ms: number
  measured_throughput_rps: number
  measured_gpu_util_pct: number
  measured_gpu_memory_pct: number
  runtime_engine: RuntimeEngine
  environment_tag?: string | null
  mig_profile?: string | null
}
