import { useEffect, useState } from 'react'
import type { ComponentType } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../lib/auth'
import { useTheme } from '../lib/theme'
import { Badge } from './ui'
import { ErrorBoundary } from './ErrorBoundary'
import { ScanFab } from './ScanFab'
import { CustomersIcon, DashboardIcon, InventoryIcon, MenuIcon, SalesIcon } from './icons'

const NAV = [
  { to: '/dashboard', label: 'Dashboard' },
  { to: '/customers', label: 'Customers' },
  { to: '/inventory', label: 'Inventory' },
  { to: '/sales', label: 'Sales' },
  { to: '/commissions', label: 'Commissions' },
  { to: '/team', label: 'Team', adminOnly: true },
  { to: '/qr', label: 'My QR' },
]

// The 4 primary tabs on the mobile bottom bar (plus a raised center Scan
// button - see ScanFab). Everything else in NAV moves into the hamburger menu.
const MOBILE_TABS = [
  { to: '/dashboard', label: 'Dashboard', Icon: DashboardIcon },
  { to: '/sales', label: 'Sales', Icon: SalesIcon },
  { to: '/customers', label: 'Customers', Icon: CustomersIcon },
  { to: '/inventory', label: 'Inventory', Icon: InventoryIcon },
]

function ThemeToggle() {
  const { theme, toggle } = useTheme()
  return (
    <button
      onClick={toggle}
      className="min-h-11 rounded-lg border border-border-subtle bg-surface px-3 py-1.5 text-sm text-content-secondary hover:text-content"
      aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
    >
      {theme === 'dark' ? '☾ Dark' : '☀ Light'}
    </button>
  )
}

export function Layout() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)

  // The hamburger panel is a manual toggle, not a route - close it whenever
  // the user actually navigates so it doesn't linger over the next page.
  useEffect(() => setMenuOpen(false), [location.pathname])

  const nav = NAV.filter((item) => !item.adminOnly || user?.role === 'admin')
  const moreNav = nav.filter((item) => !MOBILE_TABS.some((t) => t.to === item.to))

  return (
    <div className="min-h-dvh bg-canvas text-content">
      <div className="mx-auto flex min-h-dvh max-w-6xl">
        {/* Sidebar - md and up */}
        <aside className="hidden w-56 shrink-0 flex-col border-r border-border-subtle bg-surface px-4 py-6 md:flex">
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
          <header className="flex items-center justify-between border-b border-border-subtle bg-surface px-4 py-3 sm:px-5">
            <p className="text-xs font-semibold uppercase tracking-widest text-accent md:hidden">
              Collagen
            </p>
            <div className="hidden md:block" />

            <div className="flex items-center gap-3">
              {/* Desktop: everything inline. Mobile: tucked behind a hamburger. */}
              <div className="hidden items-center gap-3 md:flex">
                <ThemeToggle />
                {user && (
                  <div className="flex items-center gap-2 text-sm">
                    <span className="hidden text-content-secondary lg:inline">{user.name}</span>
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

              <button
                onClick={() => setMenuOpen((v) => !v)}
                aria-label="Open menu"
                aria-expanded={menuOpen}
                className="flex h-11 w-11 items-center justify-center rounded-lg border border-border-subtle bg-surface text-content-secondary md:hidden"
              >
                <MenuIcon className="h-5 w-5" />
              </button>
            </div>
          </header>

          {menuOpen && (
            <div className="border-b border-border-subtle bg-surface px-4 py-3 md:hidden">
              {user && (
                <div className="mb-3 flex items-center gap-2 text-sm">
                  <span className="text-content-secondary">{user.name}</span>
                  <Badge tone={user.role === 'admin' ? 'accent' : 'neutral'}>{user.role}</Badge>
                </div>
              )}
              <nav className="flex flex-col gap-1">
                {moreNav.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    className={({ isActive }) =>
                      `min-h-11 rounded-lg px-3 py-2 text-sm font-medium leading-[1.75rem] transition-colors ${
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
              <div className="mt-3 flex items-center gap-2">
                <ThemeToggle />
                <button
                  onClick={logout}
                  className="min-h-11 rounded-lg border border-border-subtle bg-surface px-3 py-1.5 text-sm text-content-secondary hover:text-content"
                >
                  Sign out
                </button>
              </div>
            </div>
          )}

          <main className="flex-1 px-4 py-6 pb-24 sm:px-5 md:pb-6">
            <ErrorBoundary>
              <Outlet />
            </ErrorBoundary>
          </main>
        </div>
      </div>

      {/* Bottom tab bar - below md */}
      <nav className="fixed inset-x-0 bottom-0 z-30 border-t border-border-subtle bg-surface pb-[env(safe-area-inset-bottom)] md:hidden">
        <div className="relative flex items-stretch justify-around">
          {MOBILE_TABS.slice(0, 2).map(({ to, label, Icon }) => (
            <MobileTab key={to} to={to} label={label} Icon={Icon} />
          ))}
          <div className="w-16 shrink-0" aria-hidden />
          {MOBILE_TABS.slice(2).map(({ to, label, Icon }) => (
            <MobileTab key={to} to={to} label={label} Icon={Icon} />
          ))}
        </div>
        <ScanFab />
      </nav>
    </div>
  )
}

function MobileTab({
  to,
  label,
  Icon,
}: {
  to: string
  label: string
  Icon: ComponentType<{ className?: string }>
}) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        `flex min-h-11 flex-1 flex-col items-center justify-center gap-0.5 py-2 text-[11px] ${
          isActive ? 'text-accent' : 'text-content-secondary'
        }`
      }
    >
      <Icon className="h-5 w-5" />
      {label}
    </NavLink>
  )
}
