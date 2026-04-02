export type Currency = 'USD' | 'KRW'

export function formatCost(amount: number | null | undefined, currency: Currency = 'USD', suffix = '/hr'): string {
  if (amount == null) return '—'
  if (currency === 'USD') return `$${amount.toFixed(3)}${suffix}`
  return `₩${amount.toLocaleString()}${suffix}`
}

export function currencySymbol(currency: Currency): string {
  return currency === 'USD' ? '$' : '₩'
}
