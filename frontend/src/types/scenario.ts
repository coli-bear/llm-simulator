import type { WorkloadProfile, ModelProfile, InfraProfile, PolicyProfile } from './profiles'

export type ScenarioStatus = 'DRAFT' | 'READY' | 'RUNNING' | 'COMPLETED' | 'FAILED'
export type ObjectiveType = 'COST_MINIMIZE' | 'PERF_MAXIMIZE' | 'BALANCED' | 'SLA_FIRST'

export interface Scenario {
  id: string
  name: string
  description: string | null
  status: ScenarioStatus
  version: number
  workload_profile_id: string
  model_profile_id: string
  infra_profile_id: string
  policy_profile_id: string
  objective: ObjectiveType
  sla_target_p95_ms: number | null
  cost_limit_per_hour: number | null
  created_at: string
  updated_at: string
}

export interface ScenarioDetail extends Scenario {
  workload_profile: WorkloadProfile
  model_profile: ModelProfile
  infra_profile: InfraProfile
  policy_profile: PolicyProfile
}

export interface ScenarioCreate {
  name: string
  description?: string
  workload_profile_id: string
  model_profile_id: string
  infra_profile_id: string
  policy_profile_id: string
  objective: ObjectiveType
  sla_target_p95_ms?: number | null
  cost_limit_per_hour?: number | null
}

export interface ScenarioUpdate {
  name?: string
  description?: string | null
  workload_profile_id?: string
  model_profile_id?: string
  infra_profile_id?: string
  policy_profile_id?: string
  objective?: ObjectiveType
  sla_target_p95_ms?: number | null
  cost_limit_per_hour?: number | null
}

export interface ChangeItem {
  field: string
  label: string
  old_value: string
  new_value: string
}

export interface ScenarioVersion {
  version: number
  name: string
  description: string | null
  workload_profile_id: string
  model_profile_id: string
  infra_profile_id: string
  policy_profile_id: string
  objective: string
  sla_target_p95_ms: number | null
  cost_limit_per_hour: number | null
  changes: ChangeItem[] | null
  created_at: string
}
