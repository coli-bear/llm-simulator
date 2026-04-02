import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { dashboardApi } from '@/api/dashboard'
import type { DashboardData } from '@/types/dashboard'
import { formatCost } from '@/utils/formatCost'

const riskColor: Record<string, string> = {
  LOW: 'text-green-600',
  MEDIUM: 'text-yellow-600',
  HIGH: 'text-red-600',
  CRITICAL: 'text-red-700 font-bold',
}

function StatCard({ label, value, sub, accent }: {
  label: string
  value: number
  sub?: string
  accent?: 'blue' | 'yellow' | 'red' | 'gray'
}) {
  const colors = {
    blue: 'bg-blue-50 border-blue-200 text-blue-700',
    yellow: 'bg-yellow-50 border-yellow-200 text-yellow-700',
    red: 'bg-red-50 border-red-200 text-red-700',
    gray: 'bg-white border-gray-200 text-gray-700',
  }
  const cls = colors[accent ?? 'gray']
  return (
    <div className={`rounded-xl border p-5 shadow-sm ${cls}`}>
      <p className="text-xs font-semibold uppercase tracking-wide opacity-70 mb-1">{label}</p>
      <p className="text-3xl font-bold">{value}</p>
      {sub && <p className="text-xs mt-1 opacity-60">{sub}</p>}
    </div>
  )
}

export default function DashboardPage() {
  const { t, i18n } = useTranslation()
  const [data, setData] = useState<DashboardData | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'

  useEffect(() => {
    dashboardApi.get()
      .then(setData)
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <p className="text-gray-500 text-sm">{t('common.loading')}</p>
  if (error || !data) return <p className="text-red-600 text-sm">{error ?? t('common.error')}</p>

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">{t('dashboard.title')}</h1>
        <p className="text-sm text-gray-500 mt-0.5">{t('dashboard.subtitle')}</p>
      </div>

      {/* 요약 카드 */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard label={t('dashboard.scenarios')} value={data.scenario_count} accent="blue" />
        <StatCard label={t('dashboard.simulations')} value={data.simulation_count} accent="gray" />
        <StatCard
          label={t('dashboard.drifts')}
          value={data.drift_count}
          accent={data.drift_count > 0 ? 'yellow' : 'gray'}
        />
        <StatCard
          label={t('dashboard.lowConfidence')}
          value={data.low_confidence_count}
          accent={data.low_confidence_count > 0 ? 'red' : 'gray'}
        />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* 최근 시뮬레이션 */}
        <div className="lg:col-span-2 bg-white border border-gray-200 rounded-xl shadow-sm p-5">
          <h2 className="text-sm font-semibold text-gray-800 mb-4">{t('dashboard.recentResults')}</h2>
          {data.recent_results.length === 0 ? (
            <p className="text-sm text-gray-400">{t('dashboard.noResults')}</p>
          ) : (
            <div className="space-y-3">
              {data.recent_results.map((r) => (
                <div key={r.result_id} className="flex items-center gap-3 text-sm">
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-medium text-gray-800 truncate">{r.scenario_name}</span>
                      {r.has_drift && (
                        <span className="text-xs bg-yellow-100 text-yellow-700 border border-yellow-200 px-1.5 py-0.5 rounded font-medium shrink-0">
                          Drift
                        </span>
                      )}
                    </div>
                    <div className="flex gap-4 text-xs text-gray-400 mt-0.5">
                      {r.latency_p95_ms != null && (
                        <span>{t('dashboard.latency')}: <span className="text-gray-600 font-medium">{r.latency_p95_ms.toFixed(1)}ms</span></span>
                      )}
                      {r.cost_per_hour != null && (
                        <span>{t('dashboard.cost')}: <span className="text-gray-600 font-medium">{formatCost(r.cost_per_hour, (r.infra_currency as 'USD' | 'KRW') ?? 'USD')}</span></span>
                      )}
                      {r.confidence_score != null && (
                        <span>{t('dashboard.confidence')}: <span className="text-gray-600 font-medium">{(r.confidence_score * 100).toFixed(0)}%</span></span>
                      )}
                      {r.oom_risk && (
                        <span className={`font-medium ${riskColor[r.oom_risk] ?? ''}`}>OOM: {r.oom_risk}</span>
                      )}
                    </div>
                  </div>
                  <div className="flex items-center gap-3 shrink-0">
                    <span className="text-xs text-gray-400">
                      {new Date(r.predicted_at).toLocaleDateString(locale)}
                    </span>
                    <Link
                      to={`/results/${r.result_id}`}
                      className="text-xs text-blue-600 hover:text-blue-800 border border-blue-100 hover:border-blue-300 px-2 py-0.5 rounded transition-colors"
                    >
                      {t('dashboard.viewResult')}
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Drift 경고 */}
        <div className="bg-white border border-gray-200 rounded-xl shadow-sm p-5">
          <h2 className="text-sm font-semibold text-gray-800 mb-4">{t('dashboard.driftAlerts')}</h2>
          {data.drift_scenarios.length === 0 ? (
            <p className="text-sm text-gray-400">{t('dashboard.noDrift')}</p>
          ) : (
            <ul className="space-y-2">
              {data.drift_scenarios.map((d) => (
                <li key={d.scenario_id} className="flex items-center justify-between gap-2 text-sm">
                  <div className="flex items-center gap-2 min-w-0">
                    <span className="w-2 h-2 rounded-full bg-yellow-400 shrink-0" />
                    <span className="text-gray-700 truncate">{d.scenario_name}</span>
                  </div>
                  <Link
                    to={`/scenarios/${d.scenario_id}`}
                    className="text-xs text-blue-600 hover:text-blue-800 shrink-0"
                  >
                    {t('dashboard.viewScenario')}
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}
