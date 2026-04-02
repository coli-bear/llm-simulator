import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { profilesApi } from '@/api/profiles'
import type { WorkloadProfile, ModelProfile, InfraProfile, PolicyProfile } from '@/types/profiles'
import { formatCost, currencySymbol } from '@/utils/formatCost'

type Tab = 'workload' | 'model' | 'infra' | 'policy'

export default function ProfilesPage() {
  const { t } = useTranslation()
  const [tab, setTab] = useState<Tab>('workload')

  return (
    <div>
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-gray-900">{t('profiles.title')}</h1>
        <p className="text-sm text-gray-500 mt-0.5">{t('profiles.subtitle')}</p>
      </div>

      {/* 탭 */}
      <div className="flex border-b border-gray-200 mb-6">
        {(['workload', 'model', 'infra', 'policy'] as Tab[]).map((tabKey) => (
          <button
            key={tabKey}
            onClick={() => setTab(tabKey)}
            className={`px-5 py-2.5 text-sm font-medium border-b-2 transition-colors ${
              tab === tabKey
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-800'
            }`}
          >
            {t(`profiles.tabs.${tabKey}`)}
          </button>
        ))}
      </div>

      {tab === 'workload' && <WorkloadTab />}
      {tab === 'model'    && <ModelTab />}
      {tab === 'infra'    && <InfraTab />}
      {tab === 'policy'   && <PolicyTab />}
    </div>
  )
}

// ── 공통 컴포넌트 ─────────────────────────────────────────────────────────────

function Tooltip({ text }: { text: string }) {
  return (
    <span className="relative group inline-flex items-center ml-1.5 align-middle">
      <span className="inline-flex items-center justify-center w-4 h-4 rounded-full bg-gray-100 hover:bg-gray-200 text-gray-400 text-xs cursor-help select-none leading-none transition-colors">
        ?
      </span>
      <span className="absolute left-5 top-0 z-50 hidden group-hover:block w-64 bg-gray-900 text-white text-xs rounded-lg px-3 py-2.5 leading-relaxed shadow-xl pointer-events-none whitespace-normal">
        {text}
      </span>
    </span>
  )
}

function Field({ label, children, hint, tip }: { label: string; children: React.ReactNode; hint?: string; tip?: string }) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-1">
        {label}
        {tip && <Tooltip text={tip} />}
      </label>
      {children}
      {hint && <p className="text-xs text-gray-400 mt-0.5">{hint}</p>}
    </div>
  )
}

function Sel({ value, onChange, options }: {
  value: string
  onChange: (v: string) => void
  options: string[]
}) {
  return (
    <select value={value} onChange={e => onChange(e.target.value)} className="input">
      {options.map(o => <option key={o} value={o}>{o}</option>)}
    </select>
  )
}

function Inp({ value, onChange, type = 'text', placeholder, min, max, step }: {
  value: string
  onChange: (v: string) => void
  type?: string
  placeholder?: string
  min?: string
  max?: string
  step?: string
}) {
  return (
    <input
      type={type}
      value={value}
      onChange={e => onChange(e.target.value)}
      placeholder={placeholder}
      min={min}
      max={max}
      step={step}
      className="input"
    />
  )
}

function FormActions({ onCancel, submitting }: { onCancel: () => void; submitting: boolean }) {
  const { t } = useTranslation()
  return (
    <div className="flex gap-2 pt-1">
      <button
        type="submit"
        disabled={submitting}
        className="bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
      >
        {submitting ? t('common.saving') : t('common.save')}
      </button>
      <button
        type="button"
        onClick={onCancel}
        className="text-sm text-gray-600 hover:text-gray-900 px-4 py-2 rounded-lg border border-gray-300 hover:border-gray-400 transition-colors"
      >
        {t('common.cancel')}
      </button>
    </div>
  )
}

/** 상세 패널에서 한 행을 표시하는 컴포넌트 */
function DetailRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex justify-between items-baseline py-2 border-b border-gray-100 last:border-0">
      <span className="text-xs text-gray-500 shrink-0 w-36">{label}</span>
      <span className="text-sm text-gray-900 text-right break-all">{value ?? <span className="text-gray-300">—</span>}</span>
    </div>
  )
}

function ProfileList<T extends { id: string; name: string; created_at: string }>({
  items,
  selectedId,
  onSelect,
  onEdit,
  onDelete,
  onClone,
  renderMeta,
}: {
  items: T[]
  selectedId: string | null
  onSelect: (item: T) => void
  onEdit: (item: T) => void
  onDelete: (id: string) => void
  onClone: (id: string) => void
  renderMeta: (item: T) => React.ReactNode
}) {
  const { t } = useTranslation()
  if (items.length === 0) return (
    <p className="text-sm text-gray-400 py-4">{t('profiles.empty')}</p>
  )
  return (
    <ul className="space-y-2">
      {items.map(item => (
        <li
          key={item.id}
          onClick={() => onSelect(item)}
          className={`flex items-center justify-between rounded-lg px-4 py-3 border cursor-pointer transition-colors ${
            selectedId === item.id
              ? 'bg-blue-50 border-blue-300'
              : 'bg-gray-50 border-gray-200 hover:bg-gray-100'
          }`}
        >
          <div className="min-w-0">
            <p className="text-sm font-medium text-gray-900">{item.name}</p>
            <p className="text-xs text-gray-500 mt-0.5 truncate">{renderMeta(item)}</p>
          </div>
          <div className="flex gap-2 ml-4 shrink-0">
            <button
              onClick={e => { e.stopPropagation(); onEdit(item) }}
              className="text-xs text-gray-300 hover:text-green-600 transition-colors"
            >
              {t('common.edit')}
            </button>
            <button
              onClick={e => { e.stopPropagation(); onClone(item.id) }}
              className="text-xs text-gray-300 hover:text-blue-500 transition-colors"
            >
              {t('profiles.clone')}
            </button>
            <button
              onClick={e => { e.stopPropagation(); onDelete(item.id) }}
              className="text-xs text-gray-300 hover:text-red-500 transition-colors"
            >
              {t('common.delete')}
            </button>
          </div>
        </li>
      ))}
    </ul>
  )
}

// ── 워크로드 탭 ───────────────────────────────────────────────────────────────

function WorkloadDetail({ item }: { item: WorkloadProfile }) {
  const { t, i18n } = useTranslation()
  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'
  return (
    <div>
      <DetailRow label={t('profiles.workload.name')} value={item.name} />
      <DetailRow label={t('profiles.workload.type')} value={item.workload_type} />
      <DetailRow label={t('profiles.workload.requestRate')} value={`${item.request_rate_rps} RPS`} />
      <DetailRow label={t('profiles.workload.burstiness')} value={item.burstiness} />
      <DetailRow label={t('profiles.workload.timeoutMs')} value={`${item.timeout_ms} ms`} />
      {item.input_token_length != null && (
        <DetailRow label={t('profiles.workload.avgInputTokens')} value={item.input_token_length} />
      )}
      {item.output_token_length != null && (
        <DetailRow label={t('profiles.workload.avgOutputTokens')} value={item.output_token_length} />
      )}
      {item.payload_size_kb != null && (
        <DetailRow label="Payload (KB)" value={`${item.payload_size_kb} KB`} />
      )}
      <DetailRow label="Created" value={new Date(item.created_at).toLocaleString(locale)} />
      <DetailRow label="ID" value={<span className="font-mono text-xs text-gray-400">{item.id}</span>} />
    </div>
  )
}

function WorkloadTab() {
  const { t, i18n } = useTranslation()
  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'
  const [items, setItems] = useState<WorkloadProfile[]>([])
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [selected, setSelected] = useState<WorkloadProfile | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [form, setForm] = useState({
    name: '', workload_type: 'LLM_INFERENCE',
    request_rate_rps: '10', burstiness: '1.0',
    input_token_length: '512', output_token_length: '256',
    payload_size_kb: '', timeout_ms: '3000',
  })
  const set = (k: keyof typeof form, v: string) => setForm(p => ({ ...p, [k]: v }))

  const BLANK_FORM = { name: '', workload_type: 'LLM_INFERENCE', request_rate_rps: '10', burstiness: '1.0', input_token_length: '512', output_token_length: '256', payload_size_kb: '', timeout_ms: '3000' }

  useEffect(() => {
    profilesApi.listWorkloads().then(r => setItems(r.data)).catch(() => {})
  }, [])

  const openEdit = (item: WorkloadProfile) => {
    setForm({
      name: item.name,
      workload_type: item.workload_type,
      request_rate_rps: String(item.request_rate_rps),
      burstiness: String(item.burstiness),
      input_token_length: String(item.input_token_length ?? ''),
      output_token_length: String(item.output_token_length ?? ''),
      payload_size_kb: item.payload_size_kb != null ? String(item.payload_size_kb) : '',
      timeout_ms: String(item.timeout_ms),
    })
    setEditingId(item.id)
    setShowForm(true)
    setError(null)
  }

  const closeForm = () => { setShowForm(false); setEditingId(null); setForm(BLANK_FORM); setError(null) }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true); setError(null)
    const body = {
      name: form.name,
      workload_type: form.workload_type as WorkloadProfile['workload_type'],
      request_rate_rps: Number(form.request_rate_rps),
      burstiness: Number(form.burstiness),
      input_token_length: form.workload_type === 'LLM_INFERENCE' ? Number(form.input_token_length) : undefined,
      output_token_length: form.workload_type === 'LLM_INFERENCE' ? Number(form.output_token_length) : undefined,
      payload_size_kb: form.payload_size_kb ? Number(form.payload_size_kb) : null,
      timeout_ms: Number(form.timeout_ms),
      request_mix: null,
    } as any
    try {
      if (editingId) {
        const updated = await profilesApi.updateWorkload(editingId, body)
        setItems(p => p.map(i => i.id === editingId ? updated : i))
        if (selected?.id === editingId) setSelected(updated)
      } else {
        const created = await profilesApi.createWorkload(body)
        setItems(p => [created, ...p])
      }
      closeForm()
    } catch (err) { setError((err as Error).message) }
    finally { setSubmitting(false) }
  }

  const handleDelete = async (id: string) => {
    if (!confirm(t('profiles.deleteConfirm'))) return
    try {
      await fetch(`/api/v1/profiles/workloads/${id}`, { method: 'DELETE' })
      setItems(p => p.filter(i => i.id !== id))
      if (selected?.id === id) setSelected(null)
    } catch {}
  }

  const handleClone = async (id: string) => {
    try {
      const cloned = await profilesApi.cloneWorkload(id)
      setItems(p => [cloned, ...p])
    } catch (err) { alert((err as Error).message) }
  }

  return (
    <div className="flex gap-6 items-start">
      <div className="w-full max-w-2xl">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-base font-semibold text-gray-800">{t('profiles.tabs.workload')}</h2>
          {!showForm && (
            <button onClick={() => { setEditingId(null); setForm(BLANK_FORM); setShowForm(true) }} className="text-sm text-blue-600 hover:text-blue-800 font-medium">
              {t('profiles.add.workload')}
            </button>
          )}
        </div>

        {showForm && (
          <form onSubmit={handleSubmit} className="bg-white border border-blue-100 rounded-xl p-5 shadow-sm mb-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 mb-1">{editingId ? t('common.edit') : t('profiles.add.workload')}</h3>
            {error && <p className="text-xs text-red-600 bg-red-50 rounded p-2">{error}</p>}
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <Field label={`${t('profiles.workload.name')} *`}>
                  <Inp value={form.name} onChange={v => set('name', v)} placeholder="e.g. LLM General Traffic" />
                </Field>
              </div>
              <Field label={`${t('profiles.workload.type')} *`}>
                <Sel value={form.workload_type} onChange={v => set('workload_type', v)} options={['LLM_INFERENCE','IMAGE_INFERENCE','EMBEDDING','CUSTOM']} />
              </Field>
              <Field label={`${t('profiles.workload.requestRate')} *`}>
                <Inp type="number" value={form.request_rate_rps} onChange={v => set('request_rate_rps', v)} min="0.1" step="0.1" />
              </Field>
              <Field label={t('profiles.workload.burstiness')} hint="≥ 1.0">
                <Inp type="number" value={form.burstiness} onChange={v => set('burstiness', v)} min="1.0" step="0.1" />
              </Field>
              <Field label={t('profiles.workload.timeoutMs')}>
                <Inp type="number" value={form.timeout_ms} onChange={v => set('timeout_ms', v)} min="1" />
              </Field>
              {form.workload_type === 'LLM_INFERENCE' && <>
                <Field label={t('profiles.workload.avgInputTokens')}>
                  <Inp type="number" value={form.input_token_length} onChange={v => set('input_token_length', v)} min="1" />
                </Field>
                <Field label={t('profiles.workload.avgOutputTokens')}>
                  <Inp type="number" value={form.output_token_length} onChange={v => set('output_token_length', v)} min="1" />
                </Field>
              </>}
              <Field label="Payload (KB)">
                <Inp type="number" value={form.payload_size_kb} onChange={v => set('payload_size_kb', v)} min="0.1" step="0.1" placeholder={t('common.optional')} />
              </Field>
            </div>
            <FormActions onCancel={closeForm} submitting={submitting} />
          </form>
        )}

        <ProfileList
          items={items}
          selectedId={selected?.id ?? null}
          onSelect={item => setSelected(prev => prev?.id === item.id ? null : item)}
          onEdit={openEdit}
          onDelete={handleDelete}
          onClone={handleClone}
          renderMeta={i => `${i.workload_type} · ${i.request_rate_rps} RPS · timeout ${i.timeout_ms}ms`}
        />
      </div>

      {selected && (
        <DetailPanel title={selected.name} onClose={() => setSelected(null)}>
          <WorkloadDetail item={selected} />
        </DetailPanel>
      )}
    </div>
  )
}

// ── 모델 탭 ───────────────────────────────────────────────────────────────────

function ModelDetail({ item }: { item: ModelProfile }) {
  const { t, i18n } = useTranslation()
  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'
  return (
    <div>
      <DetailRow label={t('profiles.model.name')} value={item.name} />
      <DetailRow label={t('profiles.model.family')} value={item.model_family} />
      <DetailRow label={t('profiles.model.sizeB')} value={`${item.model_size_b}B`} />
      <DetailRow label={t('profiles.model.precision')} value={item.precision} />
      <DetailRow label={t('profiles.model.memoryGb')} value={`${item.memory_footprint_gb} GB`} />
      <DetailRow label="Compute Intensity" value={item.compute_intensity} />
      <DetailRow label="Runtime Engine" value={item.runtime_engine} />
      <DetailRow label="Dynamic Batching" value={item.supports_dynamic_batching ? '✓' : '✗'} />
      <DetailRow label="Created" value={new Date(item.created_at).toLocaleString(locale)} />
      <DetailRow label="ID" value={<span className="font-mono text-xs text-gray-400">{item.id}</span>} />
    </div>
  )
}

function ModelTab() {
  const { t, i18n } = useTranslation()
  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'
  const [items, setItems] = useState<ModelProfile[]>([])
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [selected, setSelected] = useState<ModelProfile | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const BLANK_FORM = { name: '', model_family: '', model_size_b: '7', precision: 'FP16', memory_footprint_gb: '14', compute_intensity: 'HIGH', runtime_engine: 'VLLM', supports_dynamic_batching: false }
  const [form, setForm] = useState({ ...BLANK_FORM })
  const set = (k: keyof typeof form, v: string | boolean) => setForm(p => ({ ...p, [k]: v }))

  useEffect(() => {
    profilesApi.listModels().then(r => setItems(r.data)).catch(() => {})
  }, [])

  const openEdit = (item: ModelProfile) => {
    setForm({
      name: item.name,
      model_family: item.model_family,
      model_size_b: String(item.model_size_b),
      precision: item.precision,
      memory_footprint_gb: String(item.memory_footprint_gb),
      compute_intensity: item.compute_intensity,
      runtime_engine: item.runtime_engine,
      supports_dynamic_batching: item.supports_dynamic_batching,
    })
    setEditingId(item.id)
    setShowForm(true)
    setError(null)
  }

  const closeForm = () => { setShowForm(false); setEditingId(null); setForm({ ...BLANK_FORM }); setError(null) }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true); setError(null)
    const body = {
      name: form.name,
      model_family: form.model_family,
      model_size_b: Number(form.model_size_b),
      precision: form.precision as ModelProfile['precision'],
      memory_footprint_gb: Number(form.memory_footprint_gb),
      compute_intensity: form.compute_intensity as ModelProfile['compute_intensity'],
      runtime_engine: form.runtime_engine as ModelProfile['runtime_engine'],
      supports_dynamic_batching: form.supports_dynamic_batching,
    } as any
    try {
      if (editingId) {
        const updated = await profilesApi.updateModel(editingId, body)
        setItems(p => p.map(i => i.id === editingId ? updated : i))
        if (selected?.id === editingId) setSelected(updated)
      } else {
        const created = await profilesApi.createModel(body)
        setItems(p => [created, ...p])
      }
      closeForm()
    } catch (err) { setError((err as Error).message) }
    finally { setSubmitting(false) }
  }

  const handleDelete = async (id: string) => {
    if (!confirm(t('profiles.deleteConfirm'))) return
    try {
      await fetch(`/api/v1/profiles/models/${id}`, { method: 'DELETE' })
      setItems(p => p.filter(i => i.id !== id))
      if (selected?.id === id) setSelected(null)
    } catch {}
  }

  const handleClone = async (id: string) => {
    try {
      const cloned = await profilesApi.cloneModel(id)
      setItems(p => [cloned, ...p])
    } catch (err) { alert((err as Error).message) }
  }

  return (
    <div className="flex gap-6 items-start">
      <div className="w-full max-w-2xl">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-base font-semibold text-gray-800">{t('profiles.tabs.model')}</h2>
          {!showForm && (
            <button onClick={() => { setEditingId(null); setForm({ ...BLANK_FORM }); setShowForm(true) }} className="text-sm text-blue-600 hover:text-blue-800 font-medium">{t('profiles.add.model')}</button>
          )}
        </div>

        {showForm && (
          <form onSubmit={handleSubmit} className="bg-white border border-blue-100 rounded-xl p-5 shadow-sm mb-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 mb-1">{editingId ? t('common.edit') : t('profiles.add.model')}</h3>
            {error && <p className="text-xs text-red-600 bg-red-50 rounded p-2">{error}</p>}
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <Field label={`${t('profiles.model.name')} *`}>
                  <Inp value={form.name} onChange={v => set('name', v)} placeholder="e.g. LLaMA-2 7B FP16" />
                </Field>
              </div>
              <Field label={`${t('profiles.model.family')} *`} hint={i18n.language === 'ko' ? '벤치마크 데이터와 반드시 일치해야 함' : 'Must match benchmark model_family'}>
                <Inp value={form.model_family} onChange={v => set('model_family', v)} placeholder="e.g. llama-2-7b" />
              </Field>
              <Field label={t('profiles.model.sizeB')}>
                <Inp type="number" value={form.model_size_b} onChange={v => set('model_size_b', v)} min="0.1" step="0.1" />
              </Field>
              <Field label={t('profiles.model.precision')}>
                <Sel value={form.precision} onChange={v => set('precision', v)} options={['FP32','FP16','BF16','INT8','INT4']} />
              </Field>
              <Field label={`${t('profiles.model.memoryGb')} *`} hint={i18n.language === 'ko' ? '모델 로드 시 GPU VRAM 사용량' : 'GPU VRAM usage when model is loaded'}>
                <Inp type="number" value={form.memory_footprint_gb} onChange={v => set('memory_footprint_gb', v)} min="0.1" step="0.1" />
              </Field>
              <Field label="Compute Intensity">
                <Sel value={form.compute_intensity} onChange={v => set('compute_intensity', v)} options={['LOW','MEDIUM','HIGH']} />
              </Field>
              <Field label="Runtime Engine">
                <Sel value={form.runtime_engine} onChange={v => set('runtime_engine', v)} options={['TRITON','VLLM','TGI','CUSTOM']} />
              </Field>
              <div className="col-span-2 flex items-center gap-2 mt-1">
                <input type="checkbox" id="dyn_batch" checked={form.supports_dynamic_batching as boolean} onChange={e => set('supports_dynamic_batching', e.target.checked)} className="w-4 h-4 text-blue-600" />
                <label htmlFor="dyn_batch" className="text-sm text-gray-700 flex items-center">
                  Dynamic Batching
                </label>
              </div>
            </div>
            <FormActions onCancel={closeForm} submitting={submitting} />
          </form>
        )}

        <ProfileList
          items={items}
          selectedId={selected?.id ?? null}
          onSelect={item => setSelected(prev => prev?.id === item.id ? null : item)}
          onEdit={openEdit}
          onDelete={handleDelete}
          onClone={handleClone}
          renderMeta={i => `${i.model_family} · ${i.model_size_b}B · ${i.precision} · ${i.memory_footprint_gb}GB`}
        />
      </div>

      {selected && (
        <DetailPanel title={selected.name} onClose={() => setSelected(null)}>
          <ModelDetail item={selected} />
        </DetailPanel>
      )}
    </div>
  )
}

// GPU 타입별 유효 MIG 프로파일
const MIG_PROFILES: Record<string, string[]> = {
  A100_40G: ['1g.5gb', '2g.10gb', '3g.20gb'],
  A100_80G: ['1g.10gb', '2g.20gb', '3g.40gb', '4g.40gb', '7g.80gb'],
  H100:     ['1g.10gb', '2g.20gb', '3g.40gb', '4g.40gb', '7g.80gb'],
  V100:     [],
}

// ── 인프라 탭 ─────────────────────────────────────────────────────────────────

function InfraDetail({ item }: { item: InfraProfile }) {
  const { t, i18n } = useTranslation()
  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'
  return (
    <div>
      <DetailRow label={t('profiles.infra.name')} value={item.name} />
      <DetailRow label={t('profiles.infra.gpuType')} value={item.gpu_type} />
      <DetailRow label={t('profiles.infra.gpuCount')} value={item.gpu_count_per_node} />
      <DetailRow label="CPU Cores / Node" value={item.cpu_cores_per_node} />
      <DetailRow label="Memory / Node" value={`${item.memory_gb_per_node} GB`} />
      <DetailRow label={t('profiles.infra.nodeCount')} value={item.node_count} />
      <DetailRow label={t('profiles.infra.costPerHour')} value={formatCost(item.cost_per_hour, (item.currency as 'USD' | 'KRW') ?? 'USD', '')} />
      <DetailRow label="MIG" value={item.mig_enabled ? '✓' : '✗'} />
      {item.mig_enabled && item.mig_profile && (
        <DetailRow label="MIG Profile" value={item.mig_profile} />
      )}
      <DetailRow label="Created" value={new Date(item.created_at).toLocaleString(locale)} />
      <DetailRow label="ID" value={<span className="font-mono text-xs text-gray-400">{item.id}</span>} />
    </div>
  )
}

function InfraTab() {
  const { t, i18n } = useTranslation()
  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'
  const [items, setItems] = useState<InfraProfile[]>([])
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [selected, setSelected] = useState<InfraProfile | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const BLANK_FORM = { name: '', gpu_type: 'A100_40G', gpu_count_per_node: '1', cpu_cores_per_node: '32', memory_gb_per_node: '128', node_count: '1', cost_per_hour: '3.5', mig_enabled: false, mig_profile: '', currency: 'USD' as 'USD' | 'KRW' }
  const [form, setForm] = useState({ ...BLANK_FORM })
  const set = (k: keyof typeof form, v: string | boolean) => setForm(p => ({ ...p, [k]: v }))

  const validMigProfiles = MIG_PROFILES[form.gpu_type] ?? []

  const handleGpuTypeChange = (v: string) => {
    setForm(p => ({ ...p, gpu_type: v, mig_enabled: false, mig_profile: '' }))
  }

  useEffect(() => {
    profilesApi.listInfra().then(r => setItems(r.data)).catch(() => {})
  }, [])

  const openEdit = (item: InfraProfile) => {
    setForm({
      name: item.name,
      gpu_type: item.gpu_type,
      gpu_count_per_node: String(item.gpu_count_per_node),
      cpu_cores_per_node: String(item.cpu_cores_per_node),
      memory_gb_per_node: String(item.memory_gb_per_node),
      node_count: String(item.node_count),
      cost_per_hour: String(item.cost_per_hour),
      mig_enabled: item.mig_enabled,
      mig_profile: item.mig_profile ?? '',
      currency: (item.currency as 'USD' | 'KRW') ?? 'USD',
    })
    setEditingId(item.id)
    setShowForm(true)
    setError(null)
  }

  const closeForm = () => { setShowForm(false); setEditingId(null); setForm({ ...BLANK_FORM }); setError(null) }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true); setError(null)
    const body = {
      name: form.name,
      gpu_type: form.gpu_type as InfraProfile['gpu_type'],
      gpu_count_per_node: Number(form.gpu_count_per_node),
      mig_enabled: form.mig_enabled,
      mig_profile: form.mig_enabled ? form.mig_profile : null,
      cpu_cores_per_node: Number(form.cpu_cores_per_node),
      memory_gb_per_node: Number(form.memory_gb_per_node),
      node_count: Number(form.node_count),
      cost_per_hour: Number(form.cost_per_hour),
      currency: form.currency,
    } as any
    try {
      if (editingId) {
        const updated = await profilesApi.updateInfra(editingId, body)
        setItems(p => p.map(i => i.id === editingId ? updated : i))
        if (selected?.id === editingId) setSelected(updated)
      } else {
        const created = await profilesApi.createInfra(body)
        setItems(p => [created, ...p])
      }
      closeForm()
    } catch (err) { setError((err as Error).message) }
    finally { setSubmitting(false) }
  }

  const handleDelete = async (id: string) => {
    if (!confirm(t('profiles.deleteConfirm'))) return
    try {
      await fetch(`/api/v1/profiles/infra/${id}`, { method: 'DELETE' })
      setItems(p => p.filter(i => i.id !== id))
      if (selected?.id === id) setSelected(null)
    } catch {}
  }

  const handleClone = async (id: string) => {
    try {
      const cloned = await profilesApi.cloneInfra(id)
      setItems(p => [cloned, ...p])
    } catch (err) { alert((err as Error).message) }
  }

  return (
    <div className="flex gap-6 items-start">
      <div className="w-full max-w-2xl">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-base font-semibold text-gray-800">{t('profiles.tabs.infra')}</h2>
          {!showForm && (
            <button onClick={() => { setEditingId(null); setForm({ ...BLANK_FORM }); setShowForm(true) }} className="text-sm text-blue-600 hover:text-blue-800 font-medium">{t('profiles.add.infra')}</button>
          )}
        </div>

        {showForm && (
          <form onSubmit={handleSubmit} className="bg-white border border-blue-100 rounded-xl p-5 shadow-sm mb-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 mb-1">{editingId ? t('common.edit') : t('profiles.add.infra')}</h3>
            {error && <p className="text-xs text-red-600 bg-red-50 rounded p-2">{error}</p>}
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <Field label={`${t('profiles.infra.name')} *`}>
                  <Inp value={form.name} onChange={v => set('name', v)} placeholder="e.g. A100 40G × 2" />
                </Field>
              </div>
              <Field label="GPU 타입" tip="서버에 꽂힌 GPU 모델. A100_80G: 최신 데이터센터 GPU, VRAM 80GB (대형 LLM에 적합) / A100_40G: VRAM 40GB / H100: 차세대 GPU / V100: 구세대 (MIG 미지원)">
                <Sel value={form.gpu_type} onChange={handleGpuTypeChange} options={['A100_40G','A100_80G','H100','V100']} />
              </Field>
              <Field label="GPU 수 / 노드" tip="서버 한 대에 꽂힌 GPU 개수. 예: 4이면 서버 한 대에 GPU 4장. 총 가용 VRAM = GPU 수 × GPU VRAM. 큰 모델일수록 더 많은 GPU가 필요합니다.">
                <Inp type="number" value={form.gpu_count_per_node} onChange={v => set('gpu_count_per_node', v)} min="1" />
              </Field>
              <Field label="CPU 코어 / 노드" tip="서버 한 대의 CPU 코어 수. GPU가 병목일 때는 크게 중요하지 않지만, 전처리·후처리 작업이 많으면 부족할 수 있습니다.">
                <Inp type="number" value={form.cpu_cores_per_node} onChange={v => set('cpu_cores_per_node', v)} min="1" />
              </Field>
              <Field label="Memory GB / Node">
                <Inp type="number" value={form.memory_gb_per_node} onChange={v => set('memory_gb_per_node', v)} min="1" />
              </Field>
              <Field label={t('profiles.infra.nodeCount')}>
                <Inp type="number" value={form.node_count} onChange={v => set('node_count', v)} min="1" />
              </Field>
              <Field label="시간당 비용" tip="이 인프라 구성을 1시간 운영하는 비용. 클라우드 인스턴스 가격표를 참고하세요. 예: AWS p4d.24xlarge(A100 × 8) ≈ $32/hr. 시뮬레이션 비용 추천에 사용됩니다.">
                <div className="flex items-center gap-2">
                  <Inp
                    type="number"
                    value={form.cost_per_hour}
                    onChange={v => set('cost_per_hour', v)}
                    min="0"
                    step="0.01"
                  />
                  <div className="flex rounded-lg border border-gray-200 overflow-hidden shrink-0">
                    {(['USD', 'KRW'] as const).map((c) => (
                      <button
                        key={c}
                        type="button"
                        onClick={() => set('currency', c)}
                        className={`px-2.5 py-1.5 text-xs font-semibold transition-colors ${
                          form.currency === c
                            ? 'bg-blue-600 text-white'
                            : 'bg-white text-gray-500 hover:bg-gray-50'
                        }`}
                      >
                        {c === 'USD' ? '$' : '₩'}
                      </button>
                    ))}
                  </div>
                </div>
              </Field>
            </div>

            {/* MIG 설정 */}
            <div className="border-t border-gray-100 pt-3">
              <div className="flex items-center gap-2 mb-2">
                <input
                  type="checkbox"
                  id="mig_enabled"
                  checked={form.mig_enabled}
                  disabled={validMigProfiles.length === 0}
                  onChange={e => set('mig_enabled', e.target.checked)}
                  className="w-4 h-4 accent-blue-600"
                />
                <label htmlFor="mig_enabled" className="text-sm text-gray-700 cursor-pointer flex items-center">
                  MIG (Multi-Instance GPU)
                  {validMigProfiles.length === 0 && (
                    <span className="ml-2 text-xs text-gray-400">({form.gpu_type} {i18n.language === 'ko' ? 'MIG 미지원' : 'not supported'})</span>
                  )}
                </label>
              </div>
              {form.mig_enabled && validMigProfiles.length > 0 && (
                <Field
                  label="MIG Profile *"
                >
                  <Sel
                    value={form.mig_profile}
                    onChange={v => set('mig_profile', v)}
                    options={validMigProfiles}
                  />
                  <p className="text-xs text-gray-400 mt-0.5">
                    {i18n.language === 'ko' ? '선택한 프로파일의 메모리가 replica당 할당됩니다' : 'Selected profile memory is allocated per replica'}
                  </p>
                </Field>
              )}
            </div>

            <FormActions onCancel={closeForm} submitting={submitting} />
          </form>
        )}

        <ProfileList
          items={items}
          selectedId={selected?.id ?? null}
          onSelect={item => setSelected(prev => prev?.id === item.id ? null : item)}
          onEdit={openEdit}
          onDelete={handleDelete}
          onClone={handleClone}
          renderMeta={i => {
            const base = `${i.gpu_type} ×${i.gpu_count_per_node} · ${i.node_count} node(s) · ${formatCost(i.cost_per_hour, (i.currency as 'USD' | 'KRW') ?? 'USD')}`
            return i.mig_enabled && i.mig_profile ? `${base} · MIG ${i.mig_profile}` : base
          }}
        />
      </div>

      {selected && (
        <DetailPanel title={selected.name} onClose={() => setSelected(null)}>
          <InfraDetail item={selected} />
        </DetailPanel>
      )}
    </div>
  )
}

// ── 정책 탭 ───────────────────────────────────────────────────────────────────

function PolicyDetail({ item }: { item: PolicyProfile }) {
  const { t, i18n } = useTranslation()
  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'
  return (
    <div>
      <DetailRow label={t('profiles.policy.name')} value={item.name} />
      <DetailRow label={t('profiles.policy.replicaMin')} value={item.replica_min} />
      <DetailRow label={t('profiles.policy.replicaMax')} value={item.replica_max} />
      <DetailRow label={t('profiles.policy.hpaMetric')} value={item.hpa_metric} />
      <DetailRow label={t('profiles.policy.hpaThreshold')} value={`${item.hpa_threshold}%`} />
      <DetailRow label={t('profiles.policy.batchSize')} value={item.batch_size} />
      <DetailRow label={t('profiles.policy.concurrency')} value={item.concurrency_per_replica} />
      <DetailRow label="Scale Up Cooldown" value={`${item.scale_up_cooldown_sec}s`} />
      <DetailRow label="Scale Down Cooldown" value={`${item.scale_down_cooldown_sec}s`} />
      <DetailRow label="Routing Policy" value={item.routing_policy} />
      <DetailRow label="Created" value={new Date(item.created_at).toLocaleString(locale)} />
      <DetailRow label="ID" value={<span className="font-mono text-xs text-gray-400">{item.id}</span>} />
    </div>
  )
}

function PolicyTab() {
  const { t, i18n } = useTranslation()
  const locale = i18n.language === 'ko' ? 'ko-KR' : 'en-US'
  const [items, setItems] = useState<PolicyProfile[]>([])
  const [showForm, setShowForm] = useState(false)
  const [editingId, setEditingId] = useState<string | null>(null)
  const [selected, setSelected] = useState<PolicyProfile | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const BLANK_FORM = { name: '', replica_min: '1', replica_max: '8', hpa_metric: 'GPU_UTIL', hpa_threshold: '75', scale_up_cooldown_sec: '60', scale_down_cooldown_sec: '300', batch_size: '8', concurrency_per_replica: '1', routing_policy: 'ROUND_ROBIN' }
  const [form, setForm] = useState({ ...BLANK_FORM })
  const set = (k: keyof typeof form, v: string) => setForm(p => ({ ...p, [k]: v }))

  useEffect(() => {
    profilesApi.listPolicies().then(r => setItems(r.data)).catch(() => {})
  }, [])

  const openEdit = (item: PolicyProfile) => {
    setForm({
      name: item.name,
      replica_min: String(item.replica_min),
      replica_max: String(item.replica_max),
      hpa_metric: item.hpa_metric,
      hpa_threshold: String(item.hpa_threshold),
      scale_up_cooldown_sec: String(item.scale_up_cooldown_sec),
      scale_down_cooldown_sec: String(item.scale_down_cooldown_sec),
      batch_size: String(item.batch_size),
      concurrency_per_replica: String(item.concurrency_per_replica),
      routing_policy: item.routing_policy,
    })
    setEditingId(item.id)
    setShowForm(true)
    setError(null)
  }

  const closeForm = () => { setShowForm(false); setEditingId(null); setForm({ ...BLANK_FORM }); setError(null) }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true); setError(null)
    const body = {
      name: form.name,
      replica_min: Number(form.replica_min),
      replica_max: Number(form.replica_max),
      hpa_metric: form.hpa_metric as PolicyProfile['hpa_metric'],
      hpa_threshold: Number(form.hpa_threshold),
      scale_up_cooldown_sec: Number(form.scale_up_cooldown_sec),
      scale_down_cooldown_sec: Number(form.scale_down_cooldown_sec),
      batch_size: Number(form.batch_size),
      concurrency_per_replica: Number(form.concurrency_per_replica),
      routing_policy: form.routing_policy as PolicyProfile['routing_policy'],
    } as any
    try {
      if (editingId) {
        const updated = await profilesApi.updatePolicy(editingId, body)
        setItems(p => p.map(i => i.id === editingId ? updated : i))
        if (selected?.id === editingId) setSelected(updated)
      } else {
        const created = await profilesApi.createPolicy(body)
        setItems(p => [created, ...p])
      }
      closeForm()
    } catch (err) { setError((err as Error).message) }
    finally { setSubmitting(false) }
  }

  const handleDelete = async (id: string) => {
    if (!confirm(t('profiles.deleteConfirm'))) return
    try {
      await fetch(`/api/v1/profiles/policies/${id}`, { method: 'DELETE' })
      setItems(p => p.filter(i => i.id !== id))
      if (selected?.id === id) setSelected(null)
    } catch {}
  }

  const handleClone = async (id: string) => {
    try {
      const cloned = await profilesApi.clonePolicy(id)
      setItems(p => [cloned, ...p])
    } catch (err) { alert((err as Error).message) }
  }

  return (
    <div className="flex gap-6 items-start">
      <div className="w-full max-w-2xl">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-base font-semibold text-gray-800">{t('profiles.tabs.policy')}</h2>
          {!showForm && (
            <button onClick={() => { setEditingId(null); setForm({ ...BLANK_FORM }); setShowForm(true) }} className="text-sm text-blue-600 hover:text-blue-800 font-medium">{t('profiles.add.policy')}</button>
          )}
        </div>

        {showForm && (
          <form onSubmit={handleSubmit} className="bg-white border border-blue-100 rounded-xl p-5 shadow-sm mb-4 space-y-3">
            <h3 className="text-sm font-semibold text-gray-700 mb-1">{editingId ? t('common.edit') : t('profiles.add.policy')}</h3>
            {error && <p className="text-xs text-red-600 bg-red-50 rounded p-2">{error}</p>}
            <div className="grid grid-cols-2 gap-3">
              <div className="col-span-2">
                <Field label={`${t('profiles.policy.name')} *`} tip="이 오토스케일링·배포 정책을 구분할 이름. 예: 'HPA 기본 정책', '고가용성 정책'">
                  <Inp value={form.name} onChange={v => set('name', v)} placeholder="예: HPA 기본 정책" />
                </Field>
              </div>
              <Field label="Min Replica" tip="항상 켜두는 최소 서버(replica) 수. 요청이 없어도 이 수만큼은 항상 실행됩니다. 0으로 설정하면 트래픽이 없을 때 서버를 끄지만, 첫 요청에 지연(cold start)이 발생합니다.">
                <Inp type="number" value={form.replica_min} onChange={v => set('replica_min', v)} min="1" />
              </Field>
              <Field label="Max Replica" tip="오토스케일링으로 늘릴 수 있는 최대 서버 수. 트래픽이 아무리 몰려도 이 수 이상으로는 늘어나지 않습니다. 비용 상한선 역할을 합니다.">
                <Inp type="number" value={form.replica_max} onChange={v => set('replica_max', v)} min="1" />
              </Field>
              <Field label="HPA 지표" tip="오토스케일링 기준 지표. GPU_UTIL: GPU 사용률 기준 (LLM 서빙 권장) / CPU: CPU 사용률 기준 / RPS: 초당 요청 수 기준 / QUEUE_LENGTH: 대기 중인 요청 수 기준">
                <Sel value={form.hpa_metric} onChange={v => set('hpa_metric', v)} options={['CPU','GPU_UTIL','RPS','QUEUE_LENGTH']} />
              </Field>
              <Field label="HPA 임계값 (%)" tip="이 값을 초과하면 서버를 한 대 더 추가합니다. 예: GPU_UTIL + 75% → GPU 사용률이 75%를 넘으면 scale up. 너무 낮으면 서버가 자주 추가(비용 증가), 너무 높으면 지연이 발생합니다.">
                <Inp type="number" value={form.hpa_threshold} onChange={v => set('hpa_threshold', v)} min="1" max="100" />
              </Field>
              <Field label="Batch Size" tip="서버 1대가 한 번에 묶어 처리하는 요청 수. 크면 GPU 효율이 높아지지만 개별 응답이 느려집니다. 작으면 응답이 빠르지만 GPU를 낭비할 수 있습니다. 보통 8~32 사이로 시작하세요.">
                <Inp type="number" value={form.batch_size} onChange={v => set('batch_size', v)} min="1" />
              </Field>
              <Field label="Concurrency / Replica" hint="모델 메모리 × 이 값 = 필요 VRAM" tip="서버 1대가 동시에 처리하는 최대 요청 수. '모델 메모리 × 이 값'만큼의 GPU VRAM이 필요합니다. 예: 14GB 모델 + concurrency 4 = 56GB VRAM 필요. GPU VRAM보다 크게 설정하면 OOM 오류가 납니다.">
                <Inp type="number" value={form.concurrency_per_replica} onChange={v => set('concurrency_per_replica', v)} min="1" />
              </Field>
              <Field label="Scale Up Cooldown (s)" tip="서버를 한 대 추가한 뒤, 다음 추가까지 기다리는 시간(초). 너무 짧으면 트래픽 스파이크마다 과도하게 스케일링합니다. 보통 60~120초를 권장합니다.">
                <Inp type="number" value={form.scale_up_cooldown_sec} onChange={v => set('scale_up_cooldown_sec', v)} min="0" />
              </Field>
              <Field label="Scale Down Cooldown (s)" tip="서버를 한 대 줄인 뒤, 다음 감소까지 기다리는 시간(초). Scale Up보다 길게 설정해 트래픽 재급증 시 서버를 급히 줄였다가 다시 늘리는 상황을 방지합니다. 보통 300초를 권장합니다.">
                <Inp type="number" value={form.scale_down_cooldown_sec} onChange={v => set('scale_down_cooldown_sec', v)} min="0" />
              </Field>
              <div className="col-span-2">
                <Field label={t('profiles.policy.routingPolicy')} tip="여러 서버 중 어디로 요청을 보낼지. ROUND_ROBIN: 순서대로 균등 분배 / LEAST_CONN: 현재 연결이 가장 적은 (가장 한가한) 서버로 / RANDOM: 무작위 분배. 일반적으로 ROUND_ROBIN 또는 LEAST_CONN을 권장합니다.">
                  <Sel value={form.routing_policy} onChange={v => set('routing_policy', v)} options={['ROUND_ROBIN','LEAST_CONN','RANDOM']} />
                </Field>
              </div>
            </div>
            <FormActions onCancel={closeForm} submitting={submitting} />
          </form>
        )}

        <ProfileList
          items={items}
          selectedId={selected?.id ?? null}
          onSelect={item => setSelected(prev => prev?.id === item.id ? null : item)}
          onEdit={openEdit}
          onDelete={handleDelete}
          onClone={handleClone}
          renderMeta={i => `replica ${i.replica_min}~${i.replica_max} · batch ${i.batch_size} · ${i.hpa_metric} > ${i.hpa_threshold}%`}
        />
      </div>

      {selected && (
        <DetailPanel title={selected.name} onClose={() => setSelected(null)}>
          <PolicyDetail item={selected} />
        </DetailPanel>
      )}
    </div>
  )
}

// ── 상세 패널 ─────────────────────────────────────────────────────────────────

function DetailPanel({ title, onClose, children }: {
  title: string
  onClose: () => void
  children: React.ReactNode
}) {
  const { t } = useTranslation()
  return (
    <div className="bg-white border border-gray-200 rounded-xl shadow-sm p-5 self-start sticky top-4">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-sm font-semibold text-gray-800 truncate pr-2">{title}</h3>
        <button
          onClick={onClose}
          className="text-gray-300 hover:text-gray-600 transition-colors text-lg leading-none shrink-0"
          aria-label={t('common.close')}
        >
          ×
        </button>
      </div>
      {children}
    </div>
  )
}
