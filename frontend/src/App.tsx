import { lazy, Suspense } from 'react'
import { BrowserRouter, Navigate, Routes, Route } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ProtectedRoute } from './components/ProtectedRoute'
import { Layout } from './components/Layout'
import { LoginPage } from './pages/LoginPage'
import { NotFoundPage } from './pages/NotFoundPage'

// Découpage par page : le navigateur ne charge le code d'un écran qu'à l'ouverture.
const DashboardPage = lazy(() => import('./pages/DashboardPage').then((m) => ({ default: m.DashboardPage })))
const CustomersListPage = lazy(() => import('./pages/CustomersListPage').then((m) => ({ default: m.CustomersListPage })))
const CustomerNewPage = lazy(() => import('./pages/CustomerNewPage').then((m) => ({ default: m.CustomerNewPage })))
const CustomerDetailPage = lazy(() => import('./pages/CustomerDetailPage').then((m) => ({ default: m.CustomerDetailPage })))
const LoansListPage = lazy(() => import('./pages/LoansListPage').then((m) => ({ default: m.LoansListPage })))
const LoanNewPage = lazy(() => import('./pages/LoanNewPage').then((m) => ({ default: m.LoanNewPage })))
const LoanDetailPage = lazy(() => import('./pages/LoanDetailPage').then((m) => ({ default: m.LoanDetailPage })))
const ReportsPage = lazy(() => import('./pages/ReportsPage').then((m) => ({ default: m.ReportsPage })))
const AdminUsersPage = lazy(() => import('./pages/AdminUsersPage').then((m) => ({ default: m.AdminUsersPage })))
const MethodPage = lazy(() => import('./pages/MethodPage').then((m) => ({ default: m.MethodPage })))
const NotificationsPage = lazy(() => import('./pages/NotificationsPage').then((m) => ({ default: m.NotificationsPage })))
const AccountPage = lazy(() => import('./pages/AccountPage').then((m) => ({ default: m.AccountPage })))

/** Routes réservées aux comptes réels : en démo, retour au tableau de bord. */
function RealAccountOnly({ children }: { children: React.ReactNode }) {
  const { isDemo } = useAuth()
  if (isDemo) return <Navigate to="/" replace />
  return <>{children}</>
}

function PageLoading() {
  return (
    <p role="status" className="px-4 py-12 text-sm text-[var(--color-mineral)] sm:px-6 md:px-10">
      Chargement de la page...
    </p>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Suspense fallback={<PageLoading />}>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="*" element={<NotFoundPage />} />
            <Route
              element={
                <ProtectedRoute>
                  <Layout />
                </ProtectedRoute>
              }
            >
              <Route path="/" element={<DashboardPage />} />
              <Route path="/customers" element={<CustomersListPage />} />
              <Route path="/customers/new" element={<CustomerNewPage />} />
              <Route path="/customers/:id" element={<CustomerDetailPage />} />
              <Route path="/loans" element={<LoansListPage />} />
              <Route path="/loans/new" element={<LoanNewPage />} />
              <Route path="/loans/:id" element={<LoanDetailPage />} />
              <Route path="/reports" element={<ReportsPage />} />
              <Route path="/admin/users" element={<RealAccountOnly><AdminUsersPage /></RealAccountOnly>} />
              <Route path="/methodologie" element={<MethodPage />} />
              <Route path="/notifications" element={<NotificationsPage />} />
              <Route path="/compte" element={<RealAccountOnly><AccountPage /></RealAccountOnly>} />
            </Route>
          </Routes>
        </Suspense>
      </AuthProvider>
    </BrowserRouter>
  )
}
