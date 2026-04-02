import { useEffect, useState, useCallback } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { scenariosApi } from '@/api/scenarios'
import type { Scenario, ObjectiveType, ScenarioStatus } from '@/types/scenario'

const statusColors: Record<string, string> = {
  DRAFT: 'bg-gray-100 text-gray-700',
  READY: 'bg-blue-100 text-blue-700',
  RUNNING: 'bg-yellow-100 text-yellow-700',
  COMPLETED: 'bg-green-100 text-green-700',
  FAILED: 'bg-red-100 text-red-700',
}

const OBJECTIVES: ObjectiveType[] = ['COST_MINIMIZE', 'PERF_MAXIMIZE', 'BALANCED', 'SLA_FIRST']
const STATUSES: ScenarioStatus[] = ['DRAFT', 'READY', 'RUNNING', 'COMPLETED', 'FAILED']

export default function ScenarioListPage() {
  const { t, i18n } = useTranslation()
  const [scenarios, setScenarios] = useState<Scenario[]>([])
  const [total, setTotal] = useState(0)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const navigate = useNavigate()

  const [nameQuery, setNameQuery] = useState('')
  const [objective, setObjective] = useState('')
  const [status, setStatus] = useState('')

  const load = useCallback((name: string, obj: string, sts: string) => {
    setLoading(true)
    scenariosApi
      .list({
        name: name || undefined,
        objective: obj || undefined,
        status: sts || undefined,
      })
      .then((res) => { setScenarios(res.data); setTotal(res.meta.total) })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => { load('', '', '') }, [load])

  // 이름 검색: 300ms 디바운스
  useEffect(() => {
    const timer = setTimeout(() => load(nameQuery, objective, status), 300)
    return () => clearTimeout(timer)
  }, [nameQuery, objective, status, load])

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation()
    if (!confirm(t('scenario.deleteConfirm'))) return
    try {
      await scenariosApi.delete(id)
      setScenarios((prev) => prev.filter((s) => s.id !== id))
      setTotal((p) => p - 1)
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const handleClone = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation()
    try {
      const cloned = await scenariosApi.clone(id)
      setScenarios((prev) => [cloned, ...prev])
      setTotal((p) => p + 1)
      navigate(`/scenarios/${cloned.id}`)
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'
  const hasFilter = nameQuery || objective || status

  return (
    <div>
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('scenario.title')}</h1>
          <p className="text-sm text-gray-500 mt-0.5">{t('scenario.subtitle')}</p>
        </div>
        <Link
          to="/scenarios/new"
          className="bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
        >
          {t('scenario.new')}
        </Link>
      </div>

      {/* 필터 바 */}
      <div className="flex gap-3 mb-5">
        <input
          type="text"
          value={nameQuery}
          onChange={(e) => setNameQuery(e.target.value)}
          placeholder={t('scenario.searchPlaceholder')}
          className="input w-56"
        />
        <select
          value={objective}
          onChange={(e) => setObjective(e.target.value)}
          className="input w-44"
        >
          <option value="">{t('scenario.filterObjective')}: {t('scenario.filterAll')}</option>
          {OBJECTIVES.map((o) => (
            <option key={o} value={o}>{o}</option>
          ))}
        </select>
        <select
          value={status}
          onChange={(e) => setStatus(e.target.value)}
          className="input w-36"
        >
          <option value="">{t('scenario.filterStatus')}: {t('scenario.filterAll')}</option>
          {STATUSES.map((s) => (
            <option key={s} value={s}>{t(`scenario.status.${s}`)}</option>
          ))}
        </select>
        {hasFilter && (
          <button
            onClick={() => { setNameQuery(''); setObjective(''); setStatus('') }}
            className="text-sm text-gray-400 hover:text-gray-700 px-2 transition-colors"
          >
            ✕
          </button>
        )}
        <span className="text-sm text-gray-400 self-center ml-auto">
          {!loading && t('scenario.resultCount', { n: total })}
        </span>
      </div>

      {loading && <p className="text-gray-500">{t('common.loading')}</p>}
      {error && <p className="text-red-600">{error}</p>}

      {!loading && scenarios.length === 0 && (
        <div className="text-center py-20 text-gray-400">
          <p className="text-lg">{t('scenario.empty')}</p>
          <p className="text-sm mt-1">{t('scenario.emptyHint')}</p>
        </div>
      )}

      <div className="grid gap-4">
        {scenarios.map((s) => (
          <div
            key={s.id}
            onClick={() => navigate(`/scenarios/${s.id}`)}
            className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm hover:shadow-md cursor-pointer transition-shadow"
          >
            <div className="flex items-start justify-between">
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <h2 className="text-base font-semibold text-gray-900 truncate">{s.name}</h2>
                  <span className={`text-xs px-2 py-0.5 rounded font-medium ${statusColors[s.status]}`}>
                    {t(`scenario.status.${s.status}`)}
                  </span>
                </div>
                {s.description && (
                  <p className="text-sm text-gray-500 truncate">{s.description}</p>
                )}
                <div className="flex gap-4 mt-2 text-xs text-gray-400">
                  <span>{t('scenario.objective')}: <span className="font-medium text-gray-600">{s.objective}</span></span>
                  {s.sla_target_p95_ms && (
                    <span>{t('scenario.sla')}: <span className="font-medium text-gray-600">{s.sla_target_p95_ms}ms</span></span>
                  )}
                  <span>{new Date(s.created_at).toLocaleDateString(locale)}</span>
                </div>
              </div>
              <div className="ml-4 flex gap-2 shrink-0">
                <button
                  onClick={(e) => handleClone(s.id, e)}
                  className="text-gray-300 hover:text-blue-500 text-sm transition-colors"
                >
                  {t('scenario.clone')}
                </button>
                <button
                  onClick={(e) => handleDelete(s.id, e)}
                  className="text-gray-300 hover:text-red-500 text-sm transition-colors"
                >
                  {t('common.delete')}
                </button>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
