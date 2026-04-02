import { useEffect, useState } from 'react'
import { useParams, useNavigate, Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { scenariosApi } from '@/api/scenarios'
import { simulationsApi } from '@/api/simulations'
import type { ScenarioDetail, ScenarioVersion } from '@/types/scenario'
import type { SimulationResultSummary } from '@/types/simulation'
import { exportSummaryCsv } from '@/utils/exportCsv'
import TrendChart from '@/components/charts/TrendChart'
import { formatCost } from '@/utils/formatCost'


export default function ScenarioDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { t, i18n } = useTranslation()
  const [scenario, setScenario] = useState<ScenarioDetail | null>(null)
  const [results, setResults] = useState<SimulationResultSummary[]>([])
  const [versions, setVersions] = useState<ScenarioVersion[]>([])
  const [loading, setLoading] = useState(true)
  const [running, setRunning] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set())

  useEffect(() => {
    if (!id) return
    Promise.all([scenariosApi.get(id), simulationsApi.listResults(id), scenariosApi.listVersions(id)])
      .then(([s, r, v]) => {
        setScenario(s)
        setResults(r)
        setVersions(v)
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [id])

  const handleRun = async () => {
    if (!id) return
    setRunning(true)
    setError(null)
    try {
      const result = await simulationsApi.run(id)
      navigate(`/results/${result.simulation_result.id}`)
    } catch (err) {
      setError((err as Error).message)
      setRunning(false)
      // 시나리오 상태 재조회
      scenariosApi.get(id).then(setScenario).catch(() => {})
    }
  }

  if (loading) return <p className="text-gray-500">{t('common.loading')}</p>
  if (!scenario) return <p className="text-red-600">{t('scenario.notFound')}</p>

  const isRunnable = scenario.status !== 'RUNNING'
  const dateLocale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'

  return (
    <div>
      <div className="flex items-start justify-between mb-6">
        <div>
          <button
            onClick={() => navigate('/scenarios')}
            className="text-sm text-gray-400 hover:text-gray-700 mb-1"
          >
            {t('scenarioDetail.backToList')}
          </button>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold text-gray-900">{scenario.name}</h1>
            <span className="text-sm font-mono bg-gray-100 text-gray-500 px-2 py-0.5 rounded">
              v{scenario.version}
            </span>
          </div>
          {scenario.description && (
            <p className="text-gray-500 mt-1">{scenario.description}</p>
          )}
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => navigate(`/scenarios/${id}/edit`)}
            className="bg-white border border-gray-300 hover:border-gray-400 text-gray-700 font-semibold px-4 py-2.5 rounded-lg transition-colors"
          >
            {t('common.edit')}
          </button>
          <button
            onClick={handleRun}
            disabled={!isRunnable || running}
            className="bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-semibold px-5 py-2.5 rounded-lg transition-colors flex items-center gap-2"
          >
            {running ? (
              <>
                <span className="animate-spin inline-block w-4 h-4 border-2 border-white border-t-transparent rounded-full" />
                {t('scenarioDetail.running')}
              </>
            ) : (
              t('scenarioDetail.runSimulation')
            )}
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg p-3 mb-6">
          {error}
        </div>
      )}

      {/* Drift 경고 배너 */}
      {results.some((r) => r.has_drift) && (
        <div className="flex items-start gap-3 bg-amber-50 border border-amber-200 text-amber-800 text-sm rounded-xl p-4 mb-6">
          <span className="text-lg leading-none mt-0.5">⚠</span>
          <div>
            <p className="font-semibold">{t('scenarioDetail.driftBannerTitle')}</p>
            <p className="text-amber-700 mt-0.5">
              {t('scenarioDetail.driftBannerDesc')}
            </p>
          </div>
        </div>
      )}

      {/* 프로파일 요약 */}
      <div className="grid grid-cols-2 gap-4 mb-8">
        <ProfileCard title={t('scenarioDetail.workload')} items={[
          { k: t('scenarioDetail.workloadType'), v: scenario.workload_profile.workload_type },
          { k: t('scenarioDetail.requestRate'), v: `${scenario.workload_profile.request_rate_rps} RPS` },
          { k: t('scenarioDetail.burst'), v: `×${scenario.workload_profile.burstiness}` },
          { k: t('scenarioDetail.timeout'), v: `${scenario.workload_profile.timeout_ms} ms` },
        ]} />
        <ProfileCard title={t('scenarioDetail.model')} items={[
          { k: t('scenarioDetail.modelFamily'), v: scenario.model_profile.model_family },
          { k: t('scenarioDetail.modelSize'), v: `${scenario.model_profile.model_size_b}B` },
          { k: t('scenarioDetail.precision'), v: scenario.model_profile.precision },
          { k: t('scenarioDetail.memory'), v: `${scenario.model_profile.memory_footprint_gb} GB` },
        ]} />
        <ProfileCard title={t('scenarioDetail.infra')} items={[
          { k: t('scenarioDetail.gpu'), v: scenario.infra_profile.gpu_type },
          { k: t('scenarioDetail.gpuCount'), v: `${scenario.infra_profile.gpu_count_per_node}개/노드` },
          { k: t('scenarioDetail.nodeCount'), v: `${scenario.infra_profile.node_count}` },
          { k: t('scenarioDetail.cost'), v: formatCost(scenario.infra_profile.cost_per_hour, (scenario.infra_profile.currency as 'USD' | 'KRW') ?? 'USD') },
        ]} />
        <ProfileCard title={t('scenarioDetail.policy')} items={[
          { k: t('scenarioDetail.replica'), v: `${scenario.policy_profile.replica_min}~${scenario.policy_profile.replica_max}` },
          { k: t('scenarioDetail.batchSize'), v: `${scenario.policy_profile.batch_size}` },
          { k: t('scenarioDetail.concurrency'), v: `${scenario.policy_profile.concurrency_per_replica}/replica` },
          { k: t('scenarioDetail.hpa'), v: `${scenario.policy_profile.hpa_metric} > ${scenario.policy_profile.hpa_threshold}%` },
        ]} />
      </div>

      {/* 최적화 목표 */}
      <div className="mb-8 bg-blue-50 border border-blue-100 rounded-xl p-4">
        <p className="text-sm font-medium text-blue-800">
          {t('scenarioDetail.objectiveLabel')}: <span className="font-bold">{scenario.objective}</span>
          {scenario.sla_target_p95_ms && (
            <span className="ml-4">{t('scenarioDetail.slaTarget')}: <span className="font-bold">{scenario.sla_target_p95_ms} ms</span></span>
          )}
          {scenario.cost_limit_per_hour && (
            <span className="ml-4">{t('scenarioDetail.costLimit')}: <span className="font-bold">{formatCost(scenario.cost_limit_per_hour, (scenario.infra_profile?.currency as 'USD' | 'KRW') ?? 'USD')}</span></span>
          )}
        </p>
      </div>

      {/* 버전별 트렌드 */}
      {results.length > 0 && (
        <TrendChart results={results} slaTarget={scenario.sla_target_p95_ms} />
      )}

      {/* 이전 결과 목록 */}
      {results.length > 0 && (
        <div>
          <div className="flex items-center justify-between mb-3">
            <h2 className="text-lg font-semibold text-gray-900">{t('scenarioDetail.previousResults')}</h2>
            <div className="flex gap-2">
              <button
                onClick={() => exportSummaryCsv(results, scenario.name)}
                className="text-sm text-gray-500 hover:text-gray-800 border border-gray-300 hover:border-gray-400 px-3 py-1.5 rounded-lg transition-colors"
              >
                {t('common.exportCsv')}
              </button>
              {selectedIds.size >= 2 && (
                <button
                  onClick={() => navigate(`/compare?ids=${[...selectedIds].join(',')}`)}
                  className="bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
                >
                  {t('scenarioDetail.compareSelected', { n: selectedIds.size })}
                </button>
              )}
            </div>
          </div>
          <div className="space-y-2">
            {results.map((r) => (
              <div
                key={r.id}
                className={`flex items-center gap-3 bg-white border rounded-xl px-4 py-3 hover:shadow-sm transition-shadow ${
                  selectedIds.has(r.id) ? 'border-indigo-300 bg-indigo-50' : 'border-gray-200'
                }`}
              >
                <input
                  type="checkbox"
                  checked={selectedIds.has(r.id)}
                  onChange={(e) => {
                    setSelectedIds((prev) => {
                      const next = new Set(prev)
                      e.target.checked ? next.add(r.id) : next.delete(r.id)
                      return next
                    })
                  }}
                  className="w-4 h-4 accent-indigo-600 cursor-pointer flex-shrink-0"
                />
                <Link
                  to={`/results/${r.id}`}
                  className="flex items-center justify-between flex-1 min-w-0"
                >
                  <div className="flex items-center gap-2 text-sm text-gray-500">
                    {new Date(r.predicted_at).toLocaleString(dateLocale)}
                    <span className="text-xs bg-gray-100 text-gray-500 px-1.5 py-0.5 rounded font-mono">
                      v{r.scenario_version ?? '?'}
                    </span>
                    {r.has_drift && (
                      <span className="text-xs font-medium text-amber-600 bg-amber-50 border border-amber-200 px-1.5 py-0.5 rounded-full">
                        {t('scenarioDetail.drift')}
                      </span>
                    )}
                  </div>
                  <div className="flex gap-6 text-sm">
                    <Metric label={t('scenarioDetail.p95Latency')} value={r.latency_p95_ms != null ? `${r.latency_p95_ms.toFixed(0)} ms` : '—'} />
                    <Metric label={t('scenarioDetail.hourCost')} value={formatCost(r.cost_per_hour, r.infra_currency ?? 'USD')} />
                    <Metric label={t('scenarioDetail.slaViolation')} value={r.sla_violation_probability != null ? `${(r.sla_violation_probability * 100).toFixed(0)}%` : '—'} />
                    <Metric label={t('scenarioDetail.confidence')} value={r.confidence_score != null ? `${(r.confidence_score * 100).toFixed(0)}%` : '—'} />
                  </div>
                  {r.memo && (
                    <p className="text-xs text-gray-500 mt-1.5 italic truncate">
                      📝 {r.memo}
                    </p>
                  )}
                </Link>
              </div>
            ))}
          </div>
          {results.length >= 2 && selectedIds.size < 2 && (
            <p className="text-xs text-gray-400 mt-2">{t('scenarioDetail.compareHint')}</p>
          )}
        </div>
      )}

      {/* 버전 히스토리 */}
      {versions.length > 0 && (
        <div className="mt-8">
          <h2 className="text-lg font-semibold text-gray-900 mb-3">{t('scenarioDetail.versionHistory')}</h2>
          <div className="space-y-3">
            {versions.map((v) => {
              const versionResults = results.filter((r) => r.scenario_version === v.version)
              return (
                <div key={v.version} className={`bg-white border rounded-xl p-4 ${v.version === scenario.version ? 'border-blue-200 bg-blue-50' : 'border-gray-200'}`}>
                  <div className="flex items-center gap-2 mb-2">
                    <span className={`text-sm font-bold px-2 py-0.5 rounded font-mono ${v.version === scenario.version ? 'bg-blue-600 text-white' : 'bg-gray-100 text-gray-600'}`}>
                      v{v.version}
                    </span>
                    {v.version === scenario.version && <span className="text-xs text-blue-600 font-medium">{t('common.current')}</span>}
                    <span className="text-xs text-gray-400 ml-auto">{new Date(v.created_at).toLocaleString(dateLocale)}</span>
                  </div>
                  {v.changes && v.changes.length > 0 ? (
                    <ul className="space-y-1 mb-3">
                      {v.changes.map((c) => (
                        <li key={c.field} className="text-sm flex items-start gap-2">
                          <span className="text-gray-500 shrink-0">{c.label}:</span>
                          <span className="text-red-500 line-through">{c.old_value}</span>
                          <span className="text-gray-400">→</span>
                          <span className="text-green-600 font-medium">{c.new_value}</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="text-sm text-gray-400 mb-3">{t('scenarioDetail.initialCreate')}</p>
                  )}
                  {versionResults.length > 0 && (
                    <div className="flex flex-wrap gap-2 pt-2 border-t border-gray-100">
                      {versionResults.map((r) => (
                        <Link
                          key={r.id}
                          to={`/results/${r.id}`}
                          className="text-xs text-blue-600 hover:text-blue-800 bg-white border border-blue-100 hover:border-blue-300 px-2.5 py-1 rounded-lg flex items-center gap-1.5 transition-colors"
                        >
                          {new Date(r.predicted_at).toLocaleString(dateLocale, { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' })}
                          {r.latency_p95_ms != null && <span className="text-gray-400">· {r.latency_p95_ms.toFixed(0)}ms</span>}
                          {r.has_drift && <span className="text-amber-500 font-medium">{t('scenarioDetail.drift')}</span>}
                        </Link>
                      ))}
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}

function ProfileCard({ title, items }: { title: string; items: { k: string; v: string }[] }) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm">
      <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">{title}</h3>
      <dl className="space-y-1">
        {items.map(({ k, v }) => (
          <div key={k} className="flex justify-between text-sm">
            <dt className="text-gray-500">{k}</dt>
            <dd className="font-medium text-gray-900">{v}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="text-right">
      <div className="text-xs text-gray-400">{label}</div>
      <div className="font-medium text-gray-900">{value}</div>
    </div>
  )
}
