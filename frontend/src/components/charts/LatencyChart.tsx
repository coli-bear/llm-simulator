import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'

interface Props {
  p50: number | null
  p95: number | null
  p99: number | null
  slaTarget?: number | null
}

export default function LatencyChart({ p50, p95, p99, slaTarget }: Props) {
  const data = [
    { name: 'p50', value: p50 ?? 0 },
    { name: 'p95', value: p95 ?? 0 },
    { name: 'p99', value: p99 ?? 0 },
  ]

  const getColor = (value: number) => {
    if (!slaTarget) return '#3b82f6'
    if (value > slaTarget * 1.2) return '#ef4444'
    if (value > slaTarget) return '#f97316'
    return '#22c55e'
  }

  return (
    <div className="h-48">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 4, right: 16, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis dataKey="name" tick={{ fontSize: 12 }} />
          <YAxis tick={{ fontSize: 12 }} unit="ms" width={56} />
          <Tooltip
            formatter={(v: number) => [`${v.toFixed(1)} ms`, 'Latency']}
            labelFormatter={(l) => `${l} latency`}
          />
          <Bar dataKey="value" radius={[4, 4, 0, 0]}>
            {data.map((d, i) => (
              <Cell key={i} fill={getColor(d.value)} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      {slaTarget && (
        <p className="text-xs text-gray-500 text-right mt-1">SLA 목표: {slaTarget} ms</p>
      )}
    </div>
  )
}
