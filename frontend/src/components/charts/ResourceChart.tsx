import { RadarChart, PolarGrid, PolarAngleAxis, Radar, ResponsiveContainer, Tooltip } from 'recharts'

interface Props {
  gpuUtil: number | null
  gpuMemory: number | null
  cpuUtil: number | null
}

export default function ResourceChart({ gpuUtil, gpuMemory, cpuUtil }: Props) {
  const data = [
    { subject: 'GPU 이용률', value: gpuUtil ?? 0 },
    { subject: 'GPU 메모리', value: gpuMemory ?? 0 },
    { subject: 'CPU 이용률', value: cpuUtil ?? 0 },
  ]

  return (
    <div className="h-48">
      <ResponsiveContainer width="100%" height="100%">
        <RadarChart data={data}>
          <PolarGrid />
          <PolarAngleAxis dataKey="subject" tick={{ fontSize: 11 }} />
          <Radar
            dataKey="value"
            stroke="#6366f1"
            fill="#6366f1"
            fillOpacity={0.25}
          />
          <Tooltip formatter={(v: number) => [`${v.toFixed(1)}%`]} />
        </RadarChart>
      </ResponsiveContainer>
    </div>
  )
}
