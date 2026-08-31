import { useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '../lib/api'
import { useResource } from '../lib/useResource'
import { currency, percent } from '../lib/format'
import type { Product } from '../types'
import {
  Badge,
  Button,
  EmptyState,
  ErrorNote,
  Field,
  Input,
  Modal,
  Spinner,
  Table,
  Td,
  Th,
} from '../components/ui'

interface FormValues {
  sku: string
  name: string
  cost_price: string
  wholesale_price: string
  retail_price: string
  stock_qty: string
  low_stock_threshold: string
}

const EMPTY: FormValues = {
  sku: '',
  name: '',
  cost_price: '',
  wholesale_price: '',
  retail_price: '',
  stock_qty: '0',
  low_stock_threshold: '10',
}

function toForm(p: Product): FormValues {
  return {
    sku: p.sku,
    name: p.name,
    cost_price: String(p.cost_price),
    wholesale_price: String(p.wholesale_price),
    retail_price: String(p.retail_price),
    stock_qty: String(p.stock_qty),
    low_stock_threshold: String(p.low_stock_threshold),
  }
}

function toPayload(v: FormValues) {
  return {
    sku: v.sku.trim(),
    name: v.name.trim(),
    cost_price: Number(v.cost_price),
    wholesale_price: Number(v.wholesale_price),
    retail_price: Number(v.retail_price),
    stock_qty: Number(v.stock_qty),
    low_stock_threshold: Number(v.low_stock_threshold),
  }
}

/** Gross margin on wholesale revenue, as a %. */
function marginPct(p: Product): number {
  return p.wholesale_price > 0
    ? ((p.wholesale_price - p.cost_price) / p.wholesale_price) * 100
    : 0
}

export function InventoryPage() {
  const [search, setSearch] = useState('')
  const [includeInactive, setIncludeInactive] = useState(false)
  const [lowOnly, setLowOnly] = useState(false)

  const fetchProducts = useCallback(
    () =>
      api.get<Product[]>('/api/products', {
        search: search.trim() || undefined,
        include_inactive: includeInactive,
        low_stock: lowOnly,
      }),
    [search, includeInactive, lowOnly],
  )
  const products = useResource(fetchProducts)

  const [creating, setCreating] = useState(false)
  const [editing, setEditing] = useState<Product | null>(null)
  const [restocking, setRestocking] = useState<Product | null>(null)

  function afterSave() {
    setCreating(false)
    setEditing(null)
    setRestocking(null)
    products.reload()
  }

  async function deactivate(p: Product) {
    if (!window.confirm(`Deactivate ${p.name}? Sales history is kept.`)) return
    await api.delete(`/api/products/${p.id}`)
    products.reload()
  }

  async function reactivate(p: Product) {
    await api.patch(`/api/products/${p.id}`, { is_active: true })
    products.reload()
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Inventory</h1>
          <p className="text-sm text-content-secondary">
            {products.data ? `${products.data.length} shown` : ' '}
          </p>
        </div>
        <Button onClick={() => setCreating(true)}>+ Add product</Button>
      </div>

      <div className="flex flex-wrap items-center gap-3">
        <Input
          placeholder="Search name or SKU…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="max-w-xs"
        />
        <label className="flex items-center gap-2 text-sm text-content-secondary">
          <input type="checkbox" checked={lowOnly} onChange={(e) => setLowOnly(e.target.checked)} />
          Low stock only
        </label>
        <label className="flex items-center gap-2 text-sm text-content-secondary">
          <input
            type="checkbox"
            checked={includeInactive}
            onChange={(e) => setIncludeInactive(e.target.checked)}
          />
          Show inactive
        </label>
      </div>

      {products.error && <ErrorNote message={products.error} />}
      {products.loading && !products.data ? (
        <Spinner />
      ) : !products.data || products.data.length === 0 ? (
        <EmptyState title="No products match." />
      ) : (
        <Table
          head={
            <tr>
              <Th>SKU</Th>
              <Th>Name</Th>
              <Th className="text-right">Cost</Th>
              <Th className="text-right">Wholesale</Th>
              <Th className="text-right">Retail</Th>
              <Th className="text-right">Margin</Th>
              <Th className="text-right">Stock</Th>
              <Th>Status</Th>
              <Th className="text-right">Actions</Th>
            </tr>
          }
        >
          {products.data.map((p) => (
            <tr key={p.id} className={p.is_active ? '' : 'opacity-60'}>
              <Td className="font-mono text-xs">{p.sku}</Td>
              <Td className="font-medium">{p.name}</Td>
              <Td className="text-right text-content-secondary">{currency(p.cost_price)}</Td>
              <Td className="text-right font-medium">{currency(p.wholesale_price)}</Td>
              <Td className="text-right text-content-secondary">{currency(p.retail_price)}</Td>
              <Td className="text-right text-content-secondary">{percent(marginPct(p))}</Td>
              <Td className="text-right">
                {p.stock_qty}
                <span className="ml-1 text-xs text-content-muted">/ {p.low_stock_threshold}</span>
              </Td>
              <Td>
                <div className="flex flex-wrap gap-1">
                  {p.is_low_stock && <Badge tone="warning">Low stock</Badge>}
                  {!p.is_active && <Badge tone="danger">Inactive</Badge>}
                  {p.is_active && !p.is_low_stock && <Badge tone="positive">OK</Badge>}
                </div>
              </Td>
              <Td>
                <div className="flex justify-end gap-2">
                  <Button variant="secondary" onClick={() => setRestocking(p)}>
                    Restock
                  </Button>
                  <Button variant="secondary" onClick={() => setEditing(p)}>
                    Edit
                  </Button>
                  {p.is_active ? (
                    <Button variant="ghost" onClick={() => deactivate(p)}>
                      Deactivate
                    </Button>
                  ) : (
                    <Button variant="ghost" onClick={() => reactivate(p)}>
                      Reactivate
                    </Button>
                  )}
                </div>
              </Td>
            </tr>
          ))}
        </Table>
      )}

      <Modal open={creating} title="Add product" onClose={() => setCreating(false)}>
        <ProductForm
          initial={EMPTY}
          withStock
          submitLabel="Create product"
          onCancel={() => setCreating(false)}
          onSubmit={async (values) => {
            await api.post('/api/products', toPayload(values))
            afterSave()
          }}
        />
      </Modal>

      <Modal
        open={editing !== null}
        title={editing ? `Edit ${editing.name}` : 'Edit product'}
        onClose={() => setEditing(null)}
      >
        {editing && (
          <ProductForm
            initial={toForm(editing)}
            withStock={false}
            submitLabel="Save changes"
            onCancel={() => setEditing(null)}
            onSubmit={async (values) => {
              const { stock_qty: _ignored, ...rest } = toPayload(values)
              await api.patch(`/api/products/${editing.id}`, rest)
              afterSave()
            }}
          />
        )}
      </Modal>

      <Modal
        open={restocking !== null}
        title={restocking ? `Restock ${restocking.name}` : 'Restock'}
        onClose={() => setRestocking(null)}
      >
        {restocking && (
          <RestockForm
            current={restocking.stock_qty}
            onCancel={() => setRestocking(null)}
            onSubmit={async (qty) => {
              await api.post(`/api/products/${restocking.id}/restock`, { quantity: qty })
              afterSave()
            }}
          />
        )}
      </Modal>
    </div>
  )
}

function ProductForm({
  initial,
  withStock,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  initial: FormValues
  withStock: boolean
  submitLabel: string
  onSubmit: (values: FormValues) => Promise<void>
  onCancel: () => void
}) {
  const [values, setValues] = useState<FormValues>(initial)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  function set<K extends keyof FormValues>(key: K, value: FormValues[K]) {
    setValues((v) => ({ ...v, [key]: value }))
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (!values.sku.trim() || !values.name.trim()) {
      setError('SKU and name are required.')
      return
    }
    if (
      Number(values.wholesale_price) < 0 ||
      Number(values.retail_price) < 0 ||
      Number(values.cost_price) < 0
    ) {
      setError('Prices cannot be negative.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await onSubmit(values)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Save failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="SKU" htmlFor="p-sku">
          <Input id="p-sku" required value={values.sku} onChange={(e) => set('sku', e.target.value)} />
        </Field>
        <Field label="Name" htmlFor="p-name">
          <Input
            id="p-name"
            required
            value={values.name}
            onChange={(e) => set('name', e.target.value)}
          />
        </Field>
        <Field label="Cost price" htmlFor="p-cost" hint="Landed cost per box">
          <Input
            id="p-cost"
            type="number"
            step="0.01"
            min="0"
            value={values.cost_price}
            onChange={(e) => set('cost_price', e.target.value)}
          />
        </Field>
        <Field label="Wholesale price" htmlFor="p-wholesale" hint="Reps sell to accounts at this">
          <Input
            id="p-wholesale"
            type="number"
            step="0.01"
            min="0"
            value={values.wholesale_price}
            onChange={(e) => set('wholesale_price', e.target.value)}
          />
        </Field>
        <Field label="Retail price" htmlFor="p-retail" hint="Storefront / MSRP">
          <Input
            id="p-retail"
            type="number"
            step="0.01"
            min="0"
            value={values.retail_price}
            onChange={(e) => set('retail_price', e.target.value)}
          />
        </Field>
        {withStock && (
          <Field label="Opening stock" htmlFor="p-stock">
            <Input
              id="p-stock"
              type="number"
              min="0"
              value={values.stock_qty}
              onChange={(e) => set('stock_qty', e.target.value)}
            />
          </Field>
        )}
        <Field label="Low-stock threshold" htmlFor="p-thr">
          <Input
            id="p-thr"
            type="number"
            min="0"
            value={values.low_stock_threshold}
            onChange={(e) => set('low_stock_threshold', e.target.value)}
          />
        </Field>
      </div>

      {!withStock && (
        <p className="text-xs text-content-muted">
          Use <span className="font-medium">Restock</span> to change stock on hand.
        </p>
      )}
      {error && <ErrorNote message={error} />}

      <div className="flex justify-end gap-2 pt-1">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={busy}>
          {busy ? 'Saving…' : submitLabel}
        </Button>
      </div>
    </form>
  )
}

function RestockForm({
  current,
  onSubmit,
  onCancel,
}: {
  current: number
  onSubmit: (quantity: number) => Promise<void>
  onCancel: () => void
}) {
  const [qty, setQty] = useState('10')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const parsed = Number(qty)

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (!Number.isFinite(parsed) || parsed <= 0) {
      setError('Enter a quantity greater than zero.')
      return
    }
    setBusy(true)
    setError(null)
    try {
      await onSubmit(Math.floor(parsed))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Restock failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <p className="text-sm text-content-secondary">
        Current stock: <span className="font-medium text-content">{current}</span>
      </p>
      <Field label="Units to add" htmlFor="restock-qty">
        <Input
          id="restock-qty"
          type="number"
          min="1"
          value={qty}
          onChange={(e) => setQty(e.target.value)}
          autoFocus
        />
      </Field>
      {Number.isFinite(parsed) && parsed > 0 && (
        <p className="text-xs text-content-muted">New stock will be {current + Math.floor(parsed)}.</p>
      )}
      {error && <ErrorNote message={error} />}
      <div className="flex justify-end gap-2 pt-1">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={busy}>
          {busy ? 'Adding…' : 'Add stock'}
        </Button>
      </div>
    </form>
  )
}
