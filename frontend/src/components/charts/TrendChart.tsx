import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, ReferenceLine, Legend,
} from 'recharts'
import type { SimulationResultSummary } from '@/types/simulation'
import { currencySymbol } from '@/utils/formatCost'

type Metric = 'latency' | 'cost' | 'confidence'

interface TrendPoint {
  version: string
  latency: number | null
  cost: number | null
  confidence: number | null
}

function buildTrendData(results: SimulationResultSummary[]): TrendPoint[] {
  // 버전별로 그룹핑 → 각 버전의 가장 최근 결과 사용
  const map = new Map<number, SimulationResultSummary>()
  for (const r of results) {
    const v = r.scenario_version ?? 0
    if (!map.has(v)) map.set(v, r) // results는 이미 desc 정렬이므로 첫 번째가 최신
  }
  return Array.from(map.entries())
    .sort(([a], [b]) => a - b)
    .map(([v, r]) => ({
      version: `v${v}`,
      latency: r.latency_p95_ms,
      cost: r.cost_per_hour,
      confidence: r.confidence_score != null ? r.confidence_score * 100 : null,
    }))
}

const METRIC_CONFIG: Record<Metric, { color: string }> = {
  latency:    { color: '#3b82f6' },
  cost:       { color: '#10b981' },
  confidence: { color: '#8b5cf6' },
}

export default function TrendChart({
  results,
  slaTarget,
}: {
  results: SimulationResultSummary[]
  slaTarget?: number | null
}) {
  const { t } = useTranslation()
  const currency = results[0]?.infra_currency ?? 'USD'
  const symbol = currencySymbol(currency as 'USD' | 'KRW')
  const [metric, setMetric] = useState<Metric>('latency')
  const data = buildTrendData(results)

  const METRIC_LABELS: Record<Metric, string> = {
    latency:    t('scenarioDetail.trendLatency'),
    cost:       t('scenarioDetail.trendCost'),
    confidence: t('scenarioDetail.trendConfidence'),
  }

  if (data.length < 2) {
    return (
      <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm mb-6">
        <h2 className="text-sm font-semibold text-gray-800 mb-2">{t('scenarioDetail.trend')}</h2>
        <p className="text-sm text-gray-400">{t('scenarioDetail.trendNoData')}</p>
      </div>
    )
  }

  const cfg = METRIC_CONFIG[metric]
  const costUnit = currency === 'KRW' ? '₩' : '$'
  const yAxisUnit = metric === 'latency' ? 'ms' : metric === 'confidence' ? '%' : costUnit
  const yAxisWidth = metric === 'cost' ? (currency === 'KRW' ? 72 : 60) : 52
  const dataKey = metric

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-5 shadow-sm mb-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-sm font-semibold text-gray-800">{t('scenarioDetail.trend')}</h2>
        <div className="flex gap-1">
          {(Object.keys(METRIC_CONFIG) as Metric[]).map((m) => (
            <button
              key={m}
              onClick={() => setMetric(m)}
              className={`text-xs px-3 py-1 rounded-full border transition-colors font-medium ${
                metric === m
                  ? 'bg-blue-600 text-white border-blue-600'
                  : 'text-gray-500 border-gray-200 hover:border-gray-400'
              }`}
            >
              {METRIC_LABELS[m]}
            </button>
          ))}
        </div>
      </div>

      <div className="h-48">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 4, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
            <XAxis dataKey="version" tick={{ fontSize: 12 }} />
            <YAxis
              tick={{ fontSize: 12 }}
              unit={yAxisUnit}
              width={yAxisWidth}
              domain={metric === 'confidence' ? [0, 100] : ['auto', 'auto']}
            />
            <Tooltip
              formatter={(v: number) =>
                metric === 'cost'
                  ? [`${costUnit}${v.toFixed(3)}/hr`, METRIC_LABELS[metric]]
                  : metric === 'confidence'
                  ? [`${v.toFixed(1)}%`, METRIC_LABELS[metric]]
                  : [`${v.toFixed(1)} ms`, METRIC_LABELS[metric]]
              }
            />
            <Legend />
            {metric === 'latency' && slaTarget && (
              <ReferenceLine
                y={slaTarget}
                stroke="#ef4444"
                strokeDasharray="4 2"
                label={{ value: `SLA ${slaTarget}ms`, position: 'insideTopRight', fontSize: 11, fill: '#ef4444' }}
              />
            )}
            <Line
              type="monotone"
              dataKey={dataKey}
              name={METRIC_LABELS[metric]}
              stroke={cfg.color}
              strokeWidth={2}
              dot={{ r: 4, fill: cfg.color }}
              activeDot={{ r: 6 }}
              connectNulls
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  )
}
