import { useCallback, useState } from 'react'
import type { FormEvent } from 'react'
import { api } from '../lib/api'
import { useAuth } from '../lib/auth'
import { useResource } from '../lib/useResource'
import type { Profile, Role } from '../types'
import {
  Badge,
  Button,
  EmptyState,
  ErrorNote,
  Field,
  Input,
  LinkButton,
  Modal,
  Select,
  Spinner,
  Table,
  Td,
  Th,
} from '../components/ui'

interface FormValues {
  name: string
  email: string
  role: Role
  password: string
}

export function TeamPage() {
  const { user } = useAuth()
  const [includeInactive, setIncludeInactive] = useState(false)

  const fetchTeam = useCallback(
    () => api.get<Profile[]>('/api/profiles', { include_inactive: includeInactive }),
    [includeInactive],
  )
  const team = useResource(fetchTeam)

  const [creating, setCreating] = useState(false)
  const [editing, setEditing] = useState<Profile | null>(null)

  function afterSave() {
    setCreating(false)
    setEditing(null)
    team.reload()
  }

  async function deactivate(p: Profile) {
    if (!window.confirm(`Deactivate ${p.name}? They keep their sales history but can't sign in.`))
      return
    try {
      await api.delete(`/api/profiles/${p.id}`)
      team.reload()
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Could not deactivate.')
    }
  }

  async function reactivate(p: Profile) {
    await api.patch(`/api/profiles/${p.id}`, { is_active: true })
    team.reload()
  }

  const [generating, setGenerating] = useState<string | null>(null)

  async function generateDemoSales(p: Profile) {
    if (
      !window.confirm(
        `Generate ~3 months of random demo sales for ${p.name}? This changes inventory and reports.`,
      )
    )
      return
    setGenerating(p.id)
    try {
      const res = await api.post<{ created: number }>('/api/dev/generate-sales', {
        rep_id: p.id,
        months: 3,
      })
      alert(`Added ${res.created} demo sale line items for ${p.name}.`)
    } catch (err) {
      alert(err instanceof Error ? err.message : 'Could not generate demo sales.')
    } finally {
      setGenerating(null)
    }
  }

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">Team</h1>
          <p className="text-sm text-content-secondary">
            {team.data ? `${team.data.length} shown` : ' '}
          </p>
        </div>
        <Button onClick={() => setCreating(true)}>+ Add person</Button>
      </div>

      <label className="flex items-center gap-2 text-sm text-content-secondary">
        <input
          type="checkbox"
          checked={includeInactive}
          onChange={(e) => setIncludeInactive(e.target.checked)}
        />
        Show deactivated
      </label>

      {team.error && <ErrorNote message={team.error} />}
      {team.loading && !team.data ? (
        <Spinner />
      ) : !team.data || team.data.length === 0 ? (
        <EmptyState title="No team members." />
      ) : (
        <Table
          head={
            <tr>
              <Th>Name</Th>
              <Th>Email</Th>
              <Th>Role</Th>
              <Th>Status</Th>
              <Th className="text-right">Actions</Th>
            </tr>
          }
        >
          {team.data.map((p) => (
            <tr key={p.id} className={p.is_active ? '' : 'opacity-60'}>
              <Td className="font-medium">
                {p.name}
                {p.id === user?.id && <span className="ml-2 text-xs text-content-muted">(you)</span>}
              </Td>
              <Td className="text-content-secondary">{p.email}</Td>
              <Td>
                <Badge tone={p.role === 'admin' ? 'accent' : 'neutral'}>{p.role}</Badge>
              </Td>
              <Td>
                {p.is_active ? (
                  <Badge tone="positive">Active</Badge>
                ) : (
                  <Badge tone="danger">Deactivated</Badge>
                )}
              </Td>
              <Td>
                <div className="flex justify-end gap-2">
                  {p.role === 'rep' && p.is_active && (
                    <>
                      <LinkButton variant="ghost" to={`/team/${p.id}/qr`}>
                        Show QR
                      </LinkButton>
                      <Button
                        variant="ghost"
                        disabled={generating === p.id}
                        onClick={() => generateDemoSales(p)}
                      >
                        {generating === p.id ? 'Generating…' : 'Demo sales'}
                      </Button>
                    </>
                  )}
                  <Button variant="secondary" onClick={() => setEditing(p)}>
                    Edit
                  </Button>
                  {p.is_active ? (
                    <Button
                      variant="ghost"
                      disabled={p.id === user?.id}
                      onClick={() => deactivate(p)}
                    >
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

      <Modal open={creating} title="Add person" onClose={() => setCreating(false)}>
        <PersonForm
          mode="create"
          initial={{ name: '', email: '', role: 'rep', password: '' }}
          onCancel={() => setCreating(false)}
          onSubmit={async (v) => {
            await api.post('/api/profiles', {
              name: v.name.trim(),
              email: v.email.trim(),
              role: v.role,
              password: v.password,
            })
            afterSave()
          }}
        />
      </Modal>

      <Modal
        open={editing !== null}
        title={editing ? `Edit ${editing.name}` : 'Edit person'}
        onClose={() => setEditing(null)}
      >
        {editing && (
          <PersonForm
            mode="edit"
            initial={{ name: editing.name, email: editing.email, role: editing.role, password: '' }}
            onCancel={() => setEditing(null)}
            onSubmit={async (v) => {
              const body: Record<string, unknown> = {
                name: v.name.trim(),
                email: v.email.trim(),
                role: v.role,
              }
              if (v.password) body.password = v.password
              await api.patch(`/api/profiles/${editing.id}`, body)
              afterSave()
            }}
          />
        )}
      </Modal>
    </div>
  )
}

function PersonForm({
  mode,
  initial,
  onSubmit,
  onCancel,
}: {
  mode: 'create' | 'edit'
  initial: FormValues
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
    if (!values.name.trim() || !values.email.trim()) {
      setError('Name and email are required.')
      return
    }
    if (mode === 'create' && values.password.length < 6) {
      setError('Password must be at least 6 characters.')
      return
    }
    if (mode === 'edit' && values.password && values.password.length < 6) {
      setError('New password must be at least 6 characters.')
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
      <Field label="Name" htmlFor="t-name">
        <Input id="t-name" required value={values.name} onChange={(e) => set('name', e.target.value)} />
      </Field>
      <Field label="Email" htmlFor="t-email">
        <Input
          id="t-email"
          type="email"
          required
          value={values.email}
          onChange={(e) => set('email', e.target.value)}
        />
      </Field>
      <Field label="Role" htmlFor="t-role">
        <Select id="t-role" value={values.role} onChange={(e) => set('role', e.target.value as Role)}>
          <option value="rep">Rep</option>
          <option value="admin">Admin</option>
        </Select>
      </Field>
      <Field
        label={mode === 'create' ? 'Password' : 'New password'}
        htmlFor="t-pw"
        hint={mode === 'edit' ? 'Leave blank to keep the current password.' : undefined}
      >
        <Input
          id="t-pw"
          type="password"
          autoComplete="new-password"
          value={values.password}
          onChange={(e) => set('password', e.target.value)}
        />
      </Field>

      {error && <ErrorNote message={error} />}

      <div className="flex justify-end gap-2 pt-1">
        <Button type="button" variant="secondary" onClick={onCancel}>
          Cancel
        </Button>
        <Button type="submit" disabled={busy}>
          {busy ? 'Saving…' : mode === 'create' ? 'Add person' : 'Save changes'}
        </Button>
      </div>
    </form>
  )
}
