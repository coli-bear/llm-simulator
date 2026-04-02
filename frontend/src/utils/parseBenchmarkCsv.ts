import type { BenchmarkCreate } from '@/types/benchmark'
import type { GpuType, RuntimeEngine } from '@/types/profiles'

const REQUIRED_HEADERS = [
  'gpu_type', 'model_family', 'batch_size', 'concurrency',
  'measured_latency_p95_ms', 'measured_throughput_rps',
  'measured_gpu_util_pct', 'measured_gpu_memory_pct', 'runtime_engine',
]

const VALID_GPU_TYPES = ['A100_40G', 'A100_80G', 'H100', 'V100']
const VALID_ENGINES = ['TRITON', 'VLLM', 'TGI', 'CUSTOM']

export interface ParseResult {
  rows: BenchmarkCreate[]
  errors: { line: number; message: string }[]
}

export function parseBenchmarkCsv(text: string): ParseResult {
  const lines = text.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n')
  const nonEmpty = lines.filter((l) => l.trim())
  if (nonEmpty.length < 2) {
    return { rows: [], errors: [{ line: 0, message: 'CSV가 비어 있거나 헤더만 있습니다.' }] }
  }

  const headers = nonEmpty[0].split(',').map((h) => h.trim().replace(/^"|"$/g, ''))
  const missing = REQUIRED_HEADERS.filter((h) => !headers.includes(h))
  if (missing.length > 0) {
    return { rows: [], errors: [{ line: 1, message: `필수 컬럼 누락: ${missing.join(', ')}` }] }
  }

  const idx = (name: string) => headers.indexOf(name)
  const rows: BenchmarkCreate[] = []
  const errors: { line: number; message: string }[] = []

  for (let i = 1; i < nonEmpty.length; i++) {
    const lineNum = i + 1
    const cols = splitCsvLine(nonEmpty[i])
    const get = (name: string) => (cols[idx(name)] ?? '').trim().replace(/^"|"$/g, '')

    const gpu_type = get('gpu_type') as GpuType
    if (!VALID_GPU_TYPES.includes(gpu_type)) {
      errors.push({ line: lineNum, message: `gpu_type 값 오류: "${gpu_type}" (허용: ${VALID_GPU_TYPES.join(', ')})` })
      continue
    }

    const runtime_engine = get('runtime_engine') as RuntimeEngine
    if (!VALID_ENGINES.includes(runtime_engine)) {
      errors.push({ line: lineNum, message: `runtime_engine 값 오류: "${runtime_engine}" (허용: ${VALID_ENGINES.join(', ')})` })
      continue
    }

    const model_family = get('model_family')
    if (!model_family) {
      errors.push({ line: lineNum, message: 'model_family가 비어 있습니다.' })
      continue
    }

    const numFields: [string, number][] = [
      ['batch_size', Number(get('batch_size'))],
      ['concurrency', Number(get('concurrency'))],
      ['measured_latency_p95_ms', Number(get('measured_latency_p95_ms'))],
      ['measured_throughput_rps', Number(get('measured_throughput_rps'))],
      ['measured_gpu_util_pct', Number(get('measured_gpu_util_pct'))],
      ['measured_gpu_memory_pct', Number(get('measured_gpu_memory_pct'))],
    ]

    let hasNumError = false
    for (const [field, val] of numFields) {
      if (isNaN(val) || val <= 0) {
        errors.push({ line: lineNum, message: `${field} 값이 유효하지 않습니다: "${get(field)}"` })
        hasNumError = true
        break
      }
    }
    if (hasNumError) continue

    const env = get('environment_tag') || null
    const mig = idx('mig_profile') >= 0 ? get('mig_profile') || null : null

    rows.push({
      gpu_type,
      model_family,
      batch_size: numFields[0][1],
      concurrency: numFields[1][1],
      measured_latency_p95_ms: numFields[2][1],
      measured_throughput_rps: numFields[3][1],
      measured_gpu_util_pct: numFields[4][1],
      measured_gpu_memory_pct: numFields[5][1],
      runtime_engine,
      environment_tag: env,
      mig_profile: mig,
    })
  }

  return { rows, errors }
}

function splitCsvLine(line: string): string[] {
  const result: string[] = []
  let cur = ''
  let inQuote = false
  for (let i = 0; i < line.length; i++) {
    const ch = line[i]
    if (ch === '"') {
      if (inQuote && line[i + 1] === '"') { cur += '"'; i++ }
      else inQuote = !inQuote
    } else if (ch === ',' && !inQuote) {
      result.push(cur); cur = ''
    } else {
      cur += ch
    }
  }
  result.push(cur)
  return result
}

export function downloadCsvTemplate() {
  const header = 'gpu_type,model_family,batch_size,concurrency,measured_latency_p95_ms,measured_throughput_rps,measured_gpu_util_pct,measured_gpu_memory_pct,runtime_engine,environment_tag,mig_profile'
  const example = 'A100_40G,llama-2-7b,8,4,120.5,45.2,72.3,55.1,VLLM,prod-cluster-1,'
  const content = `${header}\n${example}\n`
  const blob = new Blob(['\uFEFF' + content], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = 'benchmark_template.csv'
  a.click()
  URL.revokeObjectURL(url)
}
