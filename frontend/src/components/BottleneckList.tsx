import { useTranslation } from 'react-i18next'
import type { BottleneckItem } from '@/types/simulation'
import RiskBadge from './RiskBadge'

export default function BottleneckList({ items }: { items: BottleneckItem[] }) {
  const { t } = useTranslation()

  if (items.length === 0) {
    return <p className="text-sm text-gray-500">{t('simulation.noBottlenecks')}</p>
  }
  return (
    <ul className="space-y-3">
      {items.map((b, i) => (
        <li key={i} className="bg-white border border-gray-200 rounded-lg p-4 shadow-sm">
          <div className="flex items-center gap-2 mb-1">
            <span className="font-semibold text-sm text-gray-900">{b.type}</span>
            <RiskBadge level={b.severity} />
          </div>
          <p className="text-sm text-gray-600">{b.description}</p>
          <p className="text-xs text-blue-600 mt-1">
            <span className="font-medium">{t('simulation.suggestion')}:</span> {b.suggestion}
          </p>
        </li>
      ))}
    </ul>
  )
}
