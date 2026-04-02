import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { simulationsApi } from '@/api/simulations'
import { feedbackApi } from '@/api/feedback'
import type { SimulateResponse, SimulationResultResponse } from '@/types/simulation'
import type { FeedbackRecord, FeedbackCreate } from '@/types/feedback'
import RiskBadge from '@/components/RiskBadge'
import BottleneckList from '@/components/BottleneckList'
import LatencyChart from '@/components/charts/LatencyChart'
import ResourceChart from '@/components/charts/ResourceChart'
import { exportResultsCsv } from '@/utils/exportCsv'
import { formatCost, currencySymbol } from '@/utils/formatCost'

const EMPTY_FEEDBACK: FeedbackCreate = {
  actual_latency_p95_ms: null,
  actual_throughput_rps: null,
  actual_gpu_util_pct: null,
  actual_cost_per_hour: null,
  sla_violated: false,
  source: 'MANUAL',
}

export default function SimulationResultPage() {
  const { resultId } = useParams<{ resultId: string }>()
  const navigate = useNavigate()
  const { t, i18n } = useTranslation()
  const [data, setData] = useState<SimulateResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [feedbacks, setFeedbacks] = useState<FeedbackRecord[]>([])
  const [showFeedbackForm, setShowFeedbackForm] = useState(false)
  const [feedbackForm, setFeedbackForm] = useState<FeedbackCreate>({ ...EMPTY_FEEDBACK })
  const [submittingFeedback, setSubmittingFeedback] = useState(false)
  const [feedbackError, setFeedbackError] = useState<string | null>(null)

  useEffect(() => {
    if (!resultId) return
    Promise.all([
      simulationsApi.getResult(resultId),
      feedbackApi.list(resultId),
    ])
      .then(([d, fb]) => { setData(d); setFeedbacks(fb) })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [resultId])

  const handleFeedbackSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!resultId) return
    setSubmittingFeedback(true)
    setFeedbackError(null)
    try {
      const created = await feedbackApi.create(resultId, feedbackForm)
      setFeedbacks((p) => [created, ...p])
      setShowFeedbackForm(false)
      setFeedbackForm({ ...EMPTY_FEEDBACK })
    } catch (err) {
      setFeedbackError((err as Error).message)
    } finally {
      setSubmittingFeedback(false)
    }
  }

  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'

  if (loading) return <p className="text-gray-500">{t('common.loading')}</p>
  if (error) return <p className="text-red-600">{error}</p>
  if (!data) return null

  const { simulation_result: r, recommendations } = data
  const perf = r.performance
  const res = r.resources
  const cost = r.cost
  const risk = r.risk
  const currency = (r.infra_currency as 'USD' | 'KRW') ?? 'USD'
  const symbol = currencySymbol(currency)

  return (
    <div className="max-w-5xl">
      <div className="mb-6">
        <button
          onClick={() => navigate(-1)}
          className="text-sm text-gray-400 hover:text-gray-700 mb-1"
        >
          {t('simulation.backToScenario')}
        </button>
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold text-gray-900">{t('simulation.title')}</h1>
          <span className="text-sm text-gray-400">{t('simulation.engine')} {r.engine_version}</span>
          {r.confidence_score != null && (
            <span className="text-sm bg-blue-50 text-blue-700 px-2 py-0.5 rounded font-medium">
              {t('simulation.confidence')} {(r.confidence_score * 100).toFixed(0)}%
            </span>
          )}
          <button
            onClick={() => exportResultsCsv([r], `result_${r.id.slice(0, 8)}.csv`)}
            className="ml-auto text-sm text-gray-500 hover:text-gray-800 border border-gray-300 hover:border-gray-400 px-3 py-1 rounded-lg transition-colors"
          >
            {t('common.exportCsv')}
          </button>
        </div>
        <p className="text-sm text-gray-400 mt-1">
          {new Date(r.predicted_at).toLocaleString(locale)}
        </p>
      </div>

      {/* 메모 */}
      <MemoSection resultId={r.id} initialMemo={r.memo ?? null} />

      {/* 핵심 지표 요약 */}
      <div className="grid grid-cols-4 gap-4 mb-8">
        <KpiCard
          label={t('simulation.p95Latency')}
          value={perf.latency_p95_ms != null ? `${perf.latency_p95_ms.toFixed(0)} ms` : '—'}
          sub={perf.latency_p99_ms != null ? `p99: ${perf.latency_p99_ms.toFixed(0)} ms` : undefined}
        />
        <KpiCard
          label={t('simulation.throughput')}
          value={perf.throughput_rps != null ? `${perf.throughput_rps.toFixed(1)} RPS` : '—'}
          sub={perf.queue_wait_ms != null ? t('simulation.queueWait', { v: perf.queue_wait_ms.toFixed(0) }) : undefined}
        />
        <KpiCard
          label={t('simulation.costPerHour')}
          value={formatCost(cost.cost_per_hour, currency, '')}
          sub={cost.cost_per_request != null ? t('simulation.costPerRequest', { v: cost.cost_per_request.toFixed(6) }) : undefined}
        />
        <KpiCard
          label={t('simulation.slaViolationProb')}
          value={risk.sla_violation_probability != null ? `${(risk.sla_violation_probability * 100).toFixed(0)}%` : '—'}
          highlight={
            risk.sla_violation_probability != null && risk.sla_violation_probability > 0.15
              ? 'text-red-600'
              : 'text-green-600'
          }
        />
      </div>

      <div className="grid grid-cols-2 gap-6 mb-8">
        {/* Latency 차트 */}
        <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">{t('simulation.latencyDist')}</h2>
          <LatencyChart
            p50={perf.latency_p50_ms}
            p95={perf.latency_p95_ms}
            p99={perf.latency_p99_ms}
          />
        </div>

        {/* 리소스 차트 */}
        <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-gray-700 mb-4">{t('simulation.resourceUsage')}</h2>
          <ResourceChart
            gpuUtil={res.gpu_utilization_pct}
            gpuMemory={res.gpu_memory_usage_pct}
            cpuUtil={res.cpu_utilization_pct}
          />
        </div>
      </div>

      {/* 리스크 지표 */}
      <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm mb-6">
        <h2 className="text-sm font-semibold text-gray-700 mb-4">{t('simulation.riskMetrics')}</h2>
        <div className="grid grid-cols-3 gap-6">
          <div>
            <p className="text-xs text-gray-500 mb-1">{t('simulation.oomRisk')}</p>
            <RiskBadge level={risk.oom_risk} />
          </div>
          <div>
            <p className="text-xs text-gray-500 mb-1">{t('simulation.scalingMissRisk')}</p>
            <RiskBadge level={risk.scaling_miss_risk} />
          </div>
          <div>
            <p className="text-xs text-gray-500 mb-1">{t('simulation.instabilityRisk')}</p>
            <RiskBadge level={risk.instability_risk} />
          </div>
        </div>
      </div>

      {/* 병목 요인 */}
      {risk.bottlenecks.length > 0 && (
        <div className="mb-6">
          <h2 className="text-sm font-semibold text-gray-700 mb-3">{t('simulation.bottlenecks')}</h2>
          <BottleneckList items={risk.bottlenecks} />
        </div>
      )}

      {/* 피드백 */}
      <div className="mb-8">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-gray-900">{t('simulation.feedback')}</h2>
          {!showFeedbackForm && (
            <button
              onClick={() => setShowFeedbackForm(true)}
              className="text-sm text-blue-600 hover:text-blue-800 font-medium px-3 py-1.5 border border-blue-200 rounded-lg hover:bg-blue-50 transition-colors"
            >
              {t('simulation.feedbackAdd')}
            </button>
          )}
        </div>

        {showFeedbackForm && (
          <form
            onSubmit={handleFeedbackSubmit}
            className="bg-white border border-blue-100 rounded-xl p-5 shadow-sm mb-4 space-y-4"
          >
            <h3 className="text-sm font-semibold text-gray-700">{t('simulation.feedbackTitle')}</h3>
            {feedbackError && <p className="text-xs text-red-600 bg-red-50 rounded p-2">{feedbackError}</p>}
            <div className="grid grid-cols-4 gap-3">
              <FF label={t('simulation.actualLatency')}>
                <input
                  type="number" step="0.1" min="0"
                  value={feedbackForm.actual_latency_p95_ms ?? ''}
                  onChange={(e) => setFeedbackForm((p) => ({ ...p, actual_latency_p95_ms: e.target.value ? Number(e.target.value) : null }))}
                  className="input" placeholder="예: 920"
                />
              </FF>
              <FF label={t('simulation.actualThroughput')}>
                <input
                  type="number" step="0.1" min="0"
                  value={feedbackForm.actual_throughput_rps ?? ''}
                  onChange={(e) => setFeedbackForm((p) => ({ ...p, actual_throughput_rps: e.target.value ? Number(e.target.value) : null }))}
                  className="input" placeholder="예: 43"
                />
              </FF>
              <FF label={t('simulation.actualGpuUtil')}>
                <input
                  type="number" step="0.1" min="0" max="100"
                  value={feedbackForm.actual_gpu_util_pct ?? ''}
                  onChange={(e) => setFeedbackForm((p) => ({ ...p, actual_gpu_util_pct: e.target.value ? Number(e.target.value) : null }))}
                  className="input" placeholder="예: 85"
                />
              </FF>
              <FF label={`${t('simulation.actualCost')} (${symbol})`}>
                <input
                  type="number" step="0.001" min="0"
                  value={feedbackForm.actual_cost_per_hour ?? ''}
                  onChange={(e) => setFeedbackForm((p) => ({ ...p, actual_cost_per_hour: e.target.value ? Number(e.target.value) : null }))}
                  className="input" placeholder="예: 10.1"
                />
              </FF>
            </div>
            <div className="flex items-center gap-6">
              <label className="flex items-center gap-2 text-sm text-gray-700 cursor-pointer">
                <input
                  type="checkbox"
                  checked={feedbackForm.sla_violated}
                  onChange={(e) => setFeedbackForm((p) => ({ ...p, sla_violated: e.target.checked }))}
                  className="w-4 h-4 accent-red-500"
                />
                {t('simulation.slaViolated')}
              </label>
              <div>
                <select
                  value={feedbackForm.source}
                  onChange={(e) => setFeedbackForm((p) => ({ ...p, source: e.target.value as FeedbackCreate['source'] }))}
                  className="input w-36"
                >
                  <option value="MANUAL">{t('simulation.sourceManual')}</option>
                  <option value="PROMETHEUS">{t('simulation.sourcePrometheus')}</option>
                  <option value="DATADOG">{t('simulation.sourceDatadog')}</option>
                </select>
              </div>
            </div>
            <div className="flex gap-2 pt-1">
              <button
                type="submit"
                disabled={submittingFeedback}
                className="bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
              >
                {submittingFeedback ? t('simulation.submittingFeedback') : t('simulation.submitFeedback')}
              </button>
              <button
                type="button"
                onClick={() => { setShowFeedbackForm(false); setFeedbackError(null) }}
                className="text-sm text-gray-600 px-4 py-2 rounded-lg border border-gray-300 hover:border-gray-400 transition-colors"
              >
                {t('common.cancel')}
              </button>
            </div>
          </form>
        )}

        {feedbacks.length === 0 && !showFeedbackForm ? (
          <p className="text-gray-400 text-sm py-4 text-center border border-dashed border-gray-200 rounded-xl">
            {t('simulation.feedbackEmpty')}
          </p>
        ) : (
          feedbacks.length > 0 && (
            <div className="space-y-3">
              {feedbacks.map((fb) => (
                <FeedbackCard key={fb.id} fb={fb} predicted={r} />
              ))}
            </div>
          )
        )}
      </div>

      {/* 추천 */}
      {recommendations.length > 0 && (
        <div>
          <h2 className="text-lg font-semibold text-gray-900 mb-4">{t('simulation.recommendations')}</h2>
          <div className="grid grid-cols-2 gap-4">
            {recommendations.map((rec) => (
              <div
                key={rec.id}
                className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm"
              >
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-bold uppercase tracking-wide text-blue-600 bg-blue-50 px-2 py-0.5 rounded">
                    {rec.recommendation_type}
                  </span>
                </div>
                <dl className="space-y-1.5 text-sm mb-3">
                  {rec.recommended_batch_size != null && (
                    <div className="flex justify-between">
                      <dt className="text-gray-500">{t('simulation.batchSize')}</dt>
                      <dd className="font-medium">{rec.recommended_batch_size}</dd>
                    </div>
                  )}
                  {rec.recommended_replica_count != null && (
                    <div className="flex justify-between">
                      <dt className="text-gray-500">{t('simulation.minReplica')}</dt>
                      <dd className="font-medium">{rec.recommended_replica_count}</dd>
                    </div>
                  )}
                  {rec.recommended_hpa_threshold != null && (
                    <div className="flex justify-between">
                      <dt className="text-gray-500">{t('simulation.hpaThreshold')}</dt>
                      <dd className="font-medium">{rec.recommended_hpa_threshold}%</dd>
                    </div>
                  )}
                  {rec.expected_improvement?.latency_p95_delta_ms != null && (
                    <div className="flex justify-between">
                      <dt className="text-gray-500">{t('simulation.latencyChange')}</dt>
                      <dd className={`font-medium ${rec.expected_improvement.latency_p95_delta_ms < 0 ? 'text-green-600' : 'text-red-600'}`}>
                        {rec.expected_improvement.latency_p95_delta_ms > 0 ? '+' : ''}
                        {rec.expected_improvement.latency_p95_delta_ms.toFixed(0)} ms
                      </dd>
                    </div>
                  )}
                  {rec.expected_improvement?.cost_delta_per_hour != null && (
                    <div className="flex justify-between">
                      <dt className="text-gray-500">{t('simulation.costChange')}</dt>
                      <dd className={`font-medium ${rec.expected_improvement.cost_delta_per_hour < 0 ? 'text-green-600' : 'text-red-600'}`}>
                        {rec.expected_improvement.cost_delta_per_hour > 0 ? '+' : ''}
                        ${rec.expected_improvement.cost_delta_per_hour.toFixed(3)}/hr
                      </dd>
                    </div>
                  )}
                </dl>
                {rec.rationale && (
                  <pre className="text-xs text-gray-500 whitespace-pre-wrap bg-gray-50 rounded p-2 leading-relaxed">
                    {rec.rationale}
                  </pre>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

function FF({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-xs font-medium text-gray-600 mb-1">{label}</label>
      {children}
    </div>
  )
}

function FeedbackCard({
  fb,
  predicted,
}: {
  fb: FeedbackRecord
  predicted: SimulationResultResponse
}) {
  const { t, i18n } = useTranslation()
  const fbCurrency = (predicted.infra_currency as 'USD' | 'KRW') ?? 'USD'
  const fbSymbol = currencySymbol(fbCurrency)
  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'

  const rows: { label: string; actual: number | null; predicted: number | null; unit: string; lowerBetter: boolean; key: string }[] = [
    { label: t('simulation.p95Latency'), actual: fb.actual_latency_p95_ms, predicted: predicted.performance.latency_p95_ms, unit: 'ms', lowerBetter: true, key: 'p95Latency' },
    { label: t('simulation.throughput'), actual: fb.actual_throughput_rps, predicted: predicted.performance.throughput_rps, unit: 'RPS', lowerBetter: false, key: 'throughput' },
    { label: t('simulation.actualGpuUtil'), actual: fb.actual_gpu_util_pct, predicted: predicted.resources.gpu_utilization_pct, unit: '%', lowerBetter: false, key: 'gpuUtil' },
    { label: t('simulation.costPerHour'), actual: fb.actual_cost_per_hour, predicted: predicted.cost.cost_per_hour, unit: fbSymbol, lowerBetter: true, key: 'costPerHour' },
  ]

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm">
      <div className="flex items-center justify-between mb-3">
        <p className="text-xs text-gray-400">{new Date(fb.collected_at).toLocaleString(locale)} · {fb.source}</p>
        <div className="flex gap-2">
          {fb.sla_violated && (
            <span className="text-xs font-medium text-red-600 bg-red-50 border border-red-200 px-2 py-0.5 rounded-full">{t('simulation.slaViolatedBadge')}</span>
          )}
          {fb.drift_detected && (
            <span className="text-xs font-medium text-orange-600 bg-orange-50 border border-orange-200 px-2 py-0.5 rounded-full">{t('simulation.driftBadge')}</span>
          )}
        </div>
      </div>
      <div className="grid grid-cols-4 gap-3">
        {rows.map(({ label, actual, predicted: pred, unit, key }) => {
          const errPct =
            key === 'p95Latency' ? fb.latency_error_pct
            : key === 'throughput' ? fb.throughput_error_pct
            : null
          const isCost = key === 'costPerHour'
          return (
            <div key={key} className="text-sm">
              <p className="text-xs text-gray-500 mb-1">{label}</p>
              {actual != null ? (
                <>
                  <p className="font-semibold text-gray-900">{isCost ? formatCost(actual, fbCurrency, '') : `${actual.toFixed(1)} ${unit}`}</p>
                  {pred != null && (
                    <p className="text-xs text-gray-400">{t('simulation.predicted')} {isCost ? formatCost(pred, fbCurrency, '') : `${pred.toFixed(1)} ${unit}`}</p>
                  )}
                  {errPct != null && (
                    <p className={`text-xs font-medium ${errPct > 20 ? 'text-orange-500' : 'text-gray-400'}`}>
                      {t('simulation.errorPct', { v: errPct.toFixed(1) })}
                    </p>
                  )}
                </>
              ) : (
                <p className="text-gray-300">—</p>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}


function MemoSection({ resultId, initialMemo }: { resultId: string; initialMemo: string | null }) {
  const { t } = useTranslation()
  const [memo, setMemo] = useState(initialMemo ?? '')
  const [editing, setEditing] = useState(false)
  const [saved, setSaved] = useState(false)
  const [saving, setSaving] = useState(false)

  const handleSave = async () => {
    setSaving(true)
    try {
      await simulationsApi.updateMemo(resultId, memo.trim() || null)
      setEditing(false)
      setSaved(true)
      setTimeout(() => setSaved(false), 2000)
    } catch (err) {
      alert((err as Error).message)
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    setSaving(true)
    try {
      await simulationsApi.updateMemo(resultId, null)
      setMemo('')
      setEditing(false)
    } catch (err) {
      alert((err as Error).message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 mb-6 shadow-sm">
      <div className="flex items-center justify-between mb-2">
        <span className="text-sm font-semibold text-gray-700">{t('simulation.memo')}</span>
        <div className="flex gap-2">
          {!editing && (
            <button
              onClick={() => setEditing(true)}
              className="text-xs text-gray-400 hover:text-gray-700 transition-colors"
            >
              {t('simulation.memoEdit')}
            </button>
          )}
          {!editing && memo && (
            <button
              onClick={handleDelete}
              className="text-xs text-gray-300 hover:text-red-500 transition-colors"
            >
              {t('simulation.memoDelete')}
            </button>
          )}
          {saved && (
            <span className="text-xs text-green-600 font-medium">{t('simulation.memoSaved')}</span>
          )}
        </div>
      </div>

      {editing ? (
        <div className="space-y-2">
          <textarea
            value={memo}
            onChange={(e) => setMemo(e.target.value)}
            maxLength={500}
            rows={3}
            placeholder={t('simulation.memoPlaceholder')}
            className="w-full text-sm border border-gray-300 rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-blue-300 resize-none"
            autoFocus
          />
          <div className="flex items-center gap-2">
            <button
              onClick={handleSave}
              disabled={saving}
              className="text-sm bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white px-3 py-1 rounded-lg transition-colors"
            >
              {t('simulation.memoSave')}
            </button>
            <button
              onClick={() => setEditing(false)}
              className="text-sm text-gray-500 hover:text-gray-700 px-3 py-1 rounded-lg border border-gray-300 transition-colors"
            >
              {t('common.cancel')}
            </button>
            <span className="text-xs text-gray-400 ml-auto">{memo.length} / 500</span>
          </div>
        </div>
      ) : (
        <p
          onClick={() => setEditing(true)}
          className={`text-sm cursor-pointer rounded-lg px-1 py-0.5 -mx-1 transition-colors hover:bg-gray-50 ${
            memo ? 'text-gray-700 whitespace-pre-wrap' : 'text-gray-300 italic'
          }`}
        >
          {memo || t('simulation.memoPlaceholder')}
        </p>
      )}
    </div>
  )
}

function KpiCard({
  label,
  value,
  sub,
  highlight,
}: {
  label: string
  value: string
  sub?: string
  highlight?: string
}) {
  return (
    <div className="bg-white border border-gray-200 rounded-xl p-4 shadow-sm">
      <p className="text-xs text-gray-500 font-medium mb-1">{label}</p>
      <p className={`text-2xl font-bold ${highlight ?? 'text-gray-900'}`}>{value}</p>
      {sub && <p className="text-xs text-gray-400 mt-1">{sub}</p>}
    </div>
  )
}
