import { useCallback, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useResource } from '../lib/useResource'
import { currency, percent, shortDate } from '../lib/format'
import type { CommissionTier, Customer, Product, Profile, SaleDetail } from '../types'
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

const TODAY = new Date().toISOString().slice(0, 10)

interface Filters {
  rep_id: string
  customer_id: string
  product_id: string
  date_from: string
  date_to: string
}

const NO_FILTERS: Filters = {
  rep_id: '',
  customer_id: '',
  product_id: '',
  date_from: '',
  date_to: '',
}

export function SalesPage() {
  const { user } = useAuth()
  const isAdmin = user?.role === 'admin'

  const [filters, setFilters] = useState<Filters>(NO_FILTERS)
  const [logging, setLogging] = useState(false)
  const [editing, setEditing] = useState<SaleDetail | null>(null)

  const fetchSales = useCallback(
    () =>
      api.get<SaleDetail[]>('/api/sales', {
        rep_id: filters.rep_id || undefined,
        customer_id: filters.customer_id || undefined,
        product_id: filters.product_id || undefined,
        date_from: filters.date_from || undefined,
        date_to: filters.date_to || undefined,
      }),
    [filters],
  )
  const fetchReps = useCallback(() => api.get<Profile[]>('/api/profiles/reps'), [])
  const fetchCustomers = useCallback(() => api.get<Customer[]>('/api/customers'), [])
  const fetchProducts = useCallback(() => api.get<Product[]>('/api/products'), [])
  const fetchTiers = useCallback(() => api.get<CommissionTier[]>('/api/commission/tiers'), [])

  const sales = useResource(fetchSales)
  const reps = useResource(fetchReps)
  const customers = useResource(fetchCustomers)
  const products = useResource(fetchProducts)
  const tiers = useResource(fetchTiers)

  const totals = useMemo(() => {
    const rows = sales.data ?? []
    return {
      orders: new Set(rows.map((s) => s.order_id)).size,
      units: rows.reduce((n, s) => n + s.quantity, 0),
      revenue: rows.reduce((n, s) => n + s.line_total, 0),
      commission: rows.reduce((n, s) => n + s.commission_amount, 0),
    }
  }, [sales.data])

  function set<K extends keyof Filters>(key: K, value: string) {
    setFilters((f) => ({ ...f, [key]: value }))
  }
  const anyFilter = Object.values(filters).some(Boolean)

  function afterChange() {
    setLogging(false)
    setEditing(null)
    sales.reload()
    products.reload() // stock moved
  }

  async function remove(sale: SaleDetail) {
    if (!window.confirm(`Delete this sale? ${sale.quantity} unit(s) go back to stock.`)) return
    await api.delete(`/api/sales/${sale.id}`)
    afterChange()
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Sales</h1>
          <CommissionScheduleNote tiers={tiers.data} />
        </div>
        <Button onClick={() => setLogging(true)}>+ Log a sale</Button>
      </div>

      {/* Filters */}
      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <Field label="Rep">
            <Select value={filters.rep_id} onChange={(e) => set('rep_id', e.target.value)}>
              <option value="">All reps</option>
              {(reps.data ?? []).map((r) => (
                <option key={r.id} value={r.id}>
                  {r.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Customer">
            <Select
              value={filters.customer_id}
              onChange={(e) => set('customer_id', e.target.value)}
            >
              <option value="">All customers</option>
              {(customers.data ?? []).map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="Product">
            <Select
              value={filters.product_id}
              onChange={(e) => set('product_id', e.target.value)}
            >
              <option value="">All products</option>
              {(products.data ?? []).map((p) => (
                <option key={p.id} value={p.id}>
                  {p.sku}
                </option>
              ))}
            </Select>
          </Field>
          <Field label="From">
            <Input
              type="date"
              value={filters.date_from}
              onChange={(e) => set('date_from', e.target.value)}
            />
          </Field>
          <Field label="To">
            <Input
              type="date"
              value={filters.date_to}
              onChange={(e) => set('date_to', e.target.value)}
            />
          </Field>
        </div>
        {anyFilter && (
          <button
            className="mt-3 text-sm text-accent hover:underline"
            onClick={() => setFilters(NO_FILTERS)}
          >
            Clear filters
          </button>
        )}
      </Card>

      {/* Summary */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <SummaryTile label="Orders" value={String(totals.orders)} />
        <SummaryTile label="Units" value={String(totals.units)} />
        <SummaryTile label="Revenue" value={currency(totals.revenue)} />
        <SummaryTile label="Commission" value={currency(totals.commission)} />
      </div>

      {sales.error && <ErrorNote message={sales.error} />}
      {sales.loading && !sales.data ? (
        <Spinner />
      ) : !sales.data || sales.data.length === 0 ? (
        <EmptyState title="No sales match these filters." hint="Log one to get started." />
      ) : (
        <Table
          head={
            <tr>
              <Th>Date</Th>
              <Th>Order</Th>
              <Th>Product</Th>
              <Th>Customer</Th>
              <Th>Rep</Th>
              <Th className="text-right">Qty</Th>
              <Th className="text-right">Unit</Th>
              <Th className="text-right">Line total</Th>
              <Th className="text-right">Comm.</Th>
              <Th className="text-right">Actions</Th>
            </tr>
          }
        >
          {sales.data.map((s) => (
            <tr key={s.id}>
              <Td className="whitespace-nowrap text-content-secondary">{shortDate(s.sale_date)}</Td>
              <Td className="font-mono text-xs">{s.order_id}</Td>
              <Td>
                <div className="font-medium">{s.product_name}</div>
                <div className="text-xs text-content-muted">{s.product_sku}</div>
              </Td>
              <Td>{s.customer_name}</Td>
              <Td className="text-content-secondary">{s.rep_name}</Td>
              <Td className="text-right">{s.quantity}</Td>
              <Td className="text-right text-content-secondary">{currency(s.unit_price)}</Td>
              <Td className="text-right font-medium">{currency(s.line_total)}</Td>
              <Td className="text-right">
                {currency(s.commission_amount)}
                <span className="ml-1 text-xs text-content-muted">
                  ({percent(s.commission_pct)})
                </span>
              </Td>
              <Td>
                <div className="flex justify-end gap-2">
                  <Button variant="secondary" onClick={() => setEditing(s)}>
                    Edit
                  </Button>
                  <Button variant="ghost" onClick={() => remove(s)}>
                    Delete
                  </Button>
                </div>
              </Td>
            </tr>
          ))}
        </Table>
      )}

      <Modal open={logging} title="Log a sale" onClose={() => setLogging(false)}>
        <LogSaleForm
          isAdmin={isAdmin}
          repName={user?.name ?? ''}
          reps={reps.data ?? []}
          customers={(customers.data ?? []).filter((c) => c.is_active)}
          products={(products.data ?? []).filter((p) => p.is_active)}
          onCancel={() => setLogging(false)}
          onSubmit={async (body) => {
            await api.post('/api/sales', body)
            afterChange()
          }}
        />
      </Modal>

      <Modal
        open={editing !== null}
        title="Edit sale"
        onClose={() => setEditing(null)}
      >
        {editing && (
          <EditSaleForm
            sale={editing}
            customers={customers.data ?? []}
            onCancel={() => setEditing(null)}
            onSubmit={async (body) => {
              await api.patch(`/api/sales/${editing.id}`, body)
              afterChange()
            }}
          />
        )}
      </Modal>
    </div>
  )
}

function CommissionScheduleNote({ tiers }: { tiers: CommissionTier[] | null }) {
  if (!tiers || tiers.length === 0) return null
  const parts = tiers.map((t) => {
    const range = t.to_box === null ? `${t.from_box}+` : `${t.from_box}–${t.to_box}`
    return `boxes ${range} → ${t.rate_pct}%`
  })
  return (
    <p className="mt-0.5 text-xs text-content-muted">
      Commission (per rep, per calendar month, marginal): {parts.join('  ·  ')}
    </p>
  )
}

function SummaryTile({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-xl border border-border-subtle bg-card px-4 py-3">
      <p className="text-xs uppercase tracking-wide text-content-muted">{label}</p>
      <p className="mt-1 text-lg font-semibold">{value}</p>
    </div>
  )
}

function LogSaleForm({
  isAdmin,
  repName,
  reps,
  customers,
  products,
  onSubmit,
  onCancel,
}: {
  isAdmin: boolean
  repName: string
  reps: Profile[]
  customers: Customer[]
  products: Product[]
  onSubmit: (body: Record<string, unknown>) => Promise<void>
  onCancel: () => void
}) {
  const [productId, setProductId] = useState('')
  const [customerId, setCustomerId] = useState('')
  const [repId, setRepId] = useState('')
  const [quantity, setQuantity] = useState('1')
  const [saleDate, setSaleDate] = useState(TODAY)
  const [orderId, setOrderId] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const product = products.find((p) => p.id === productId)
  const qty = Number(quantity)
  const overStock = product ? qty > product.stock_qty : false

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (!productId || !customerId) {
      setError('Pick a product and a customer.')
      return
    }
    if (isAdmin && !repId) {
      setError('Pick which rep this sale belongs to.')
      return
    }
    if (!Number.isFinite(qty) || qty < 1) {
      setError('Quantity must be at least 1.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await onSubmit({
        product_id: productId,
        customer_id: customerId,
        quantity: Math.floor(qty),
        sale_date: saleDate || undefined,
        order_id: orderId.trim() || undefined,
        ...(isAdmin ? { rep_id: repId } : {}),
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not log the sale.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <Field label="Product" htmlFor="s-product">
        <Select
          id="s-product"
          value={productId}
          onChange={(e) => setProductId(e.target.value)}
        >
          <option value="">Select a product…</option>
          {products.map((p) => (
            <option key={p.id} value={p.id}>
              {p.sku} — {p.name} (stock {p.stock_qty})
            </option>
          ))}
        </Select>
      </Field>

      <Field label="Customer" htmlFor="s-customer">
        <Select
          id="s-customer"
          value={customerId}
          onChange={(e) => setCustomerId(e.target.value)}
        >
          <option value="">Select a customer…</option>
          {customers.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </Select>
      </Field>

      {isAdmin ? (
        <Field label="Rep" htmlFor="s-rep">
          <Select id="s-rep" value={repId} onChange={(e) => setRepId(e.target.value)}>
            <option value="">Select a rep…</option>
            {reps.map((r) => (
              <option key={r.id} value={r.id}>
                {r.name}
              </option>
            ))}
          </Select>
        </Field>
      ) : (
        <p className="text-sm text-content-secondary">
          Logging as <span className="font-medium text-content">{repName}</span>
        </p>
      )}

      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Quantity" htmlFor="s-qty" error={overStock ? 'Exceeds stock on hand' : undefined}>
          <Input
            id="s-qty"
            type="number"
            min="1"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
          />
        </Field>
        <Field label="Sale date" htmlFor="s-date">
          <Input
            id="s-date"
            type="date"
            value={saleDate}
            onChange={(e) => setSaleDate(e.target.value)}
          />
        </Field>
      </div>

      <Field label="Order ID" htmlFor="s-order" hint="Leave blank to auto-generate. Reuse to group line items.">
        <Input id="s-order" value={orderId} onChange={(e) => setOrderId(e.target.value)} />
      </Field>

      {product && (
        <p className="text-xs text-content-muted">
          Books at wholesale {currency(product.wholesale_price)}/box (retail{' '}
          {currency(product.retail_price)}) · line total{' '}
          {currency(product.wholesale_price * (Number.isFinite(qty) ? qty : 0))}. Unit price is
          snapshotted; commission depends on the rep's month-to-date boxes.
        </p>
      )}
      {error && <ErrorNote message={error} />}

      <div className="flex justify-end gap-2 pt-1">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={busy}>
          {busy ? 'Logging…' : 'Log sale'}
        </Button>
      </div>
    </form>
  )
}

function EditSaleForm({
  sale,
  customers,
  onSubmit,
  onCancel,
}: {
  sale: SaleDetail
  customers: Customer[]
  onSubmit: (body: Record<string, unknown>) => Promise<void>
  onCancel: () => void
}) {
  const [quantity, setQuantity] = useState(String(sale.quantity))
  const [customerId, setCustomerId] = useState(sale.customer_id)
  const [saleDate, setSaleDate] = useState(sale.sale_date.slice(0, 10))
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    const qty = Number(quantity)
    if (!Number.isFinite(qty) || qty < 1) {
      setError('Quantity must be at least 1.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await onSubmit({
        quantity: Math.floor(qty),
        customer_id: customerId,
        sale_date: saleDate,
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Update failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <p className="rounded-lg bg-surface px-3 py-2 text-xs text-content-muted">
        {sale.product_name} · unit price {currency(sale.unit_price)} is frozen at sale time.
        Commission ({currency(sale.commission_amount)}, {percent(sale.commission_pct)} effective)
        recalculates from the rep's monthly box volume.
      </p>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Quantity" htmlFor="e-qty">
          <Input
            id="e-qty"
            type="number"
            min="1"
            value={quantity}
            onChange={(e) => setQuantity(e.target.value)}
          />
        </Field>
        <Field label="Sale date" htmlFor="e-date">
          <Input
            id="e-date"
            type="date"
            value={saleDate}
            onChange={(e) => setSaleDate(e.target.value)}
          />
        </Field>
      </div>
      <Field label="Customer" htmlFor="e-customer">
        <Select id="e-customer" value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
          {customers.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name}
            </option>
          ))}
        </Select>
      </Field>
      {error && <ErrorNote message={error} />}
      <div className="flex justify-end gap-2 pt-1">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={busy}>
          {busy ? 'Saving…' : 'Save changes'}
        </Button>
      </div>
    </form>
  )
}
