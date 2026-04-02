export interface RecentResultItem {
  result_id: string
  scenario_id: string
  scenario_name: string
  predicted_at: string
  latency_p95_ms: number | null
  cost_per_hour: number | null
  confidence_score: number | null
  has_drift: boolean
  oom_risk: string | null
  infra_currency: 'USD' | 'KRW'
}

export interface DriftScenarioItem {
  scenario_id: string
  scenario_name: string
  result_id: string
}

export interface DashboardData {
  scenario_count: number
  simulation_count: number
  drift_count: number
  low_confidence_count: number
  recent_results: RecentResultItem[]
  drift_scenarios: DriftScenarioItem[]
}
