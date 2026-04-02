export type RiskLevel = 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
export type RecommendationType = 'COST_MINIMIZE' | 'PERF_MAXIMIZE' | 'BALANCED' | 'SLA_FIRST'

export interface BottleneckItem {
  type: string
  severity: RiskLevel
  description: string
  affected_metric: string
  suggestion: string
}

export interface SimulationResultResponse {
  id: string
  scenario_id: string
  predicted_at: string
  engine_version: string
  confidence_score: number | null
  memo: string | null
  infra_currency: 'USD' | 'KRW'
  performance: {
    latency_p50_ms: number | null
    latency_p95_ms: number | null
    latency_p99_ms: number | null
    throughput_rps: number | null
    queue_wait_ms: number | null
    scaling_response_sec: number | null
  }
  resources: {
    gpu_utilization_pct: number | null
    gpu_memory_usage_pct: number | null
    cpu_utilization_pct: number | null
    memory_pressure_pct: number | null
  }
  cost: {
    cost_per_hour: number | null
    cost_per_request: number | null
    over_provisioning_cost: number | null
  }
  risk: {
    oom_risk: RiskLevel | null
    sla_violation_probability: number | null
    scaling_miss_risk: RiskLevel | null
    instability_risk: RiskLevel | null
    bottlenecks: BottleneckItem[]
  }
}

export interface RecommendationResponse {
  id: string
  simulation_result_id: string
  recommendation_type: RecommendationType
  recommended_batch_size: number | null
  recommended_replica_count: number | null
  recommended_hpa_threshold: number | null
  recommended_mig_profile: string | null
  expected_improvement: {
    latency_p95_delta_ms?: number | null
    cost_delta_per_hour?: number | null
  } | null
  rationale: string | null
  rank: number
}

export interface SimulateResponse {
  simulation_result: SimulationResultResponse
  recommendations: RecommendationResponse[]
}

export interface SimulationResultSummary {
  id: string
  predicted_at: string
  latency_p95_ms: number | null
  sla_violation_probability: number | null
  cost_per_hour: number | null
  confidence_score: number | null
  scenario_version: number | null
  has_drift: boolean
  memo: string | null
  infra_currency: 'USD' | 'KRW'
}
