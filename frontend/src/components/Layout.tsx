import { NavLink, Outlet } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import { useTheme } from '../lib/theme'
import { Badge } from './ui'
import { ErrorBoundary } from './ErrorBoundary'

const NAV = [
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/customers', label: 'Customers' },
  { to: '/inventory', label: 'Inventory' },
  { to: '/sales', label: 'Sales' },
  { to: '/commissions', label: 'Commissions' },
  { to: '/team', label: 'Team', adminOnly: true },
]

function ThemeToggle() {
  const { theme, toggle } = useTheme()
  return (
    <button
      onClick={toggle}
      className="rounded-lg border border-border-subtle bg-surface px-3 py-1.5 text-sm text-content-secondary hover:text-content"
      aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
    >
      {theme === 'dark' ? '☾ Dark' : '☀ Light'}
    </button>
  )
}

export function Layout() {
  const { user, logout } = useAuth()
  const nav = NAV.filter((item) => !item.adminOnly || user?.role === 'admin')

  return (
    <div className="min-h-dvh bg-canvas text-content">
      <div className="mx-auto flex min-h-dvh max-w-6xl">
        {/* Sidebar */}
        <aside className="hidden w-56 shrink-0 flex-col border-r border-border-subtle bg-surface px-4 py-6 sm:flex">
          <div className="px-2">
            <p className="text-xs font-semibold uppercase tracking-widest text-accent">
              Collagen
            </p>
            <p className="text-sm font-semibold">Sales CRM</p>
          </div>
          <nav className="mt-8 flex flex-col gap-1">
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-card text-content'
                      : 'text-content-secondary hover:bg-card hover:text-content'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>
        </aside>

        {/* Main column */}
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex items-center justify-between border-b border-border-subtle bg-surface px-5 py-3">
            {/* mobile nav */}
            <nav className="flex gap-1 sm:hidden">
              {nav.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={({ isActive }) =>
                    `rounded-md px-2.5 py-1.5 text-sm ${
                      isActive ? 'bg-card text-content' : 'text-content-secondary'
                    }`
                  }
                >
                  {item.label}
                </NavLink>
              ))}
            </nav>
            <div className="hidden sm:block" />

            <div className="flex items-center gap-3">
              <ThemeToggle />
              {user && (
                <div className="flex items-center gap-2 text-sm">
                  <span className="hidden text-content-secondary md:inline">{user.name}</span>
                  <Badge tone={user.role === 'admin' ? 'accent' : 'neutral'}>{user.role}</Badge>
                </div>
              )}
              <button
                onClick={logout}
                className="rounded-lg border border-border-subtle bg-surface px-3 py-1.5 text-sm text-content-secondary hover:text-content"
              >
                Sign out
              </button>
            </div>
          </header>

          <main className="flex-1 px-5 py-6">
            <ErrorBoundary>
              <Outlet />
            </ErrorBoundary>
          </main>
        </div>
      </div>
    </div>
  )
}
