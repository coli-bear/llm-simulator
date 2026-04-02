import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { profilesApi } from '@/api/profiles'
import { scenariosApi } from '@/api/scenarios'
import type { WorkloadProfile, ModelProfile, InfraProfile, PolicyProfile } from '@/types/profiles'
import type { ObjectiveType } from '@/types/scenario'
import { currencySymbol } from '@/utils/formatCost'

const OBJECTIVE_VALUES: ObjectiveType[] = ['BALANCED', 'COST_MINIMIZE', 'PERF_MAXIMIZE', 'SLA_FIRST']

export default function ScenarioCreatePage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const [workloads, setWorkloads] = useState<WorkloadProfile[]>([])
  const [models, setModels] = useState<ModelProfile[]>([])
  const [infraList, setInfraList] = useState<InfraProfile[]>([])
  const [policies, setPolicies] = useState<PolicyProfile[]>([])
  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const [form, setForm] = useState({
    name: '',
    description: '',
    workload_profile_id: '',
    model_profile_id: '',
    infra_profile_id: '',
    policy_profile_id: '',
    objective: 'BALANCED' as ObjectiveType,
    sla_target_p95_ms: '',
    cost_limit_per_hour: '',
  })

  useEffect(() => {
    Promise.all([
      profilesApi.listWorkloads(),
      profilesApi.listModels(),
      profilesApi.listInfra(),
      profilesApi.listPolicies(),
    ])
      .then(([w, m, i, p]) => {
        setWorkloads(w.data)
        setModels(m.data)
        setInfraList(i.data)
        setPolicies(p.data)
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [])

  const set = (key: keyof typeof form, value: string) =>
    setForm((prev) => ({ ...prev, [key]: value }))

  const selectedInfra = infraList.find(i => i.id === form.infra_profile_id)
  const symbol = currencySymbol((selectedInfra?.currency as 'USD' | 'KRW') ?? 'USD')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.name || !form.workload_profile_id || !form.model_profile_id ||
        !form.infra_profile_id || !form.policy_profile_id) {
      setError(t('scenarioCreate.validationError'))
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      const scenario = await scenariosApi.create({
        name: form.name,
        description: form.description || undefined,
        workload_profile_id: form.workload_profile_id,
        model_profile_id: form.model_profile_id,
        infra_profile_id: form.infra_profile_id,
        policy_profile_id: form.policy_profile_id,
        objective: form.objective,
        sla_target_p95_ms: form.sla_target_p95_ms ? Number(form.sla_target_p95_ms) : null,
        cost_limit_per_hour: form.cost_limit_per_hour ? Number(form.cost_limit_per_hour) : null,
      })
      navigate(`/scenarios/${scenario.id}`)
    } catch (err) {
      setError((err as Error).message)
      setSubmitting(false)
    }
  }

  if (loading) return <p className="text-gray-500">{t('common.loading')}</p>

  return (
    <div className="max-w-2xl">
      <h1 className="text-2xl font-bold text-gray-900 mb-6">{t('scenarioCreate.title')}</h1>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg p-3 mb-4">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="space-y-5">
        <Section title={t('scenarioCreate.basicInfo')}>
          <Field label={t('scenarioCreate.nameLabel')} tip={t('scenarioCreate.nameTip')}>
            <input
              type="text"
              value={form.name}
              onChange={(e) => set('name', e.target.value)}
              className="input"
              placeholder={t('scenarioCreate.namePlaceholder')}
              required
            />
          </Field>
          <Field label={t('scenarioCreate.descLabel')} tip={t('scenarioCreate.descTip')}>
            <input
              type="text"
              value={form.description}
              onChange={(e) => set('description', e.target.value)}
              className="input"
              placeholder={t('common.optional')}
            />
          </Field>
        </Section>

        <Section title={t('scenarioCreate.profileSelect')}>
          <Field label={t('scenarioCreate.workloadLabel')} tip={t('scenarioCreate.workloadTip')}>
            <Select
              value={form.workload_profile_id}
              onChange={(v) => set('workload_profile_id', v)}
              placeholder={t('common.select')}
              options={workloads.map((w) => ({
                value: w.id,
                label: `${w.name} (${w.workload_type}, ${w.request_rate_rps} RPS)`,
              }))}
            />
          </Field>
          <Field label={t('scenarioCreate.modelLabel')} tip={t('scenarioCreate.modelTip')}>
            <Select
              value={form.model_profile_id}
              onChange={(v) => set('model_profile_id', v)}
              placeholder={t('common.select')}
              options={models.map((m) => ({
                value: m.id,
                label: `${m.name} (${m.model_family}, ${m.memory_footprint_gb}GB)`,
              }))}
            />
          </Field>
          <Field label={t('scenarioCreate.infraLabel')} tip={t('scenarioCreate.infraTip')}>
            <Select
              value={form.infra_profile_id}
              onChange={(v) => set('infra_profile_id', v)}
              placeholder={t('common.select')}
              options={infraList.map((i) => ({
                value: i.id,
                label: `${i.name} (${i.gpu_type} ×${i.gpu_count_per_node})`,
              }))}
            />
          </Field>
          <Field label={t('scenarioCreate.policyLabel')} tip={t('scenarioCreate.policyTip')}>
            <Select
              value={form.policy_profile_id}
              onChange={(v) => set('policy_profile_id', v)}
              placeholder={t('common.select')}
              options={policies.map((p) => ({
                value: p.id,
                label: `${p.name} (replica ${p.replica_min}~${p.replica_max}, batch ${p.batch_size})`,
              }))}
            />
          </Field>
        </Section>

        <Section title={t('scenarioCreate.objective')}>
          <p className="text-xs text-gray-400 -mt-1 mb-2">{t('scenarioCreate.objectiveHint')}</p>
          <div className="grid grid-cols-2 gap-3">
            {OBJECTIVE_VALUES.map((o) => (
              <Tooltip key={o} text={t(`scenarioCreate.objectives.${o}_tip`)} position="top">
                <button
                  type="button"
                  onClick={() => set('objective', o)}
                  className={`w-full text-sm px-4 py-2.5 rounded-lg border font-medium transition-colors ${
                    form.objective === o
                      ? 'bg-blue-600 border-blue-600 text-white'
                      : 'border-gray-300 text-gray-700 hover:border-blue-400'
                  }`}
                >
                  {t(`scenarioCreate.objectives.${o}`)}
                </button>
              </Tooltip>
            ))}
          </div>
        </Section>

        <Section title={t('scenarioCreate.constraints')}>
          <div className="grid grid-cols-2 gap-4">
            <Field label={t('scenarioCreate.slaLabel')} tip={t('scenarioCreate.slaTip')}>
              <input
                type="number"
                value={form.sla_target_p95_ms}
                onChange={(e) => set('sla_target_p95_ms', e.target.value)}
                className="input"
                placeholder={t('scenarioCreate.slaPlaceholder')}
                min="1"
              />
            </Field>
            <Field label={`${t('scenarioCreate.costLabel')} (${symbol})`} tip={t('scenarioCreate.costTip')}>
              <input
                type="number"
                value={form.cost_limit_per_hour}
                onChange={(e) => set('cost_limit_per_hour', e.target.value)}
                className="input"
                placeholder={t('scenarioCreate.costPlaceholder')}
                min="0"
                step="0.01"
              />
            </Field>
          </div>
        </Section>

        <div className="flex gap-3 pt-2">
          <button
            type="submit"
            disabled={submitting}
            className="bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-medium px-6 py-2 rounded-lg transition-colors"
          >
            {submitting ? t('scenarioCreate.submitting') : t('scenarioCreate.submit')}
          </button>
          <button
            type="button"
            onClick={() => navigate('/scenarios')}
            className="text-gray-600 hover:text-gray-900 font-medium px-4 py-2 rounded-lg border border-gray-300 hover:border-gray-400 transition-colors"
          >
            {t('common.cancel')}
          </button>
        </div>
      </form>
    </div>
  )
}

function Tooltip({ text, children, position = 'right' }: {
  text: string; children: React.ReactNode; position?: 'right' | 'top' | 'left'
}) {
  const pos =
    position === 'top' ? 'bottom-full left-1/2 -translate-x-1/2 mb-2'
    : position === 'left' ? 'right-full top-0 mr-2'
    : 'left-full top-0 ml-2'
  return (
    <span className="relative group">
      {children}
      <span className={`absolute z-50 hidden group-hover:block w-64 bg-gray-900 text-white text-xs rounded-lg px-3 py-2.5 leading-relaxed shadow-xl pointer-events-none ${pos}`}>
        {text}
      </span>
    </span>
  )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <h3 className="text-sm font-semibold text-gray-500 uppercase tracking-wide mb-3">{title}</h3>
      <div className="bg-white border border-gray-200 rounded-xl p-4 space-y-3 shadow-sm">{children}</div>
    </div>
  )
}

function Field({ label, tip, children }: { label: string; tip?: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-1">
        {label}
        {tip && (
          <span className="relative group inline-flex items-center ml-1.5 align-middle">
            <span className="inline-flex items-center justify-center w-4 h-4 rounded-full bg-gray-100 hover:bg-gray-200 text-gray-400 text-xs cursor-help select-none leading-none transition-colors">?</span>
            <span className="absolute left-5 top-0 z-50 hidden group-hover:block w-64 bg-gray-900 text-white text-xs rounded-lg px-3 py-2.5 leading-relaxed shadow-xl pointer-events-none whitespace-normal">{tip}</span>
          </span>
        )}
      </label>
      {children}
    </div>
  )
}

function Select({ value, onChange, options, placeholder }: {
  value: string; onChange: (v: string) => void; options: { value: string; label: string }[]; placeholder: string
}) {
  return (
    <select value={value} onChange={(e) => onChange(e.target.value)} className="input">
      <option value="">{placeholder}</option>
      {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
    </select>
  )
}
