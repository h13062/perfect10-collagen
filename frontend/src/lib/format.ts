const currencyFmt = new Intl.NumberFormat('en-US', {
  style: 'currency',
  currency: 'USD',
})

export function currency(value: number | null | undefined): string {
  return currencyFmt.format(value ?? 0)
}

export function percent(value: number | null | undefined): string {
  return `${(value ?? 0).toLocaleString('en-US', { maximumFractionDigits: 2 })}%`
}

export function shortDate(value: string | null | undefined): string {
  if (!value) return '—'
  const d = new Date(value.length <= 10 ? `${value}T00:00:00` : value)
  if (Number.isNaN(d.getTime())) return value
  return d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' })
}
