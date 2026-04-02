export type FeedbackSource = 'MANUAL' | 'PROMETHEUS' | 'DATADOG'

export interface FeedbackRecord {
  id: string
  simulation_result_id: string
  actual_latency_p95_ms: number | null
  actual_throughput_rps: number | null
  actual_gpu_util_pct: number | null
  actual_cost_per_hour: number | null
  latency_error_pct: number | null
  throughput_error_pct: number | null
  sla_violated: boolean
  drift_detected: boolean
  source: FeedbackSource
  collected_at: string
  created_at: string
}

export interface FeedbackCreate {
  actual_latency_p95_ms?: number | null
  actual_throughput_rps?: number | null
  actual_gpu_util_pct?: number | null
  actual_cost_per_hour?: number | null
  sla_violated: boolean
  source: FeedbackSource
}
