import type { ReactNode } from 'react'
import { useEffect } from 'react'

/** A Modal that slides up from the bottom instead of centering - used on
 * mobile for filter panels, where a full center dialog feels heavy for a
 * handful of fields the user will dismiss right back to the list. */
export function BottomSheet({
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
      className="fixed inset-0 z-50 flex items-end bg-black/50"
      onMouseDown={onClose}
    >
      <div
        className="max-h-[80dvh] w-full overflow-y-auto rounded-t-2xl border-t border-border-subtle bg-card pb-[env(safe-area-inset-bottom)] shadow-xl"
        onMouseDown={(e) => e.stopPropagation()}
      >
        <div className="sticky top-0 flex items-center justify-between border-b border-border-subtle bg-card px-5 py-4">
          <h2 className="text-base font-semibold text-content">{title}</h2>
          <button
            onClick={onClose}
            className="flex h-9 w-9 items-center justify-center rounded-md text-content-muted hover:bg-surface hover:text-content"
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
