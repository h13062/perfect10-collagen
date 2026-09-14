import { useCallback, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { api, ApiError } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useResource } from '../lib/useResource'
import { currency, percent, shortDate } from '../lib/format'
import { defaultPeriod, periodParams } from '../lib/period'
import type { PeriodValue } from '../lib/period'
import type {
  CommissionAdjustment,
  CommissionReportResponse,
  CommissionTier,
  CommissionTierInput,
  Profile,
} from '../types'
import { PeriodControls } from '../components/PeriodControls'
import {
  Button,
  Card,
  EmptyState,
  ErrorNote,
  Field,
  Input,
  Modal,
  Select,
  Spinner,
  Table,
  Td,
  Th,
} from '../components/ui'

const today = () => new Date().toISOString().slice(0, 10)

export function CommissionsPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'
  const [period, setPeriod] = useState<PeriodValue>(defaultPeriod)
  const [repId, setRepId] = useState('')

  const fetchReport = useCallback(
    () =>
      api.get<CommissionReportResponse>('/api/commission/report', {
        ...periodParams(period),
        rep_id: repId || undefined,
      }),
    [period, repId],
  )
  const fetchReps = useCallback(() => api.get<Profile[]>('/api/profiles/reps'), [])
  const fetchTiers = useCallback(() => api.get<CommissionTier[]>('/api/commission/tiers'), [])
  const fetchAdjustments = useCallback(
    () =>
      isAdmin
        ? api.get<CommissionAdjustment[]>('/api/commission/adjustments', {
            ...periodParams(period),
            rep_id: repId || undefined,
          })
        : Promise.resolve([]),
    [isAdmin, period, repId],
  )

  const report = useResource(fetchReport)
  const reps = useResource(fetchReps)
  const tiers = useResource(fetchTiers)
  const adjustments = useResource(fetchAdjustments)

  const repOptions = reps.data ?? []

  function refreshAll() {
    report.reload()
    tiers.reload()
    adjustments.reload()
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Commissions</h1>
        <p className="text-sm text-content-secondary">
          {report.data
            ? `${shortDate(report.data.period.date_from)} – ${shortDate(report.data.period.date_to)}`
            : ' '}
        </p>
      </div>

      <div className="flex flex-wrap items-end gap-4">
        <PeriodControls value={period} onChange={setPeriod} />
        <label className="text-sm">
          <span className="mb-1 block text-content-secondary">Rep</span>
          <Select value={repId} onChange={(e) => setRepId(e.target.value)} className="w-48">
            <option value="">All reps</option>
            {repOptions.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </Select>
        </label>
      </div>

      {isAdmin && (
        <ScheduleCard tiers={tiers.data} loading={tiers.loading} onSaved={refreshAll} />
      )}

      {!isAdmin && tiers.data && tiers.data.length > 0 && (
        <p className="text-xs text-content-muted">
          Marginal schedule (per rep, per calendar month):{' '}
          {tiers.data.map((t) => scheduleLabel(t)).join('  ·  ')}
        </p>
      )}

      {isAdmin && (
        <AdjustmentsCard
          rows={adjustments.data ?? []}
          loading={adjustments.loading}
          error={adjustments.error}
          reps={repOptions}
          onChanged={() => {
            adjustments.reload()
            report.reload()
          }}
        />
      )}

      <div>
        <h2 className="mb-2 text-sm font-semibold">Payout by rep</h2>
        {report.error && <ErrorNote message={report.error} />}
        {report.loading && !report.data ? (
          <Spinner />
        ) : !report.data || report.data.rows.length === 0 ? (
          <EmptyState title="No reps to report on." />
        ) : (
          <Card className="p-0">
            <Table
              head={
                <tr>
                  <Th>Rep</Th>
                  <Th className="text-right">Sales</Th>
                  <Th className="text-right">Units</Th>
                  <Th className="text-right">Revenue</Th>
                  <Th className="text-right">Base</Th>
                  <Th className="text-right">Adjustments</Th>
                  <Th className="text-right">Commission</Th>
                  <Th className="text-right">Effective %</Th>
                </tr>
              }
            >
              {report.data.rows.map((r) => (
                <tr key={r.rep_id}>
                  <Td className="font-medium">{r.rep_name}</Td>
                  <Td className="text-right text-content-secondary">{r.sales_count}</Td>
                  <Td className="text-right">{r.units}</Td>
                  <Td className="text-right">{currency(r.revenue)}</Td>
                  <Td className="text-right text-content-secondary">{currency(r.base_commission)}</Td>
                  <Td className="text-right">
                    <AdjustmentCell value={r.adjustments} />
                  </Td>
                  <Td className="text-right font-medium">{currency(r.commission)}</Td>
                  <Td className="text-right text-content-secondary">{percent(r.effective_pct)}</Td>
                </tr>
              ))}
              <tr className="border-t-2 border-border-subtle bg-surface font-semibold">
                <Td>{report.data.totals.rep_name}</Td>
                <Td className="text-right">{report.data.totals.sales_count}</Td>
                <Td className="text-right">{report.data.totals.units}</Td>
                <Td className="text-right">{currency(report.data.totals.revenue)}</Td>
                <Td className="text-right">{currency(report.data.totals.base_commission)}</Td>
                <Td className="text-right">
                  <AdjustmentCell value={report.data.totals.adjustments} />
                </Td>
                <Td className="text-right">{currency(report.data.totals.commission)}</Td>
                <Td className="text-right">{percent(report.data.totals.effective_pct)}</Td>
              </tr>
            </Table>
          </Card>
        )}
      </div>
    </div>
  )
}

function scheduleLabel(t: CommissionTier): string {
  const range = t.to_box === null ? `${t.from_box}+` : `${t.from_box}–${t.to_box}`
  return `boxes ${range} → ${t.rate_pct}%`
}

function AdjustmentCell({ value }: { value: number }) {
  if (!value) return <span className="text-content-muted">–</span>
  const tone = value > 0 ? 'text-positive' : 'text-danger'
  return (
    <span className={tone}>
      {value > 0 ? '+' : '−'}
      {currency(Math.abs(value))}
    </span>
  )
}

// --------------------------------------------------------------------------- //
// Editable tier schedule (admin)
// --------------------------------------------------------------------------- //
interface DraftRow {
  to_box: string // '' on the final, open-ended tier
  rate_pct: string
}

function toDraft(tiers: CommissionTier[]): DraftRow[] {
  return tiers.map((t) => ({
    to_box: t.to_box === null ? '' : String(t.to_box),
    rate_pct: String(t.rate_pct),
  }))
}

function ScheduleCard({
  tiers,
  loading,
  onSaved,
}: {
  tiers: CommissionTier[] | null
  loading: boolean
  onSaved: () => void
}) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState<DraftRow[]>([])
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  function startEditing() {
    setDraft(toDraft(tiers ?? []))
    setError(null)
    setEditing(true)
  }

  function setRow(i: number, patch: Partial<DraftRow>) {
    setDraft((rows) => rows.map((r, idx) => (idx === i ? { ...r, ...patch } : r)))
  }

  function addTier() {
    setDraft((rows) => {
      const lastCap = rows.length >= 2 ? Number(rows[rows.length - 2].to_box) || 0 : 0
      const inserted: DraftRow = { to_box: String(lastCap + 10), rate_pct: '15' }
      return [...rows.slice(0, -1), inserted, ...rows.slice(-1)]
    })
  }

  function removeRow(i: number) {
    setDraft((rows) => {
      if (rows.length <= 1) return rows
      const next = rows.filter((_, idx) => idx !== i)
      // the final row is always the open-ended tier
      next[next.length - 1] = { ...next[next.length - 1], to_box: '' }
      return next
    })
  }

  function validate(): CommissionTierInput[] | null {
    if (draft.length === 0) {
      setError('Add at least one tier.')
      return null
    }
    const out: CommissionTierInput[] = []
    let prevCap = 0
    for (let i = 0; i < draft.length; i++) {
      const isLast = i === draft.length - 1
      const rate = Number(draft[i].rate_pct)
      if (!Number.isFinite(rate) || rate < 0 || rate > 100) {
        setError(`Row ${i + 1}: rate must be between 0 and 100.`)
        return null
      }
      if (isLast) {
        out.push({ to_box: null, rate_pct: rate })
      } else {
        const cap = Number(draft[i].to_box)
        if (!Number.isInteger(cap) || cap < 1) {
          setError(`Row ${i + 1}: “up to” must be a whole number of 1 or more.`)
          return null
        }
        if (cap <= prevCap) {
          setError('Each tier’s upper limit must be larger than the one above it.')
          return null
        }
        prevCap = cap
        out.push({ to_box: cap, rate_pct: rate })
      }
    }
    return out
  }

  async function save() {
    const payload = validate()
    if (!payload) return
    setBusy(true)
    setError(null)
    try {
      await api.put('/api/commission/tiers', { tiers: payload })
      setEditing(false)
      onSaved()
    } catch (err) {
      setError(err instanceof ApiError || err instanceof Error ? err.message : 'Save failed.')
    } finally {
      setBusy(false)
    }
  }

  async function reset() {
    if (!window.confirm('Reset the commission schedule to the built-in default?')) return
    setBusy(true)
    setError(null)
    try {
      await api.post('/api/commission/tiers/reset')
      setEditing(false)
      onSaved()
    } catch (err) {
      setError(err instanceof ApiError || err instanceof Error ? err.message : 'Reset failed.')
    } finally {
      setBusy(false)
    }
  }

  const draftFrom = useMemo(() => {
    const froms: number[] = []
    let lower = 1
    for (const row of draft) {
      froms.push(lower)
      const cap = Number(row.to_box)
      if (row.to_box !== '' && Number.isInteger(cap)) lower = cap + 1
    }
    return froms
  }, [draft])

  return (
    <Card>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold">Commission schedule</h2>
          <p className="text-xs text-content-muted">
            Marginal — each box is paid at the rate for its month-to-date tier.
          </p>
        </div>
        {!editing ? (
          <Button variant="secondary" onClick={startEditing} disabled={loading || !tiers}>
            Edit
          </Button>
        ) : (
          <div className="flex gap-2">
            <Button variant="ghost" onClick={reset} disabled={busy}>
              Reset to default
            </Button>
            <Button
              variant="secondary"
              onClick={() => setEditing(false)}
              disabled={busy}
            >
              Cancel
            </Button>
            <Button onClick={save} disabled={busy}>
              {busy ? 'Saving…' : 'Save schedule'}
            </Button>
          </div>
        )}
      </div>

      {error && <ErrorNote message={error} />}

      {!editing ? (
        loading || !tiers ? (
          <Spinner />
        ) : (
          <div className="overflow-x-auto">
            <table className="text-sm">
              <tbody className="divide-y divide-border-subtle">
                {tiers.map((t) => (
                  <tr key={t.from_box}>
                    <Td className="pr-8 text-content-secondary">
                      {t.to_box === null
                        ? `${t.from_box} boxes and up`
                        : `boxes ${t.from_box}–${t.to_box}`}
                    </Td>
                    <Td className="font-medium">{t.rate_pct}%</Td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )
      ) : (
        <div className="space-y-2">
          {draft.map((row, i) => {
            const isLast = i === draft.length - 1
            return (
              <div key={i} className="flex flex-wrap items-center gap-2 text-sm">
                <span className="w-28 text-content-secondary">
                  from box {draftFrom[i] ?? '—'}
                </span>
                {isLast ? (
                  <span className="w-40 text-content-muted">and up</span>
                ) : (
                  <label className="flex items-center gap-1.5">
                    <span className="text-content-secondary">up to</span>
                    <Input
                      type="number"
                      min={1}
                      value={row.to_box}
                      onChange={(e) => setRow(i, { to_box: e.target.value })}
                      className="w-24"
                    />
                    <span className="text-content-secondary">boxes</span>
                  </label>
                )}
                <label className="flex items-center gap-1.5">
                  <Input
                    type="number"
                    min={0}
                    max={100}
                    step="0.01"
                    value={row.rate_pct}
                    onChange={(e) => setRow(i, { rate_pct: e.target.value })}
                    className="w-24"
                  />
                  <span className="text-content-secondary">%</span>
                </label>
                <Button
                  variant="ghost"
                  onClick={() => removeRow(i)}
                  disabled={draft.length <= 1}
                  aria-label={`Remove tier ${i + 1}`}
                >
                  Remove
                </Button>
              </div>
            )
          })}
          <Button variant="secondary" onClick={addTier}>
            + Add tier
          </Button>
        </div>
      )}
    </Card>
  )
}

// --------------------------------------------------------------------------- //
// Manual adjustments (admin)
// --------------------------------------------------------------------------- //
function AdjustmentsCard({
  rows,
  loading,
  error,
  reps,
  onChanged,
}: {
  rows: CommissionAdjustment[]
  loading: boolean
  error: string | null
  reps: Profile[]
  onChanged: () => void
}) {
  const [adding, setAdding] = useState(false)

  async function remove(a: CommissionAdjustment) {
    if (!window.confirm(`Delete this ${a.amount > 0 ? 'bonus' : 'deduction'} for ${a.rep_name}?`))
      return
    try {
      await api.delete(`/api/commission/adjustments/${a.id}`)
      onChanged()
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Could not delete.')
    }
  }

  return (
    <Card>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-semibold">Adjustments &amp; bonuses</h2>
          <p className="text-xs text-content-muted">
            One-off bonuses (+) or deductions (−), counted in the selected period.
          </p>
        </div>
        <Button variant="secondary" onClick={() => setAdding(true)} disabled={reps.length === 0}>
          + Add adjustment
        </Button>
      </div>

      {error && <ErrorNote message={error} />}
      {loading && rows.length === 0 ? (
        <Spinner />
      ) : rows.length === 0 ? (
        <EmptyState title="No adjustments in this period." />
      ) : (
        <Table
          head={
            <tr>
              <Th>Date</Th>
              <Th>Rep</Th>
              <Th className="text-right">Amount</Th>
              <Th>Reason</Th>
              <Th className="text-right">Action</Th>
            </tr>
          }
        >
          {rows.map((a) => (
            <tr key={a.id}>
              <Td className="text-content-secondary">{shortDate(a.effective_date)}</Td>
              <Td className="font-medium">{a.rep_name}</Td>
              <Td className="text-right">
                <AdjustmentCell value={a.amount} />
              </Td>
              <Td className="text-content-secondary">{a.reason}</Td>
              <Td>
                <div className="flex justify-end">
                  <Button variant="ghost" onClick={() => remove(a)}>
                    Delete
                  </Button>
                </div>
              </Td>
            </tr>
          ))}
        </Table>
      )}

      <Modal open={adding} title="Add adjustment" onClose={() => setAdding(false)}>
        <AdjustmentForm
          reps={reps}
          onCancel={() => setAdding(false)}
          onSubmit={async (body) => {
            await api.post('/api/commission/adjustments', body)
            setAdding(false)
            onChanged()
          }}
        />
      </Modal>
    </Card>
  )
}

function AdjustmentForm({
  reps,
  onSubmit,
  onCancel,
}: {
  reps: Profile[]
  onSubmit: (body: {
    rep_id: string
    amount: number
    reason: string
    effective_date: string
  }) => Promise<void>
  onCancel: () => void
}) {
  const [repId, setRepId] = useState(reps[0]?.id ?? '')
  const [kind, setKind] = useState<'bonus' | 'deduction'>('bonus')
  const [amount, setAmount] = useState('')
  const [reason, setReason] = useState('')
  const [date, setDate] = useState(today())
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    const magnitude = Number(amount)
    if (!repId) {
      setError('Pick a rep.')
      return
    }
    if (!Number.isFinite(magnitude) || magnitude <= 0) {
      setError('Enter an amount greater than zero.')
      return
    }
    if (!reason.trim()) {
      setError('Add a short reason.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await onSubmit({
        rep_id: repId,
        amount: kind === 'deduction' ? -magnitude : magnitude,
        reason: reason.trim(),
        effective_date: date,
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Save failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <Field label="Rep" htmlFor="adj-rep">
        <Select id="adj-rep" value={repId} onChange={(e) => setRepId(e.target.value)}>
          {reps.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Type" htmlFor="adj-kind">
        <Select
          id="adj-kind"
          value={kind}
          onChange={(e) => setKind(e.target.value as 'bonus' | 'deduction')}
        >
          <option value="bonus">Bonus (+)</option>
          <option value="deduction">Deduction (−)</option>
        </Select>
      </Field>
      <Field label="Amount (USD)" htmlFor="adj-amount">
        <Input
          id="adj-amount"
          type="number"
          min="0"
          step="0.01"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
        />
      </Field>
      <Field label="Effective date" htmlFor="adj-date" hint="Sets which period the adjustment lands in.">
        <Input id="adj-date" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
      </Field>
      <Field label="Reason" htmlFor="adj-reason">
        <Input
          id="adj-reason"
          value={reason}
          maxLength={200}
          onChange={(e) => setReason(e.target.value)}
          placeholder="e.g. Q3 launch spiff"
        />
      </Field>

      {error && <ErrorNote message={error} />}

      <div className="flex justify-end gap-2 pt-1">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={busy}>
          {busy ? 'Saving…' : 'Add adjustment'}
        </Button>
      </div>
    </form>
  )
}
