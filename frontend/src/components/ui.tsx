import type {
  ButtonHTMLAttributes,
  InputHTMLAttributes,
  ReactNode,
  SelectHTMLAttributes,
  TextareaHTMLAttributes,
} from 'react'
import { useEffect } from 'react'
import { Link } from 'react-router-dom'
import type { LinkProps } from 'react-router-dom'

// --------------------------------------------------------------------------- //
// Button
// --------------------------------------------------------------------------- //
type Variant = 'primary' | 'secondary' | 'danger' | 'ghost'

const buttonVariants: Record<Variant, string> = {
  primary: 'bg-accent text-accent-contrast hover:bg-accent-hover',
  secondary:
    'border border-border-subtle bg-surface text-content hover:border-content-muted',
  danger: 'bg-danger text-white hover:opacity-90',
  ghost: 'text-content-secondary hover:text-content hover:bg-card',
}

// min-h-11 (44px) meets the touch-target minimum on phones; md: and up drops
// back to the tighter desktop sizing driven by the px-3.5/py-2 padding alone.
const buttonBase =
  'inline-flex min-h-11 items-center justify-center gap-2 rounded-lg px-3.5 py-2 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 md:min-h-0'

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant
}

export function Button({ variant = 'primary', className = '', ...props }: ButtonProps) {
  return (
    <button className={`${buttonBase} ${buttonVariants[variant]} ${className}`} {...props} />
  )
}

/** Same visual treatment as Button, but a router <Link> - for actions that navigate. */
export function LinkButton({
  variant = 'secondary',
  className = '',
  ...props
}: LinkProps & { variant?: Variant }) {
  return <Link className={`${buttonBase} ${buttonVariants[variant]} ${className}`} {...props} />
}

// --------------------------------------------------------------------------- //
// Form fields
// --------------------------------------------------------------------------- //
const controlClass =
  'w-full rounded-lg border border-border-subtle bg-surface px-3 py-2 text-sm text-content outline-none placeholder:text-content-muted focus:border-accent'

export function Field({
  label,
  htmlFor,
  error,
  hint,
  children,
}: {
  label: string
  htmlFor?: string
  error?: string
  hint?: string
  children: ReactNode
}) {
  return (
    <label htmlFor={htmlFor} className="block">
      <span className="mb-1 block text-sm font-medium text-content-secondary">{label}</span>
      {children}
      {hint && !error && <span className="mt-1 block text-xs text-content-muted">{hint}</span>}
      {error && <span className="mt-1 block text-xs text-danger">{error}</span>}
    </label>
  )
}

export function Input({ className = '', ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={`${controlClass} ${className}`} {...props} />
}

export function Textarea({
  className = '',
  ...props
}: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={`${controlClass} ${className}`} {...props} />
}

export function Select({
  className = '',
  children,
  ...props
}: SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select className={`${controlClass} ${className}`} {...props}>
      {children}
    </select>
  )
}

// --------------------------------------------------------------------------- //
// Card
// --------------------------------------------------------------------------- //
export function Card({
  children,
  className = '',
}: {
  children: ReactNode
  className?: string
}) {
  return (
    <div
      className={`rounded-xl border border-border-subtle bg-card p-5 ${className}`}
    >
      {children}
    </div>
  )
}

// --------------------------------------------------------------------------- //
// Badge
// --------------------------------------------------------------------------- //
type Tone = 'neutral' | 'positive' | 'warning' | 'danger' | 'accent'

const badgeTones: Record<Tone, string> = {
  neutral: 'bg-surface text-content-secondary border-border-subtle',
  positive: 'bg-positive/15 text-positive border-positive/30',
  warning: 'bg-warning/15 text-warning border-warning/30',
  danger: 'bg-danger/15 text-danger border-danger/30',
  accent: 'bg-accent/15 text-accent border-accent/30',
}

export function Badge({ tone = 'neutral', children }: { tone?: Tone; children: ReactNode }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2 py-0.5 text-xs font-medium ${badgeTones[tone]}`}
    >
      {children}
    </span>
  )
}

// --------------------------------------------------------------------------- //
// Spinner / states
// --------------------------------------------------------------------------- //
export function Spinner({ label = 'Loading…' }: { label?: string }) {
  return (
    <div className="flex items-center gap-3 py-10 text-content-secondary">
      <span className="size-4 animate-spin rounded-full border-2 border-content-muted border-t-accent" />
      {label}
    </div>
  )
}

export function EmptyState({ title, hint }: { title: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-dashed border-border-subtle px-4 py-10 text-center">
      <p className="text-content-secondary">{title}</p>
      {hint && <p className="mt-1 text-sm text-content-muted">{hint}</p>}
    </div>
  )
}

export function ErrorNote({ message }: { message: string }) {
  return (
    <div className="rounded-lg border border-danger/30 bg-danger/10 px-3 py-2 text-sm text-danger">
      {message}
    </div>
  )
}

// --------------------------------------------------------------------------- //
// Modal
// --------------------------------------------------------------------------- //
export function Modal({
  open,
  title,
  onClose,
  children,
}: {
  open: boolean
  title: string
  onClose: () => void
  children: ReactNode
}) {
  useEffect(() => {
    if (!open) return
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose()
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [open, onClose])

  if (!open) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-black/50 p-4 sm:p-8"
      onMouseDown={onClose}
    >
      <div
        className="mt-8 w-full max-w-lg rounded-xl border border-border-subtle bg-card shadow-xl"
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between border-b border-border-subtle px-5 py-4">
          <h2 className="text-base font-semibold text-content">{title}</h2>
          <button
            onClick={onClose}
            className="rounded-md px-2 py-1 text-content-muted hover:bg-surface hover:text-content"
            aria-label="Close"
          >
            ✕
          </button>
        </div>
        <div className="px-5 py-5">{children}</div>
      </div>
    </div>
  )
}

// --------------------------------------------------------------------------- //
// Table
// --------------------------------------------------------------------------- //
export function Table({ head, children }: { head: ReactNode; children: ReactNode }) {
  return (
    <div className="overflow-x-auto rounded-xl border border-border-subtle">
      <table className="w-full min-w-[640px] border-collapse text-sm">
        <thead className="bg-surface text-left text-xs uppercase tracking-wide text-content-muted">
          {head}
        </thead>
        <tbody className="divide-y divide-border-subtle">{children}</tbody>
      </table>
    </div>
  )
}

export function Th({ children, className = '' }: { children?: ReactNode; className?: string }) {
  return <th className={`px-4 py-3 font-medium ${className}`}>{children}</th>
}

export function Td({ children, className = '' }: { children?: ReactNode; className?: string }) {
  return <td className={`px-4 py-3 text-content ${className}`}>{children}</td>
}
