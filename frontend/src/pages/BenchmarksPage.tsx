import { useEffect, useState, useRef, useMemo } from 'react'
import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'
import { benchmarksApi } from '@/api/benchmarks'
import type { BenchmarkRecord, BenchmarkCreate } from '@/types/benchmark'
import type { GpuType, RuntimeEngine } from '@/types/profiles'
import { parseBenchmarkCsv, downloadCsvTemplate } from '@/utils/parseBenchmarkCsv'
import type { ParseResult } from '@/utils/parseBenchmarkCsv'

const GPU_TYPES: GpuType[] = ['A100_40G', 'A100_80G', 'H100', 'V100']
const RUNTIME_ENGINES: RuntimeEngine[] = ['TRITON', 'VLLM', 'TGI', 'CUSTOM']

const EMPTY_FORM: Omit<BenchmarkCreate, never> = {
  gpu_type: 'A100_40G',
  model_family: '',
  batch_size: 8,
  concurrency: 4,
  measured_latency_p95_ms: 100,
  measured_throughput_rps: 50,
  measured_gpu_util_pct: 70,
  measured_gpu_memory_pct: 50,
  runtime_engine: 'VLLM',
  environment_tag: '',
  mig_profile: null,
}

type SortKey = keyof Pick<
  BenchmarkRecord,
  | 'gpu_type' | 'model_family' | 'batch_size' | 'concurrency'
  | 'measured_latency_p95_ms' | 'measured_throughput_rps'
  | 'measured_gpu_util_pct' | 'measured_gpu_memory_pct'
  | 'runtime_engine' | 'environment_tag'
>
type SortDir = 'asc' | 'desc'

export default function BenchmarksPage() {
  const { t } = useTranslation()
  const [records, setRecords] = useState<BenchmarkRecord[]>([])
  const [total, setTotal] = useState(0)
  const [filterGpu, setFilterGpu] = useState('')
  const [filterFamily, setFilterFamily] = useState('')
  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState<typeof EMPTY_FORM>({ ...EMPTY_FORM })
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [sortKey, setSortKey] = useState<SortKey | null>(null)
  const [sortDir, setSortDir] = useState<SortDir>('asc')
  const [showCsvModal, setShowCsvModal] = useState(false)
  const [csvParsed, setCsvParsed] = useState<ParseResult | null>(null)
  const [csvUploading, setCsvUploading] = useState(false)
  const [csvProgress, setCsvProgress] = useState(0)
  const [csvDone, setCsvDone] = useState<number | null>(null)
  const [csvDragging, setCsvDragging] = useState(false)
  const csvInputRef = useRef<HTMLInputElement>(null)

  const load = (gpu = filterGpu, family = filterFamily) => {
    setLoading(true)
    benchmarksApi
      .list({ gpu_type: gpu || undefined, model_family: family || undefined, size: 100 })
      .then((r) => { setRecords(r.data); setTotal(r.meta.total) })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  const handleFilter = () => load(filterGpu, filterFamily)

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir((d) => d === 'asc' ? 'desc' : 'asc')
    } else {
      setSortKey(key)
      setSortDir('asc')
    }
  }

  const sortedRecords = useMemo(() => {
    if (!sortKey) return records
    return [...records].sort((a, b) => {
      const av = a[sortKey] ?? ''
      const bv = b[sortKey] ?? ''
      const cmp = typeof av === 'number' && typeof bv === 'number'
        ? av - bv
        : String(av).localeCompare(String(bv))
      return sortDir === 'asc' ? cmp : -cmp
    })
  }, [records, sortKey, sortDir])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmitting(true); setError(null)
    try {
      const created = await benchmarksApi.create({ ...form, environment_tag: form.environment_tag || null })
      setRecords((p) => [created, ...p])
      setTotal((p) => p + 1)
      setShowForm(false)
      setForm({ ...EMPTY_FORM })
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm(t('benchmarks.deleteConfirm'))) return
    try {
      await benchmarksApi.delete(id)
      setRecords((p) => p.filter((r) => r.id !== id))
      setTotal((p) => p - 1)
    } catch (err) {
      alert((err as Error).message)
    }
  }

  const handleCsvFile = (file: File) => {
    const reader = new FileReader()
    reader.onload = (e) => {
      const text = e.target?.result as string
      setCsvParsed(parseBenchmarkCsv(text))
      setCsvDone(null)
      setCsvProgress(0)
    }
    reader.readAsText(file, 'utf-8')
  }

  const handleCsvUpload = async () => {
    if (!csvParsed || csvParsed.rows.length === 0) return
    setCsvUploading(true)
    setCsvProgress(0)
    const created: BenchmarkRecord[] = []
    for (let i = 0; i < csvParsed.rows.length; i++) {
      try {
        const rec = await benchmarksApi.create(csvParsed.rows[i])
        created.push(rec)
      } catch {
        // 개별 실패는 건너뜀
      }
      setCsvProgress(i + 1)
    }
    setRecords((p) => [...created, ...p])
    setTotal((p) => p + created.length)
    setCsvDone(created.length)
    setCsvUploading(false)
  }

  const closeCsvModal = () => {
    setShowCsvModal(false)
    setCsvParsed(null)
    setCsvDone(null)
    setCsvProgress(0)
  }

  const summary = records.reduce<Record<string, number>>((acc, r) => {
    const key = `${r.gpu_type} / ${r.model_family}`
    acc[key] = (acc[key] ?? 0) + 1
    return acc
  }, {})

  const thProps = { sortKey, sortDir, onSort: handleSort }

  return (
    <div>
      {showCsvModal && (
        <CsvUploadModal
          parsed={csvParsed}
          uploading={csvUploading}
          progress={csvProgress}
          done={csvDone}
          dragging={csvDragging}
          onFile={handleCsvFile}
          onUpload={handleCsvUpload}
          onClose={closeCsvModal}
          onDragOver={(e) => { e.preventDefault(); setCsvDragging(true) }}
          onDragLeave={() => setCsvDragging(false)}
          onDrop={(e) => { e.preventDefault(); setCsvDragging(false); if (e.dataTransfer.files[0]) handleCsvFile(e.dataTransfer.files[0]) }}
          inputRef={csvInputRef}
        />
      )}
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{t('benchmarks.title')}</h1>
          <p className="text-sm text-gray-500 mt-0.5">
            {t('benchmarks.subtitle')}
          </p>
        </div>
        <div className="flex gap-2">
          <button
            onClick={() => setShowCsvModal(true)}
            className="text-sm text-gray-600 font-medium px-4 py-2 rounded-lg border border-gray-300 hover:border-gray-400 transition-colors"
          >
            {t('benchmarks.csvUpload')}
          </button>
          {!showForm && (
            <button onClick={() => setShowForm(true)} className="bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors">
              {t('benchmarks.add')}
            </button>
          )}
        </div>
      </div>

      {Object.keys(summary).length > 0 && (
        <div className="flex flex-wrap gap-2 mb-6">
          {Object.entries(summary).map(([key, cnt]) => (
            <span key={key} className={`text-xs px-3 py-1 rounded-full font-medium border ${cnt >= 3 ? 'bg-green-50 border-green-200 text-green-700' : 'bg-yellow-50 border-yellow-200 text-yellow-700'}`}>
              {key} — {t('benchmarks.recordCount', { n: cnt })} {cnt < 3 && t('benchmarks.insufficient')}
            </span>
          ))}
        </div>
      )}

      {showForm && (
        <form onSubmit={handleSubmit} className="bg-white border border-blue-100 rounded-xl p-5 shadow-sm mb-6 space-y-4">
          <h3 className="text-sm font-semibold text-gray-700">{t('benchmarks.addTitle')}</h3>
          {error && <p className="text-xs text-red-600 bg-red-50 rounded p-2">{error}</p>}
          <div className="grid grid-cols-3 gap-3">
            <F label={t('benchmarks.gpuType')}>
              <select value={form.gpu_type} onChange={(e) => setForm((p) => ({ ...p, gpu_type: e.target.value as GpuType }))} className="input">
                {GPU_TYPES.map((g) => <option key={g}>{g}</option>)}
              </select>
            </F>
            <F label={t('benchmarks.modelFamily')} hint="예: llama-2-7b">
              <input value={form.model_family} onChange={(e) => setForm((p) => ({ ...p, model_family: e.target.value }))} className="input" placeholder={t('benchmarks.modelFamilyPlaceholder')} required />
            </F>
            <F label={t('benchmarks.engine')}>
              <select value={form.runtime_engine} onChange={(e) => setForm((p) => ({ ...p, runtime_engine: e.target.value as RuntimeEngine }))} className="input">
                {RUNTIME_ENGINES.map((r) => <option key={r}>{r}</option>)}
              </select>
            </F>
            <F label={t('benchmarks.batchSize')}>
              <input type="number" value={form.batch_size} min="1" onChange={(e) => setForm((p) => ({ ...p, batch_size: Number(e.target.value) }))} className="input" required />
            </F>
            <F label={t('benchmarks.concurrency')}>
              <input type="number" value={form.concurrency} min="1" onChange={(e) => setForm((p) => ({ ...p, concurrency: Number(e.target.value) }))} className="input" required />
            </F>
            <F label={t('benchmarks.envTag')}>
              <input value={form.environment_tag ?? ''} placeholder={t('benchmarks.envTagPlaceholder')} onChange={(e) => setForm((p) => ({ ...p, environment_tag: e.target.value }))} className="input" />
            </F>
          </div>
          <div className="border-t border-gray-100 pt-3">
            <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">{t('benchmarks.measuredStats')}</p>
            <div className="grid grid-cols-4 gap-3">
              <F label={t('benchmarks.latencyP95')}>
                <input type="number" value={form.measured_latency_p95_ms} min="0.1" step="0.1" onChange={(e) => setForm((p) => ({ ...p, measured_latency_p95_ms: Number(e.target.value) }))} className="input" required />
              </F>
              <F label={t('benchmarks.throughput')}>
                <input type="number" value={form.measured_throughput_rps} min="0.1" step="0.1" onChange={(e) => setForm((p) => ({ ...p, measured_throughput_rps: Number(e.target.value) }))} className="input" required />
              </F>
              <F label={t('benchmarks.gpuUtil')}>
                <input type="number" value={form.measured_gpu_util_pct} min="0" max="100" step="0.1" onChange={(e) => setForm((p) => ({ ...p, measured_gpu_util_pct: Number(e.target.value) }))} className="input" required />
              </F>
              <F label={t('benchmarks.gpuMemory')}>
                <input type="number" value={form.measured_gpu_memory_pct} min="0" max="100" step="0.1" onChange={(e) => setForm((p) => ({ ...p, measured_gpu_memory_pct: Number(e.target.value) }))} className="input" required />
              </F>
            </div>
          </div>
          <div className="flex gap-2 pt-1">
            <button type="submit" disabled={submitting} className="bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors">
              {submitting ? t('benchmarks.submitting') : t('benchmarks.submit')}
            </button>
            <button type="button" onClick={() => { setShowForm(false); setError(null) }} className="text-sm text-gray-600 px-4 py-2 rounded-lg border border-gray-300 hover:border-gray-400 transition-colors">
              {t('common.cancel')}
            </button>
          </div>
        </form>
      )}

      <div className="flex gap-3 mb-4">
        <select value={filterGpu} onChange={(e) => setFilterGpu(e.target.value)} className="input w-40">
          <option value="">{t('benchmarks.filterGpu')}</option>
          {GPU_TYPES.map((g) => <option key={g}>{g}</option>)}
        </select>
        <input value={filterFamily} onChange={(e) => setFilterFamily(e.target.value)} placeholder={t('benchmarks.filterModel')} className="input w-52" onKeyDown={(e) => e.key === 'Enter' && handleFilter()} />
        <button onClick={handleFilter} className="text-sm text-blue-600 hover:text-blue-800 font-medium px-3 py-2 border border-blue-200 rounded-lg hover:bg-blue-50 transition-colors">{t('benchmarks.apply')}</button>
        <span className="text-sm text-gray-400 self-center ml-auto">{t('benchmarks.total', { n: total })}</span>
      </div>

      {loading ? (
        <p className="text-gray-500 text-sm">{t('common.loading')}</p>
      ) : records.length === 0 ? (
        <p className="text-gray-400 text-sm py-8 text-center">{t('benchmarks.noData')}</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm border-collapse">
            <thead>
              <tr className="border-b border-gray-200 text-xs text-gray-500 uppercase tracking-wide">
                <ThTip col="gpu_type" label={t('benchmarks.cols.gpu')} align="left" tip="벤치마크를 측정한 GPU 모델. 시뮬레이션 인프라 프로파일의 GPU 타입과 일치하는 데이터가 사용됩니다." {...thProps} />
                <ThTip col="model_family" label={t('benchmarks.cols.model')} align="left" tip="벤치마크를 측정한 AI 모델 계열 이름. 모델 프로파일의 '모델 패밀리' 값과 정확히 일치해야 시뮬레이션에서 이 데이터를 찾을 수 있습니다." {...thProps} />
                <ThTip col="batch_size" label={t('benchmarks.cols.batch')} align="right" tip="이 측정에서 사용한 배치 크기. 한 번에 묶어서 GPU에 보낸 요청 수입니다. 클수록 GPU 효율은 좋지만 응답이 느려집니다." {...thProps} />
                <ThTip col="concurrency" label={t('benchmarks.cols.conc')} align="right" tip="이 측정에서 동시에 처리한 요청 수 (replica당). 정책 프로파일의 Concurrency/Replica 설정과 연관됩니다." {...thProps} />
                <ThTip col="measured_latency_p95_ms" label={t('benchmarks.cols.latency')} align="right" tip="전체 요청 중 95%가 이 시간(밀리초) 이내에 응답된 측정값. 낮을수록 빠릅니다. 이 값을 기반으로 latency를 예측합니다." {...thProps} />
                <ThTip col="measured_throughput_rps" label={t('benchmarks.cols.throughput')} align="right" tip="초당 처리한 요청 수 (RPS). 높을수록 동시에 더 많은 요청을 처리할 수 있습니다. 필요 replica 수 계산에 사용됩니다." {...thProps} />
                <ThTip col="measured_gpu_util_pct" label={t('benchmarks.cols.gpuUtil')} align="right" tip="측정 시 GPU 코어 사용률 (%). 높을수록 GPU를 효율적으로 활용 중입니다. 오토스케일링 임계값 비교에 사용됩니다." {...thProps} />
                <ThTip col="measured_gpu_memory_pct" label={t('benchmarks.cols.gpuMem')} align="right" tip="측정 시 GPU VRAM 사용률 (%). 이 값이 100%에 가까우면 OOM(메모리 부족) 위험이 있습니다. 모델 메모리 적합성 검증에 사용됩니다." {...thProps} />
                <ThTip col="runtime_engine" label={t('benchmarks.cols.engine')} align="left" tip="모델을 실행한 서버 프레임워크. VLLM / Triton / TGI 등. 같은 모델이라도 런타임에 따라 성능이 다를 수 있습니다." {...thProps} />
                <ThTip col="environment_tag" label={t('benchmarks.cols.env')} align="left" tip="측정 환경을 구분하는 자유 형식 태그. 예: 'prod-a100', 'dev-test'. 같은 GPU+모델 조합에서 환경별로 구분할 때 씁니다." {...thProps} />
                <th className="py-2 px-3" />
              </tr>
            </thead>
            <tbody>
              {sortedRecords.map((r) => (
                <tr key={r.id} className="border-b border-gray-100 hover:bg-gray-50 transition-colors">
                  <td className="py-2.5 px-3 font-medium text-gray-800">{r.gpu_type}</td>
                  <td className="py-2.5 px-3 text-gray-700">{r.model_family}</td>
                  <td className="py-2.5 px-3 text-right tabular-nums">{r.batch_size}</td>
                  <td className="py-2.5 px-3 text-right tabular-nums">{r.concurrency}</td>
                  <td className="py-2.5 px-3 text-right tabular-nums font-medium">{r.measured_latency_p95_ms}</td>
                  <td className="py-2.5 px-3 text-right tabular-nums">{r.measured_throughput_rps}</td>
                  <td className="py-2.5 px-3 text-right tabular-nums">{r.measured_gpu_util_pct}%</td>
                  <td className="py-2.5 px-3 text-right tabular-nums">{r.measured_gpu_memory_pct}%</td>
                  <td className="py-2.5 px-3 text-gray-500">{r.runtime_engine}</td>
                  <td className="py-2.5 px-3 text-gray-400 text-xs">{r.environment_tag ?? '—'}</td>
                  <td className="py-2.5 px-3">
                    <button onClick={() => handleDelete(r.id)} className="text-gray-300 hover:text-red-500 transition-colors text-xs">{t('common.delete')}</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}

// ── ThTip: 정렬 + 툴팁 통합 헤더 ─────────────────────────────────────────────

function ThTip({
  col, label, tip, align, sortKey, sortDir, onSort,
}: {
  col: SortKey
  label: string
  tip: string
  align: 'left' | 'right'
  sortKey: SortKey | null
  sortDir: SortDir
  onSort: (key: SortKey) => void
}) {
  const [show, setShow] = useState(false)
  const [rect, setRect] = useState<DOMRect | null>(null)
  const ref = useRef<HTMLSpanElement>(null)
  const active = sortKey === col

  return (
    <th className={`py-2 px-3 font-medium ${align === 'right' ? 'text-right' : 'text-left'}`}>
      <span
        ref={ref}
        className={`inline-flex items-center gap-1 cursor-pointer select-none transition-colors ${active ? 'text-blue-600' : 'hover:text-gray-800'}`}
        onClick={() => onSort(col)}
        onMouseEnter={() => {
          if (ref.current) setRect(ref.current.getBoundingClientRect())
          setShow(true)
        }}
        onMouseLeave={() => setShow(false)}
      >
        {label}
        <span className={`text-[10px] normal-case tracking-normal transition-opacity ${active ? 'opacity-100 text-blue-500' : 'opacity-30'}`}>
          {active ? (sortDir === 'asc' ? '▲' : '▼') : '▲'}
        </span>
      </span>
      {show && rect && createPortal(
        <div
          style={{ position: 'fixed', top: rect.bottom + 6, left: rect.left + rect.width / 2, transform: 'translateX(-50%)', zIndex: 9999 }}
          className="w-56 bg-gray-900 text-white text-xs rounded-lg px-3 py-2.5 leading-relaxed shadow-xl pointer-events-none whitespace-normal normal-case tracking-normal font-normal"
        >
          {tip}
        </div>,
        document.body
      )}
    </th>
  )
}

function CsvUploadModal({
  parsed, uploading, progress, done, dragging,
  onFile, onUpload, onClose, onDragOver, onDragLeave, onDrop, inputRef,
}: {
  parsed: ParseResult | null
  uploading: boolean
  progress: number
  done: number | null
  dragging: boolean
  onFile: (f: File) => void
  onUpload: () => void
  onClose: () => void
  onDragOver: (e: React.DragEvent) => void
  onDragLeave: () => void
  onDrop: (e: React.DragEvent) => void
  inputRef: React.RefObject<HTMLInputElement>
}) {
  const { t } = useTranslation()
  const total = parsed?.rows.length ?? 0

  return createPortal(
    <div className="fixed inset-0 bg-black/40 z-50 flex items-center justify-center p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-gray-900">{t('benchmarks.csvUploadTitle')}</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-700 text-xl leading-none">&times;</button>
        </div>

        <p className="text-sm text-gray-500">{t('benchmarks.csvUploadDesc')}</p>

        <button
          onClick={downloadCsvTemplate}
          className="text-xs text-blue-600 hover:text-blue-800 border border-blue-200 hover:border-blue-400 px-3 py-1.5 rounded-lg transition-colors"
        >
          ↓ {t('benchmarks.csvTemplate')}
        </button>

        {/* 드래그앤드롭 영역 */}
        <div
          onDragOver={onDragOver}
          onDragLeave={onDragLeave}
          onDrop={onDrop}
          onClick={() => inputRef.current?.click()}
          className={`border-2 border-dashed rounded-xl p-6 text-center cursor-pointer transition-colors ${
            dragging ? 'border-blue-400 bg-blue-50' : 'border-gray-300 hover:border-gray-400 hover:bg-gray-50'
          }`}
        >
          <p className="text-sm text-gray-500">{t('benchmarks.csvDropHere')}</p>
          <input
            ref={inputRef}
            type="file"
            accept=".csv,text/csv"
            className="hidden"
            onChange={(e) => { if (e.target.files?.[0]) onFile(e.target.files[0]) }}
          />
        </div>

        {/* 파싱 결과 */}
        {parsed && (
          <div className="space-y-2">
            <div className="flex gap-3 text-sm">
              {total > 0 && (
                <span className="text-green-700 bg-green-50 border border-green-200 px-2 py-0.5 rounded font-medium">
                  ✓ {t('benchmarks.csvParsed', { n: total })}
                </span>
              )}
              {parsed.errors.length > 0 && (
                <span className="text-red-700 bg-red-50 border border-red-200 px-2 py-0.5 rounded font-medium">
                  {t('benchmarks.csvErrors', { n: parsed.errors.length })}
                </span>
              )}
            </div>
            {parsed.errors.length > 0 && (
              <ul className="text-xs text-red-600 bg-red-50 rounded-lg p-3 space-y-1 max-h-28 overflow-y-auto">
                {parsed.errors.map((e, i) => (
                  <li key={i}>Line {e.line}: {e.message}</li>
                ))}
              </ul>
            )}
          </div>
        )}

        {/* 업로드 진행 */}
        {uploading && (
          <div className="space-y-1.5">
            <p className="text-sm text-gray-600">{t('benchmarks.csvUploading', { done: progress, total })}</p>
            <div className="w-full bg-gray-100 rounded-full h-2">
              <div
                className="bg-blue-600 h-2 rounded-full transition-all"
                style={{ width: `${total > 0 ? (progress / total) * 100 : 0}%` }}
              />
            </div>
          </div>
        )}

        {done != null && !uploading && (
          <p className="text-sm text-green-700 font-medium">
            ✓ {t('benchmarks.csvUploadDone', { n: done })}
          </p>
        )}

        <div className="flex gap-2 pt-1">
          {done == null ? (
            <button
              onClick={onUpload}
              disabled={uploading || total === 0}
              className="bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
            >
              {t('benchmarks.csvUploadBtn', { n: total })}
            </button>
          ) : (
            <button
              onClick={onClose}
              className="bg-blue-600 hover:bg-blue-700 text-white text-sm font-medium px-4 py-2 rounded-lg transition-colors"
            >
              {t('common.close')}
            </button>
          )}
          {done == null && (
            <button onClick={onClose} className="text-sm text-gray-600 px-4 py-2 rounded-lg border border-gray-300 hover:border-gray-400 transition-colors">
              {t('common.cancel')}
            </button>
          )}
        </div>
      </div>
    </div>,
    document.body
  )
}

function F({ label, hint, children }: { label: string; hint?: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-sm font-medium text-gray-700 mb-1">{label}</label>
      {children}
      {hint && <p className="text-xs text-gray-400 mt-0.5">{hint}</p>}
    </div>
  )
}
