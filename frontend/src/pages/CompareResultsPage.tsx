import { useEffect, useState } from 'react'
import { useSearchParams, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from 'recharts'
import { simulationsApi } from '@/api/simulations'
import type { SimulateResponse } from '@/types/simulation'
import RiskBadge from '@/components/RiskBadge'
import { exportResultsCsv } from '@/utils/exportCsv'

const COLORS = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6']

function shortLabel(iso: string, idx: number, language: string) {
  const locale = language === 'ko' ? 'ko-KR' : 'en-US'
  return `#${idx + 1} ${new Date(iso).toLocaleString(locale, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' })}`
}

function bestIdx(values: (number | null)[], lowerIsBetter: boolean): number {
  let best = -1
  let bestVal = lowerIsBetter ? Infinity : -Infinity
  for (let i = 0; i < values.length; i++) {
    const v = values[i]
    if (v == null) continue
    if (lowerIsBetter ? v < bestVal : v > bestVal) {
      bestVal = v
      best = i
    }
  }
  return best
}

function CellVal({
  value,
  format,
  isBest,
}: {
  value: number | null
  format: (v: number) => string
  isBest: boolean
}) {
  if (value == null) return <td className="py-2.5 px-4 text-center text-gray-300">—</td>
  return (
    <td className={`py-2.5 px-4 text-center tabular-nums font-medium ${isBest ? 'text-green-600 bg-green-50' : 'text-gray-800'}`}>
      {format(value)}
    </td>
  )
}

export default function CompareResultsPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const { t, i18n } = useTranslation()
  const ids = (searchParams.get('ids') ?? '').split(',').filter(Boolean)
  const [results, setResults] = useState<SimulateResponse[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (ids.length === 0) { setLoading(false); return }
    Promise.all(ids.map((id) => simulationsApi.getResult(id)))
      .then(setResults)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ids.join(',')])

  if (loading) return <p className="text-gray-500">{t('common.loading')}</p>
  if (error) return <p className="text-red-600">{error}</p>
  if (results.length === 0) return <p className="text-gray-400 py-8 text-center">{t('compare.noResults')}</p>

  const rs = results.map((r) => r.simulation_result)
  const labels = rs.map((r, i) => shortLabel(r.predicted_at, i, i18n.language))

  // Latency chart data — one entry per result
  const latencyData = rs.map((r, i) => ({
    name: labels[i],
    p50: r.performance.latency_p50_ms,
    p95: r.performance.latency_p95_ms,
    p99: r.performance.latency_p99_ms,
  }))

  // Resource chart data
  const gpuUtil = t('compare.gpuUtil')
  const gpuMemory = t('compare.gpuMemory')
  const cpuUtil = t('compare.cpuUtil')

  const resourceData = rs.map((r, i) => ({
    name: labels[i],
    [gpuUtil]: r.resources.gpu_utilization_pct,
    [gpuMemory]: r.resources.gpu_memory_usage_pct,
    [cpuUtil]: r.resources.cpu_utilization_pct,
  }))

  // KPI rows
  type KpiRow = {
    label: string
    values: (number | null)[]
    format: (v: number) => string
    lowerIsBetter: boolean
  }
  const kpiRows: KpiRow[] = [
    {
      label: t('compare.kpi.p95Latency'),
      values: rs.map((r) => r.performance.latency_p95_ms),
      format: (v) => `${v.toFixed(0)} ms`,
      lowerIsBetter: true,
    },
    {
      label: t('compare.kpi.p99Latency'),
      values: rs.map((r) => r.performance.latency_p99_ms),
      format: (v) => `${v.toFixed(0)} ms`,
      lowerIsBetter: true,
    },
    {
      label: t('compare.kpi.queueWait'),
      values: rs.map((r) => r.performance.queue_wait_ms),
      format: (v) => `${v.toFixed(0)} ms`,
      lowerIsBetter: true,
    },
    {
      label: t('compare.kpi.throughput'),
      values: rs.map((r) => r.performance.throughput_rps),
      format: (v) => `${v.toFixed(1)} RPS`,
      lowerIsBetter: false,
    },
    {
      label: t('compare.kpi.costPerHour'),
      values: rs.map((r) => r.cost.cost_per_hour),
      format: (v) => `$${v.toFixed(3)}`,
      lowerIsBetter: true,
    },
    {
      label: t('compare.kpi.costPerRequest'),
      values: rs.map((r) => r.cost.cost_per_request),
      format: (v) => `$${v.toFixed(6)}`,
      lowerIsBetter: true,
    },
    {
      label: t('compare.kpi.slaViolation'),
      values: rs.map((r) => r.risk.sla_violation_probability),
      format: (v) => `${(v * 100).toFixed(0)}%`,
      lowerIsBetter: true,
    },
    {
      label: t('compare.kpi.confidence'),
      values: rs.map((r) => r.confidence_score),
      format: (v) => `${(v * 100).toFixed(0)}%`,
      lowerIsBetter: false,
    },
  ]

  return (
    <div className="max-w-6xl">
      <div className="mb-6">
        <button
          onClick={() => navigate(-1)}
          className="text-sm text-gray-400 hover:text-gray-700 mb-1"
        >
          {t('compare.back')}
        </button>
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold text-gray-900">{t('compare.title')}</h1>
          <p className="text-sm text-gray-400 mt-0.5">{t('compare.subtitle', { n: rs.length })}</p>
          <button
            onClick={() => exportResultsCsv(rs, 'compare_results.csv')}
            className="ml-auto text-sm text-gray-500 hover:text-gray-800 border border-gray-300 hover:border-gray-400 px-3 py-1 rounded-lg transition-colors"
          >
            {t('common.exportCsv')}
          </button>
        </div>
      </div>

      {/* KPI 비교 테이블 */}
      <div className="bg-white border border-gray-200 rounded-xl shadow-sm mb-6 overflow-x-auto">
        <table className="w-full text-sm border-collapse">
          <thead>
            <tr className="border-b border-gray-200">
              <th className="text-left py-3 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wide w-36">
                {t('compare.metric')}
              </th>
              {rs.map((r, i) => (
                <th key={r.id} className="py-3 px-4 text-center text-xs font-semibold text-gray-700">
                  <span className="inline-block w-2.5 h-2.5 rounded-full mr-1.5" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                  {labels[i]}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {kpiRows.map((row) => {
              const best = bestIdx(row.values, row.lowerIsBetter)
              return (
                <tr key={row.label} className="border-b border-gray-100 last:border-0">
                  <td className="py-2.5 px-4 text-gray-500 text-xs font-medium">{row.label}</td>
                  {row.values.map((v, i) => (
                    <CellVal key={i} value={v} format={row.format} isBest={i === best} />
                  ))}
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>

      {/* 차트 영역 */}
      <div className="grid grid-cols-2 gap-6 mb-6">
        {/* Latency 비교 */}
        <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">{t('compare.latencyChart')}</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={latencyData} margin={{ top: 4, right: 8, left: 0, bottom: 40 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} angle={-20} textAnchor="end" interval={0} />
                <YAxis tick={{ fontSize: 11 }} unit="ms" width={52} />
                <Tooltip formatter={(v: number) => `${v.toFixed(1)} ms`} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="p50" fill="#93c5fd" radius={[3, 3, 0, 0]} />
                <Bar dataKey="p95" fill="#3b82f6" radius={[3, 3, 0, 0]} />
                <Bar dataKey="p99" fill="#1d4ed8" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 리소스 비교 */}
        <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">{t('compare.resourceChart')}</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={resourceData} margin={{ top: 4, right: 8, left: 0, bottom: 40 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} angle={-20} textAnchor="end" interval={0} />
                <YAxis tick={{ fontSize: 11 }} unit="%" width={40} domain={[0, 100]} />
                <Tooltip formatter={(v: number) => `${v.toFixed(1)}%`} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey={gpuUtil} fill="#10b981" radius={[3, 3, 0, 0]} />
                <Bar dataKey={gpuMemory} fill="#059669" radius={[3, 3, 0, 0]} />
                <Bar dataKey={cpuUtil} fill="#6ee7b7" radius={[3, 3, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* 리스크 비교 */}
      <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
        <h2 className="text-sm font-semibold text-gray-700 mb-4">{t('compare.riskTable')}</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="border-b border-gray-200">
                <th className="text-left py-2 px-4 text-xs font-semibold text-gray-500 uppercase tracking-wide w-36">{t('compare.metric')}</th>
                {rs.map((r, i) => (
                  <th key={r.id} className="py-2 px-4 text-center text-xs font-semibold text-gray-700">
                    {labels[i]}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[
                { label: t('compare.risk.oom'), key: 'oom_risk' as const },
                { label: t('compare.risk.scalingMiss'), key: 'scaling_miss_risk' as const },
                { label: t('compare.risk.instability'), key: 'instability_risk' as const },
              ].map(({ label, key }) => (
                <tr key={key} className="border-b border-gray-100 last:border-0">
                  <td className="py-2.5 px-4 text-gray-500 text-xs font-medium">{label}</td>
                  {rs.map((r) => (
                    <td key={r.id} className="py-2.5 px-4 text-center">
                      {r.risk[key] ? <RiskBadge level={r.risk[key]!} /> : <span className="text-gray-300">—</span>}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
