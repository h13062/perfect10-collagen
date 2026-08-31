import { useCallback, useState } from 'react'
import { api } from '../lib/api'
import { useResource } from '../lib/useResource'
import { currency, percent, shortDate } from '../lib/format'
import { defaultPeriod, periodParams } from '../lib/period'
import type { PeriodValue } from '../lib/period'
import type { CommissionReportResponse, CommissionTier, Profile } from '../types'
import { PeriodControls } from '../components/PeriodControls'
import { Card, EmptyState, ErrorNote, Select, Spinner, Table, Td, Th } from '../components/ui'

export function CommissionsPage() {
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

  const report = useResource(fetchReport)
  const reps = useResource(fetchReps)
  const tiers = useResource(fetchTiers)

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
            {(reps.data ?? []).map((r) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </Select>
        </label>
      </div>

      {tiers.data && tiers.data.length > 0 && (
        <p className="text-xs text-content-muted">
          Marginal schedule (per rep, per calendar month):{' '}
          {tiers.data
            .map((t) => {
              const range = t.to_box === null ? `${t.from_box}+` : `${t.from_box}–${t.to_box}`
              return `boxes ${range} → ${t.rate_pct}%`
            })
            .join('  ·  ')}
        </p>
      )}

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
                <Td className="text-right font-medium">{currency(r.commission)}</Td>
                <Td className="text-right text-content-secondary">{percent(r.effective_pct)}</Td>
              </tr>
            ))}
            <tr className="border-t-2 border-border-subtle bg-surface font-semibold">
              <Td>{report.data.totals.rep_name}</Td>
              <Td className="text-right">{report.data.totals.sales_count}</Td>
              <Td className="text-right">{report.data.totals.units}</Td>
              <Td className="text-right">{currency(report.data.totals.revenue)}</Td>
              <Td className="text-right">{currency(report.data.totals.commission)}</Td>
              <Td className="text-right">{percent(report.data.totals.effective_pct)}</Td>
            </tr>
          </Table>
        </Card>
      )}
    </div>
  )
}
