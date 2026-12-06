import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

const baseNavItems: { to: string; label: string; end?: boolean }[] = [
  { to: '/', label: 'Tableau de bord', end: true },
  { to: '/customers', label: 'Clients' },
  { to: '/loans', label: 'Demandes' },
  { to: '/methodologie', label: 'Méthode' },
]

export function Layout() {
  const { role, logout } = useAuth()
  const navigate = useNavigate()
  // Le back-office n'a pas accès au reporting ; l'administration ne voit que les comptes.
  const navItems = [
    ...baseNavItems,
    ...(role && role !== 'back_office' ? [{ to: '/reports', label: 'Rapports' }] : []),
    ...(role === 'admin' ? [{ to: '/admin/users', label: 'Comptes' }] : []),
  ]

  async function handleLogout() {
    // LOT 1 : la déconnexion efface le cookie de session côté serveur.
    await logout()
    navigate('/login')
  }

  return (
    <div className="min-h-screen bg-[var(--color-ivory)]">
      <header className="border-b border-[var(--color-line)] bg-[var(--color-ivory-raised)]">
        <div className="max-w-5xl mx-auto px-10 py-5 flex items-center justify-between">
          <div>
            <p className="font-display text-lg leading-tight">CreditRisk AI</p>
            <p className="text-[0.65rem] font-mono-num uppercase tracking-widest text-[var(--color-mineral)]">
              Analyse de risque de crédit
            </p>
          </div>

          <nav className="flex items-center gap-6">
            {navItems.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `text-sm font-mono-num uppercase tracking-wide pb-1 border-b-2 transition-colors ${
                    isActive
                      ? 'border-[var(--color-charcoal)] text-[var(--color-charcoal)]'
                      : 'border-transparent text-[var(--color-mineral)] hover:text-[var(--color-charcoal)]'
                  }`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-4">
            <span className="text-[0.65rem] font-mono-num uppercase tracking-widest text-[var(--color-mineral)]">
              {role}
            </span>
            <button
              onClick={handleLogout}
              className="text-xs underline underline-offset-2 text-[var(--color-mineral)] hover:text-[var(--color-charcoal)]"
            >
              Déconnexion
            </button>
          </div>
        </div>
      </header>

      <main>
        <Outlet />
      </main>
    </div>
  )
}
