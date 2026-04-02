import type { SimulationResultResponse } from '@/types/simulation'
import type { SimulationResultSummary } from '@/types/simulation'

function esc(v: string | number | null | undefined): string {
  if (v == null) return ''
  const s = String(v)
  return s.includes(',') || s.includes('"') || s.includes('\n')
    ? `"${s.replace(/"/g, '""')}"`
    : s
}

function row(cells: (string | number | null | undefined)[]): string {
  return cells.map(esc).join(',')
}

/** 상세 결과(SimulationResultResponse) 1개 이상을 CSV로 export */
export function exportResultsCsv(results: SimulationResultResponse[], filename = 'simulation_results.csv') {
  const headers = [
    'id', 'predicted_at', 'engine_version', 'confidence_score',
    'latency_p50_ms', 'latency_p95_ms', 'latency_p99_ms',
    'throughput_rps', 'queue_wait_ms', 'scaling_response_sec',
    'gpu_utilization_pct', 'gpu_memory_usage_pct', 'cpu_utilization_pct', 'memory_pressure_pct',
    'cost_per_hour', 'cost_per_request', 'over_provisioning_cost',
    'oom_risk', 'sla_violation_probability', 'scaling_miss_risk', 'instability_risk',
  ]

  const lines = [
    row(headers),
    ...results.map((r) => row([
      r.id, r.predicted_at, r.engine_version, r.confidence_score,
      r.performance.latency_p50_ms, r.performance.latency_p95_ms, r.performance.latency_p99_ms,
      r.performance.throughput_rps, r.performance.queue_wait_ms, r.performance.scaling_response_sec,
      r.resources.gpu_utilization_pct, r.resources.gpu_memory_usage_pct,
      r.resources.cpu_utilization_pct, r.resources.memory_pressure_pct,
      r.cost.cost_per_hour, r.cost.cost_per_request, r.cost.over_provisioning_cost,
      r.risk.oom_risk, r.risk.sla_violation_probability,
      r.risk.scaling_miss_risk, r.risk.instability_risk,
    ])),
  ]

  download(lines.join('\n'), filename)
}

/** 시나리오 결과 목록(SimulationResultSummary[]) CSV export */
export function exportSummaryCsv(results: SimulationResultSummary[], scenarioName: string) {
  const headers = [
    'id', 'predicted_at', 'scenario_version',
    'latency_p95_ms', 'sla_violation_probability', 'cost_per_hour',
    'confidence_score', 'has_drift',
  ]

  const lines = [
    row(headers),
    ...results.map((r) => row([
      r.id, r.predicted_at, r.scenario_version,
      r.latency_p95_ms, r.sla_violation_probability, r.cost_per_hour,
      r.confidence_score, r.has_drift ? 'true' : 'false',
    ])),
  ]

  const safe = scenarioName.replace(/[^a-zA-Z0-9가-힣_-]/g, '_')
  download(lines.join('\n'), `${safe}_results.csv`)
}

function download(content: string, filename: string) {
  const bom = '\uFEFF' // Excel UTF-8 BOM
  const blob = new Blob([bom + content], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}
