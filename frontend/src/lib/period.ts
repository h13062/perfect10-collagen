export type Preset = 'month' | '30d' | '90d' | 'ytd' | 'custom'

export interface PeriodValue {
  preset: Preset
  from: string
  to: string
}

const iso = (d: Date) => d.toISOString().slice(0, 10)

export function rangeForPreset(preset: Exclude<Preset, 'custom'>): { from: string; to: string } {
  const today = new Date()
  const to = iso(today)
  switch (preset) {
    case 'month':
      return { from: iso(new Date(today.getFullYear(), today.getMonth(), 1)), to }
    case 'ytd':
      return { from: iso(new Date(today.getFullYear(), 0, 1)), to }
    case '30d': {
      const d = new Date(today)
      d.setDate(d.getDate() - 29)
      return { from: iso(d), to }
    }
    case '90d': {
      const d = new Date(today)
      d.setDate(d.getDate() - 89)
      return { from: iso(d), to }
    }
  }
}

export function defaultPeriod(): PeriodValue {
  return { preset: 'month', ...rangeForPreset('month') }
}

/** Query params for the API. */
export function periodParams(p: PeriodValue): { date_from: string; date_to: string } {
  return { date_from: p.from, date_to: p.to }
}

export const PRESET_LABELS: Record<Preset, string> = {
  month: 'This month',
  '30d': 'Last 30 days',
  '90d': 'Last 90 days',
  ytd: 'Year to date',
  custom: 'Custom',
}
