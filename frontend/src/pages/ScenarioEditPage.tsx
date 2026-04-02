import { useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { profilesApi } from '@/api/profiles'
import { scenariosApi } from '@/api/scenarios'
import type { WorkloadProfile, ModelProfile, InfraProfile, PolicyProfile } from '@/types/profiles'
import type { ObjectiveType, ScenarioDetail } from '@/types/scenario'
import { currencySymbol } from '@/utils/formatCost'

const OBJECTIVE_VALUES: ObjectiveType[] = ['BALANCED', 'COST_MINIMIZE', 'PERF_MAXIMIZE', 'SLA_FIRST']

export default function ScenarioEditPage() {
  const { t } = useTranslation()
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const [scenario, setScenario] = useState<ScenarioDetail | null>(null)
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
    if (!id) return
    Promise.all([
      scenariosApi.get(id),
      profilesApi.listWorkloads(),
      profilesApi.listModels(),
      profilesApi.listInfra(),
      profilesApi.listPolicies(),
    ])
      .then(([s, w, m, i, p]) => {
        setScenario(s)
        setWorkloads(w.data)
        setModels(m.data)
        setInfraList(i.data)
        setPolicies(p.data)
        setForm({
          name: s.name,
          description: s.description ?? '',
          workload_profile_id: s.workload_profile_id,
          model_profile_id: s.model_profile_id,
          infra_profile_id: s.infra_profile_id,
          policy_profile_id: s.policy_profile_id,
          objective: s.objective,
          sla_target_p95_ms: s.sla_target_p95_ms != null ? String(s.sla_target_p95_ms) : '',
          cost_limit_per_hour: s.cost_limit_per_hour != null ? String(s.cost_limit_per_hour) : '',
        })
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [id])

  const set = (key: keyof typeof form, value: string) =>
    setForm((prev) => ({ ...prev, [key]: value }))

  const selectedInfra = infraList.find(i => i.id === form.infra_profile_id)
  const symbol = currencySymbol((selectedInfra?.currency as 'USD' | 'KRW') ?? 'USD')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!id || !form.name || !form.workload_profile_id || !form.model_profile_id ||
        !form.infra_profile_id || !form.policy_profile_id) {
      setError(t('scenarioCreate.validationError'))
      return
    }
    setSubmitting(true)
    setError(null)
    try {
      await scenariosApi.update(id, {
        name: form.name,
        description: form.description || null,
        workload_profile_id: form.workload_profile_id,
        model_profile_id: form.model_profile_id,
        infra_profile_id: form.infra_profile_id,
        policy_profile_id: form.policy_profile_id,
        objective: form.objective,
        sla_target_p95_ms: form.sla_target_p95_ms ? Number(form.sla_target_p95_ms) : null,
        cost_limit_per_hour: form.cost_limit_per_hour ? Number(form.cost_limit_per_hour) : null,
      })
      navigate(`/scenarios/${id}`)
    } catch (err) {
      setError((err as Error).message)
      setSubmitting(false)
    }
  }

  if (loading) return <p className="text-gray-500">{t('common.loading')}</p>
  if (!scenario) return <p className="text-red-600">{t('scenario.notFound')}</p>

  return (
    <div className="max-w-2xl">
      <button onClick={() => navigate(`/scenarios/${id}`)} className="text-sm text-gray-400 hover:text-gray-700 mb-4">
        {t('scenarioEdit.backToDetail')}
      </button>
      <h1 className="text-2xl font-bold text-gray-900 mb-1">{t('scenarioEdit.title')}</h1>
      <p className="text-sm text-gray-500 mb-6">
        {t('scenarioEdit.versionNotice', { current: `v${scenario.version}`, next: `v${scenario.version + 1}` })}
      </p>

      {error && (
        <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-lg p-3 mb-4">{error}</div>
      )}

      <form onSubmit={handleSubmit} className="space-y-5">
        <Section title={t('scenarioCreate.basicInfo')}>
          <Field label={t('scenarioCreate.nameLabel')}>
            <input type="text" value={form.name} onChange={(e) => set('name', e.target.value)} className="input" required />
          </Field>
          <Field label={t('scenarioCreate.descLabel')}>
            <input type="text" value={form.description} onChange={(e) => set('description', e.target.value)} className="input" placeholder={t('common.optional')} />
          </Field>
        </Section>

        <Section title={t('scenarioCreate.profileSelect')}>
          <Field label={t('scenarioCreate.workloadLabel')}>
            <Select value={form.workload_profile_id} onChange={(v) => set('workload_profile_id', v)} placeholder={t('common.select')}
              options={workloads.map((w) => ({ value: w.id, label: `${w.name} (${w.workload_type}, ${w.request_rate_rps} RPS)` }))} />
          </Field>
          <Field label={t('scenarioCreate.modelLabel')}>
            <Select value={form.model_profile_id} onChange={(v) => set('model_profile_id', v)} placeholder={t('common.select')}
              options={models.map((m) => ({ value: m.id, label: `${m.name} (${m.model_family}, ${m.memory_footprint_gb}GB)` }))} />
          </Field>
          <Field label={t('scenarioCreate.infraLabel')}>
            <Select value={form.infra_profile_id} onChange={(v) => set('infra_profile_id', v)} placeholder={t('common.select')}
              options={infraList.map((i) => ({ value: i.id, label: `${i.name} (${i.gpu_type} ×${i.gpu_count_per_node})` }))} />
          </Field>
          <Field label={t('scenarioCreate.policyLabel')}>
            <Select value={form.policy_profile_id} onChange={(v) => set('policy_profile_id', v)} placeholder={t('common.select')}
              options={policies.map((p) => ({ value: p.id, label: `${p.name} (replica ${p.replica_min}~${p.replica_max}, batch ${p.batch_size})` }))} />
          </Field>
        </Section>

        <Section title={t('scenarioCreate.objective')}>
          <div className="grid grid-cols-2 gap-3">
            {OBJECTIVE_VALUES.map((o) => (
              <button key={o} type="button" onClick={() => set('objective', o)}
                className={`w-full text-sm px-4 py-2.5 rounded-lg border font-medium transition-colors ${
                  form.objective === o ? 'bg-blue-600 border-blue-600 text-white' : 'border-gray-300 text-gray-700 hover:border-blue-400'
                }`}>
                {t(`scenarioCreate.objectives.${o}`)}
              </button>
            ))}
          </div>
        </Section>

        <Section title={t('scenarioCreate.constraints')}>
          <div className="grid grid-cols-2 gap-4">
            <Field label={t('scenarioCreate.slaLabel')}>
              <input type="number" value={form.sla_target_p95_ms} onChange={(e) => set('sla_target_p95_ms', e.target.value)} className="input" placeholder={t('scenarioCreate.slaPlaceholder')} min="1" />
            </Field>
            <Field label={`${t('scenarioCreate.costLabel')} (${symbol})`}>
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
          <button type="submit" disabled={submitting}
            className="bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white font-medium px-6 py-2 rounded-lg transition-colors">
            {submitting ? t('scenarioEdit.submitting') : t('scenarioEdit.submit')}
          </button>
          <button type="button" onClick={() => navigate(`/scenarios/${id}`)}
            className="text-gray-600 hover:text-gray-900 font-medium px-4 py-2 rounded-lg border border-gray-300 hover:border-gray-400 transition-colors">
            {t('common.cancel')}
          </button>
        </div>
      </form>
    </div>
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

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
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
