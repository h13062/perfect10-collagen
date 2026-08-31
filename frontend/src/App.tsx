import { useEffect, useState } from 'react'

/*
 * Sprint 1: scaffold only. This placeholder confirms Tailwind + the design
 * tokens render and that the dev proxy reaches the FastAPI backend.
 * The Login page, Layout, and routing arrive in Sprint 2.
 */
type ApiState = 'checking' | 'ok' | 'unreachable'

function App() {
  const [api, setApi] = useState<ApiState>('checking')

  useEffect(() => {
    fetch('/api/health')
      .then((r) => setApi(r.ok ? 'ok' : 'unreachable'))
      .catch(() => setApi('unreachable'))
  }, [])

  return (
    <div className="min-h-full bg-canvas text-content">
      <div className="mx-auto flex min-h-full max-w-xl flex-col justify-center gap-6 px-6 py-16">
        <div>
          <p className="text-sm font-medium uppercase tracking-widest text-accent">
            Collagen Sales CRM
          </p>
          <h1 className="mt-2 text-3xl font-semibold">Sprint 1 scaffold</h1>
          <p className="mt-2 text-content-secondary">
            Backend, mock data layer, and auth are in place. UI is built in Sprint 2.
          </p>
        </div>

        <div className="rounded-xl border border-border-subtle bg-card p-5">
          <div className="flex items-center justify-between">
            <span className="text-content-secondary">Backend /api/health</span>
            <span
              className={
                api === 'ok'
                  ? 'font-medium text-positive'
                  : api === 'unreachable'
                    ? 'font-medium text-danger'
                    : 'font-medium text-content-muted'
              }
            >
              {api === 'checking' ? 'checking…' : api === 'ok' ? 'reachable' : 'unreachable'}
            </span>
          </div>
          {api === 'unreachable' && (
            <p className="mt-3 text-sm text-content-muted">
              Start the API: <code>uvicorn app.main:app --reload</code> in <code>backend/</code>.
            </p>
          )}
        </div>
      </div>
    </div>
  )
}

export default App
