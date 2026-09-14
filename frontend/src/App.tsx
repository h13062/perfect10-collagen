import { lazy, Suspense } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { ProtectedRoute } from './components/ProtectedRoute'
import { Spinner } from './components/ui'
import { LoginPage } from './pages/LoginPage'
import { CustomersPage } from './pages/CustomersPage'
import { InventoryPage } from './pages/InventoryPage'
import { SalesPage } from './pages/SalesPage'
import { TeamPage } from './pages/TeamPage'
import { MyQrPage } from './pages/MyQrPage'
import { RepQrPage } from './pages/RepQrPage'
import { RepRedirectPage } from './pages/RepRedirectPage'

// Chart-heavy pages (recharts) are split out of the initial bundle.
const DashboardPage = lazy(() =>
  import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })),
)
const CommissionsPage = lazy(() =>
  import('./pages/CommissionsPage').then((m) => ({ default: m.CommissionsPage })),
)
// The QR decode fallback (@zxing/browser + @zxing/library) is sizeable and
// only ever needed on this one route - keep it out of the initial bundle too.
const ScanPage = lazy(() => import('./pages/ScanPage').then((m) => ({ default: m.ScanPage })))

function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />

      <Route
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route
          path="/dashboard"
          element={
            <Suspense fallback={<Spinner />}>
              <DashboardPage />
            </Suspense>
          }
        />
        <Route path="/customers" element={<CustomersPage />} />
        <Route path="/inventory" element={<InventoryPage />} />
        <Route path="/sales" element={<SalesPage />} />
        <Route
          path="/team"
          element={
            <ProtectedRoute requireAdmin>
              <TeamPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/team/:repId/qr"
          element={
            <ProtectedRoute requireAdmin>
              <RepQrPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/commissions"
          element={
            <Suspense fallback={<Spinner />}>
              <CommissionsPage />
            </Suspense>
          }
        />
        <Route path="/qr" element={<MyQrPage />} />
        {/* /r/:repId is the URL encoded inside a rep's QR - deep-links to Sales */}
        <Route path="/r/:repId" element={<RepRedirectPage />} />
      </Route>

      {/* Full-viewport camera UI - deliberately outside <Layout>'s sidebar/nav chrome */}
      <Route
        path="/scan"
        element={
          <ProtectedRoute>
            <Suspense fallback={<Spinner />}>
              <ScanPage />
            </Suspense>
          </ProtectedRoute>
        }
      />

      <Route path="/" element={<Navigate to="/dashboard" replace />} />
      <Route path="*" element={<Navigate to="/dashboard" replace />} />
    </Routes>
  )
}

export default App
