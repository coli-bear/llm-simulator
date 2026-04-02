import type { RiskLevel } from '@/types/simulation'

const styles: Record<RiskLevel, string> = {
  LOW: 'bg-green-100 text-green-800',
  MEDIUM: 'bg-yellow-100 text-yellow-800',
  HIGH: 'bg-orange-100 text-orange-800',
  CRITICAL: 'bg-red-100 text-red-800',
}

export default function RiskBadge({ level }: { level: RiskLevel | null }) {
  if (!level) return <span className="text-gray-400 text-xs">—</span>
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${styles[level]}`}>
      {level}
    </span>
  )
}
