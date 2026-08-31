import { PRESET_LABELS, rangeForPreset } from '../lib/period'
import type { Preset, PeriodValue } from '../lib/period'
import { Input } from './ui'

const PRESETS: Preset[] = ['month', '30d', '90d', 'ytd']

export function PeriodControls({
  value,
  onChange,
}: {
  value: PeriodValue
  onChange: (next: PeriodValue) => void
}) {
  function pickPreset(preset: Preset) {
    if (preset === 'custom') {
      onChange({ ...value, preset })
      return
    }
    onChange({ preset, ...rangeForPreset(preset) })
  }

  return (
    <div className="flex flex-wrap items-center gap-3">
      <div className="flex flex-wrap gap-1">
        {PRESETS.map((p) => (
          <button
            key={p}
            onClick={() => pickPreset(p)}
            className={`rounded-lg px-3 py-1.5 text-sm transition-colors ${
              value.preset === p
                ? 'bg-accent text-accent-contrast'
                : 'border border-border-subtle bg-surface text-content-secondary hover:text-content'
            }`}
          >
            {PRESET_LABELS[p]}
          </button>
        ))}
      </div>
      <div className="flex items-center gap-2 text-sm text-content-secondary">
        <Input
          type="date"
          value={value.from}
          max={value.to}
          onChange={(e) => onChange({ preset: 'custom', from: e.target.value, to: value.to })}
          className="w-auto"
        />
        <span>→</span>
        <Input
          type="date"
          value={value.to}
          min={value.from}
          onChange={(e) => onChange({ preset: 'custom', from: value.from, to: e.target.value })}
          className="w-auto"
        />
      </div>
    </div>
  )
}
