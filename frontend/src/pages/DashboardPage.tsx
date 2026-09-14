import { useCallback, useMemo, useState } from 'react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api } from '../lib/api'
import { useResource } from '../lib/useResource'
import { useChartColors } from '../lib/chartColors'
import { useIsMobile } from '../hooks/useIsMobile'
import { currency, shortDate } from '../lib/format'
import { defaultPeriod, periodParams } from '../lib/period'
import type { PeriodValue } from '../lib/period'
import type { DashboardResponse } from '../types'
import { PeriodControls } from '../components/PeriodControls'
import { Card, EmptyState, ErrorNote, Spinner } from '../components/ui'

type SeriesMetric = 'revenue' | 'units' | 'commission'
type LeaderMetric = 'revenue' | 'units' | 'commission'

const METRIC_LABEL: Record<SeriesMetric, string> = {
  revenue: 'Revenue',
  units: 'Units',
  commission: 'Commission',
}

export function DashboardPage() {
  const [period, setPeriod] = useState<PeriodValue>(defaultPeriod)
  const [seriesMetric, setSeriesMetric] = useState<SeriesMetric>('revenue')
  const [leaderMetric, setLeaderMetric] = useState<LeaderMetric>('revenue')
  const colors = useChartColors()
  const isMobile = useIsMobile()

  const fetchDashboard = useCallback(
    () => api.get<DashboardResponse>('/api/dashboard', periodParams(period)),
    [period],
  )
  const dash = useResource(fetchDashboard)

  const leaderboard = useMemo(
    () =>
      [...(dash.data?.leaderboard ?? [])]
        .sort((a, b) => b[leaderMetric] - a[leaderMetric])
        .map((r) => ({ ...r, label: r.rep_name })),
    [dash.data, leaderMetric],
  )

  const fmt = (v: number, metric: SeriesMetric | LeaderMetric) =>
    metric === 'units' ? String(v) : currency(v)

  // Recharts styles its tooltip box via a prop, not a class.
  const tooltipStyle = {
    background: colors.tooltipBg,
    border: `1px solid ${colors.tooltipBorder}`,
    borderRadius: 8,
    color: colors.tooltipText,
  }

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-xl font-semibold">Dashboard</h1>
        <p className="text-sm text-content-secondary">
          {dash.data
            ? `${shortDate(dash.data.period.date_from)} – ${shortDate(dash.data.period.date_to)}`
            : ' '}
        </p>
      </div>

      <PeriodControls value={period} onChange={setPeriod} />

      {dash.error && <ErrorNote message={dash.error} />}
      {dash.loading && !dash.data ? (
        <Spinner />
      ) : dash.data ? (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
            <Kpi label="Revenue" value={currency(dash.data.totals.revenue)} />
            <Kpi label="Profit" value={currency(dash.data.totals.profit)} />
            <Kpi label="Commission" value={currency(dash.data.totals.commission)} />
            <Kpi label="Units" value={String(dash.data.totals.units)} />
            <Kpi label="Orders" value={String(dash.data.totals.orders)} />
          </div>

          <Card>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold">Trend</h2>
              <MetricToggle
                options={['revenue', 'units', 'commission']}
                value={seriesMetric}
                onChange={setSeriesMetric}
              />
            </div>
            {dash.data.revenue_series.every((p) => p[seriesMetric] === 0) ? (
              <EmptyState title="No activity in this period." />
            ) : (
              <ResponsiveContainer width="100%" height={280}>
                <AreaChart
                  data={dash.data.revenue_series}
                  margin={{ top: 4, right: 8, bottom: 0, left: 8 }}
                >
                  <defs>
                    <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor={colors[seriesMetric]} stopOpacity={0.35} />
                      <stop offset="100%" stopColor={colors[seriesMetric]} stopOpacity={0.02} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke={colors.grid} vertical={false} />
                  <XAxis
                    dataKey="date"
                    tickFormatter={(d: string) => shortDate(d)}
                    tick={{ fill: colors.axis, fontSize: 11 }}
                    stroke={colors.grid}
                    minTickGap={40}
                  />
                  <YAxis
                    tick={{ fill: colors.axis, fontSize: 11 }}
                    stroke={colors.grid}
                    width={64}
                    tickFormatter={(v: number) => fmt(v, seriesMetric)}
                  />
                  <Tooltip
                    contentStyle={tooltipStyle}
                    labelFormatter={(d) => shortDate(String(d))}
                    formatter={(v) => [fmt(Number(v), seriesMetric), METRIC_LABEL[seriesMetric]]}
                  />
                  <Area
                    type="monotone"
                    dataKey={seriesMetric}
                    stroke={colors[seriesMetric]}
                    strokeWidth={2}
                    fill="url(#fill)"
                  />
                </AreaChart>
              </ResponsiveContainer>
            )}
          </Card>

          <Card>
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold">Rep leaderboard</h2>
              <MetricToggle
                options={['revenue', 'units', 'commission']}
                value={leaderMetric}
                onChange={setLeaderMetric}
              />
            </div>
            {leaderboard.every((r) => r[leaderMetric] === 0) ? (
              <EmptyState title="No sales in this period." />
            ) : isMobile ? (
              // Bars are unreadable on a narrow screen - a ranked list instead.
              <ul className="divide-y divide-border-subtle">
                {leaderboard.map((r, i) => (
                  <li key={r.rep_id} className="flex items-center justify-between gap-3 py-2.5">
                    <div className="flex items-center gap-2.5">
                      <span className="w-4 text-xs text-content-muted">{i + 1}</span>
                      <span className="text-sm font-medium">{r.rep_name}</span>
                    </div>
                    <div className="flex gap-4 text-right text-xs text-content-secondary">
                      <span>{r.units} units</span>
                      <span className="font-medium text-content">{fmt(r[leaderMetric], leaderMetric)}</span>
                    </div>
                  </li>
                ))}
              </ul>
            ) : (
              <ResponsiveContainer width="100%" height={Math.max(160, leaderboard.length * 56)}>
                <BarChart
                  layout="vertical"
                  data={leaderboard}
                  margin={{ top: 0, right: 16, bottom: 0, left: 8 }}
                >
                  <CartesianGrid stroke={colors.grid} horizontal={false} />
                  <XAxis
                    type="number"
                    tick={{ fill: colors.axis, fontSize: 11 }}
                    stroke={colors.grid}
                    tickFormatter={(v: number) => fmt(v, leaderMetric)}
                  />
                  <YAxis
                    type="category"
                    dataKey="label"
                    tick={{ fill: colors.axis, fontSize: 12 }}
                    stroke={colors.grid}
                    width={110}
                  />
                  <Tooltip
                    cursor={{ fill: colors.grid, opacity: 0.3 }}
                    contentStyle={tooltipStyle}
                    formatter={(v) => [fmt(Number(v), leaderMetric), METRIC_LABEL[leaderMetric]]}
                  />
                  <Bar dataKey={leaderMetric} radius={[0, 4, 4, 0]}>
                    {leaderboard.map((r) => (
                      <Cell key={r.rep_id} fill={colors[leaderMetric]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            )}
          </Card>
        </>
      ) : (
        <EmptyState title="No data." />
      )}
    </div>
  )
}

function Kpi({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-border-subtle bg-card px-4 py-3">
      <p className="text-xs uppercase tracking-wide text-content-muted">{label}</p>
      <p className="mt-1 text-xl font-semibold">{value}</p>
    </div>
  )
}

function MetricToggle<T extends string>({
  options,
  value,
  onChange,
}: {
  options: readonly T[]
  value: T
  onChange: (v: T) => void
}) {
  return (
    <div className="flex gap-1">
      {options.map((o) => (
        <button
          key={o}
          onClick={() => onChange(o)}
          className={`rounded-md px-2.5 py-1 text-xs capitalize transition-colors ${
            value === o
              ? 'bg-accent text-accent-contrast'
              : 'border border-border-subtle text-content-secondary hover:text-content'
          }`}
        >
          {o}
        </button>
      ))}
    </div>
  )
}
