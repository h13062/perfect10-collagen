import { useCallback, useMemo, useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '../lib/api'
import { useResource } from '../lib/useResource'
import type { Customer, Profile } from '../types'
import { BottomSheet } from '../components/BottomSheet'
import {
  Badge,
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
  Textarea,
  Th,
} from '../components/ui'

interface FormValues {
  name: string
  email: string
  phone: string
  assigned_rep_id: string
  notes: string
}

const EMPTY: FormValues = { name: '', email: '', phone: '', assigned_rep_id: '', notes: '' }

function toForm(c: Customer): FormValues {
  return {
    name: c.name,
    email: c.email ?? '',
    phone: c.phone ?? '',
    assigned_rep_id: c.assigned_rep_id ?? '',
    notes: c.notes ?? '',
  }
}

/** Trim strings; empty optional fields become null; empty rep becomes null. */
function toPayload(v: FormValues) {
  return {
    name: v.name.trim(),
    email: v.email.trim() || null,
    phone: v.phone.trim() || null,
    assigned_rep_id: v.assigned_rep_id || null,
    notes: v.notes.trim() || null,
  }
}

export function CustomersPage() {
  const [search, setSearch] = useState('')
  const [includeInactive, setIncludeInactive] = useState(false)

  const fetchCustomers = useCallback(
    () =>
      api.get<Customer[]>('/api/customers', {
        search: search.trim() || undefined,
        include_inactive: includeInactive,
      }),
    [search, includeInactive],
  )
  const fetchReps = useCallback(() => api.get<Profile[]>('/api/profiles/reps'), [])

  const customers = useResource(fetchCustomers)
  const reps = useResource(fetchReps)

  const repName = useMemo(() => {
    const map = new Map((reps.data ?? []).map((r) => [r.id, r.name]))
    return (id: string | null) => (id ? (map.get(id) ?? 'Unknown rep') : 'Unassigned')
  }, [reps.data])

  const [editing, setEditing] = useState<Customer | null>(null)
  const [creating, setCreating] = useState(false)
  const [filtersOpen, setFiltersOpen] = useState(false)
  const activeFilterCount = (search.trim() ? 1 : 0) + (includeInactive ? 1 : 0)

  function afterSave() {
    setCreating(false)
    setEditing(null)
    customers.reload()
  }

  async function deactivate(c: Customer) {
    if (!window.confirm(`Deactivate ${c.name}? Their sales history is kept.`)) return
    await api.delete(`/api/customers/${c.id}`)
    customers.reload()
  }

  async function reactivate(c: Customer) {
    await api.patch(`/api/customers/${c.id}`, { is_active: true })
    customers.reload()
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Customers</h1>
          <p className="text-sm text-content-secondary">
            {customers.data ? `${customers.data.length} shown` : ' '}
          </p>
        </div>
        <Button onClick={() => setCreating(true)}>+ Add customer</Button>
      </div>

      {/* Desktop: inline filters. Mobile: a button that opens a bottom sheet. */}
      <div className="hidden items-center gap-3 md:flex">
        <CustomerFilterFields
          search={search}
          onSearch={setSearch}
          includeInactive={includeInactive}
          onIncludeInactive={setIncludeInactive}
        />
      </div>
      <div className="md:hidden">
        <Button variant="secondary" onClick={() => setFiltersOpen(true)}>
          Filters{activeFilterCount > 0 ? ` (${activeFilterCount})` : ''}
        </Button>
      </div>

      {customers.error && <ErrorNote message={customers.error} />}
      {customers.loading && !customers.data ? (
        <Spinner />
      ) : !customers.data || customers.data.length === 0 ? (
        <EmptyState title="No customers match." hint="Try clearing the search or add one." />
      ) : (
        <>
          {/* Mobile: stacked cards */}
          <div className="space-y-3 md:hidden">
            {customers.data.map((c) => (
              <Card key={c.id} className={c.is_active ? '' : 'opacity-60'}>
                <div className="flex items-start justify-between gap-2">
                  <p className="font-medium">{c.name}</p>
                  {c.is_active ? (
                    <Badge tone="positive">Active</Badge>
                  ) : (
                    <Badge tone="danger">Inactive</Badge>
                  )}
                </div>
                <p className="mt-1 text-sm text-content-secondary">{c.email ?? '—'}</p>
                {c.phone && <p className="text-sm text-content-muted">{c.phone}</p>}
                <p className="mt-1 text-sm text-content-secondary">
                  Rep: {repName(c.assigned_rep_id)}
                </p>
                <div className="mt-3 flex gap-2">
                  <Button variant="secondary" className="flex-1" onClick={() => setEditing(c)}>
                    Edit
                  </Button>
                  {c.is_active ? (
                    <Button variant="ghost" className="flex-1" onClick={() => deactivate(c)}>
                      Deactivate
                    </Button>
                  ) : (
                    <Button variant="ghost" className="flex-1" onClick={() => reactivate(c)}>
                      Reactivate
                    </Button>
                  )}
                </div>
              </Card>
            ))}
          </div>

          {/* Desktop: table */}
          <div className="hidden md:block">
            <Table
              head={
                <tr>
                  <Th>Name</Th>
                  <Th>Contact</Th>
                  <Th>Assigned rep</Th>
                  <Th>Status</Th>
                  <Th className="text-right">Actions</Th>
                </tr>
              }
            >
              {customers.data.map((c) => (
                <tr key={c.id} className={c.is_active ? '' : 'opacity-60'}>
                  <Td className="font-medium">{c.name}</Td>
                  <Td className="text-content-secondary">
                    <div>{c.email ?? '—'}</div>
                    <div className="text-xs text-content-muted">{c.phone ?? ''}</div>
                  </Td>
                  <Td className="text-content-secondary">{repName(c.assigned_rep_id)}</Td>
                  <Td>
                    {c.is_active ? (
                      <Badge tone="positive">Active</Badge>
                    ) : (
                      <Badge tone="danger">Inactive</Badge>
                    )}
                  </Td>
                  <Td>
                    <div className="flex justify-end gap-2">
                      <Button variant="secondary" onClick={() => setEditing(c)}>
                        Edit
                      </Button>
                      {c.is_active ? (
                        <Button variant="ghost" onClick={() => deactivate(c)}>
                          Deactivate
                        </Button>
                      ) : (
                        <Button variant="ghost" onClick={() => reactivate(c)}>
                          Reactivate
                        </Button>
                      )}
                    </div>
                  </Td>
                </tr>
              ))}
            </Table>
          </div>
        </>
      )}

      <BottomSheet open={filtersOpen} title="Filters" onClose={() => setFiltersOpen(false)}>
        <div className="space-y-4">
          <CustomerFilterFields
            search={search}
            onSearch={setSearch}
            includeInactive={includeInactive}
            onIncludeInactive={setIncludeInactive}
            stacked
          />
          <Button className="w-full" onClick={() => setFiltersOpen(false)}>
            Show results
          </Button>
        </div>
      </BottomSheet>

      <Modal open={creating} title="Add customer" onClose={() => setCreating(false)}>
        <CustomerForm
          reps={reps.data ?? []}
          initial={EMPTY}
          submitLabel="Create customer"
          onCancel={() => setCreating(false)}
          onSubmit={async (values) => {
            await api.post('/api/customers', toPayload(values))
            afterSave()
          }}
        />
      </Modal>

      <Modal
        open={editing !== null}
        title={editing ? `Edit ${editing.name}` : 'Edit customer'}
        onClose={() => setEditing(null)}
      >
        {editing && (
          <CustomerForm
            reps={reps.data ?? []}
            initial={toForm(editing)}
            submitLabel="Save changes"
            onCancel={() => setEditing(null)}
            onSubmit={async (values) => {
              await api.patch(`/api/customers/${editing.id}`, toPayload(values))
              afterSave()
            }}
          />
        )}
      </Modal>
    </div>
  )
}

function CustomerFilterFields({
  search,
  onSearch,
  includeInactive,
  onIncludeInactive,
  stacked = false,
}: {
  search: string
  onSearch: (v: string) => void
  includeInactive: boolean
  onIncludeInactive: (v: boolean) => void
  stacked?: boolean
}) {
  return (
    <>
      <Input
        placeholder="Search name or email…"
        value={search}
        onChange={(e) => onSearch(e.target.value)}
        className={stacked ? undefined : 'max-w-xs'}
      />
      <label className="flex items-center gap-2 text-sm text-content-secondary">
        <input
          type="checkbox"
          checked={includeInactive}
          onChange={(e) => onIncludeInactive(e.target.checked)}
        />
        Show inactive
      </label>
    </>
  )
}

function CustomerForm({
  reps,
  initial,
  submitLabel,
  onSubmit,
  onCancel,
}: {
  reps: Profile[]
  initial: FormValues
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
    if (!values.name.trim()) {
      setError('Name is required.')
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
      <Field label="Name" htmlFor="c-name">
        <Input
          id="c-name"
          required
          value={values.name}
          onChange={(e) => set('name', e.target.value)}
        />
      </Field>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Email" htmlFor="c-email">
          <Input
            id="c-email"
            type="email"
            value={values.email}
            onChange={(e) => set('email', e.target.value)}
          />
        </Field>
        <Field label="Phone" htmlFor="c-phone">
          <Input
            id="c-phone"
            value={values.phone}
            onChange={(e) => set('phone', e.target.value)}
          />
        </Field>
      </div>
      <Field label="Assigned rep" htmlFor="c-rep">
        <Select
          id="c-rep"
          value={values.assigned_rep_id}
          onChange={(e) => set('assigned_rep_id', e.target.value)}
        >
          <option value="">Unassigned</option>
          {reps.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
            </option>
          ))}
        </Select>
      </Field>
      <Field label="Notes" htmlFor="c-notes">
        <Textarea
          id="c-notes"
          rows={3}
          value={values.notes}
          onChange={(e) => set('notes', e.target.value)}
        />
      </Field>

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
