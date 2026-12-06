import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import { ProtectedRoute } from './components/ProtectedRoute'
import { Layout } from './components/Layout'
import { LoginPage } from './pages/LoginPage'
import { DashboardPage } from './pages/DashboardPage'
import { CustomersListPage } from './pages/CustomersListPage'
import { CustomerNewPage } from './pages/CustomerNewPage'
import { CustomerDetailPage } from './pages/CustomerDetailPage'
import { AdminUsersPage } from './pages/AdminUsersPage'
import { ReportsPage } from './pages/ReportsPage'
import { LoanNewPage } from './pages/LoanNewPage'
import { LoansListPage } from './pages/LoansListPage'
import { LoanDetailPage } from './pages/LoanDetailPage'
import { MethodPage } from './pages/MethodPage'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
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
            <Route path="/admin/users" element={<AdminUsersPage />} />
            <Route path="/methodologie" element={<MethodPage />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
