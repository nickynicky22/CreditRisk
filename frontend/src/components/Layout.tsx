import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { getUnreadCount } from '../api/notifications'

const baseNavItems: { to: string; label: string; end?: boolean }[] = [
  { to: '/', label: 'Tableau de bord', end: true },
  { to: '/customers', label: 'Clients' },
  { to: '/loans', label: 'Demandes' },
  { to: '/methodologie', label: 'Méthode' },
]

export function Layout() {
  const { role, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const [unread, setUnread] = useState(0)

  // Le compteur se rafraîchit à chaque changement de page, sans interrogation
  // périodique : une seule requête légère par navigation.
  useEffect(() => {
    getUnreadCount()
      .then(setUnread)
      .catch(() => setUnread(0))
  }, [location.pathname])

  // Le back-office n'a pas accès au reporting ; l'administration ne voit que les comptes.
  const navItems = [
    ...baseNavItems,
    ...(role && role !== 'back_office' ? [{ to: '/reports', label: 'Rapports' }] : []),
    { to: '/notifications', label: unread > 0 ? `Notifications (${unread})` : 'Notifications' },
    ...(role === 'admin' ? [{ to: '/admin/users', label: 'Comptes' }] : []),
    { to: '/compte', label: 'Mon compte' },
  ]

  async function handleLogout() {
    // LOT 1 : la déconnexion efface le cookie de session côté serveur.
    await logout()
    navigate('/login')
  }

  const linkClass = (isActive: boolean) =>
    `flex min-h-9 items-center border-b-2 pb-1 text-sm font-mono-num uppercase tracking-wide transition-colors ${
      isActive
        ? 'border-[var(--color-charcoal)] text-[var(--color-charcoal)]'
        : 'border-transparent text-[var(--color-mineral)] hover:text-[var(--color-charcoal)]'
    }`

  return (
    <div className="min-h-screen bg-[var(--color-ivory)]">
      <a href="#contenu" className="skip-link">Aller au contenu</a>
      <header className="border-b border-[var(--color-line)] bg-[var(--color-ivory-raised)]">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6 md:px-10 md:py-5">
          <div className="min-w-0">
            <p className="font-display text-lg leading-tight">CreditRisk AI</p>
            <p className="text-[0.7rem] font-mono-num uppercase tracking-widest text-[var(--color-mineral)]">
              Analyse de risque de crédit
            </p>
          </div>

          <nav aria-label="Navigation principale" className="hidden items-center gap-6 md:flex">
            {navItems.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => linkClass(isActive)}>
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-3 sm:gap-4">
            <span className="hidden text-[0.7rem] font-mono-num uppercase tracking-widest text-[var(--color-mineral)] sm:inline">
              {role}
            </span>
            <button
              type="button"
              onClick={handleLogout}
              className="min-h-9 text-xs underline underline-offset-2 text-[var(--color-mineral)] hover:text-[var(--color-charcoal)]"
            >
              Déconnexion
            </button>
            <button
              type="button"
              className="inline-flex min-h-9 min-w-9 items-center justify-center rounded-sm border border-[var(--color-line)] px-2 md:hidden"
              aria-expanded={menuOpen}
              aria-controls="menu-mobile"
              aria-label={menuOpen ? 'Fermer le menu' : 'Ouvrir le menu'}
              onClick={() => setMenuOpen((open) => !open)}
            >
              <span aria-hidden="true" className="font-mono-num text-sm">{menuOpen ? '✕' : '☰'}</span>
            </button>
          </div>
        </div>

        {menuOpen && (
          <nav
            id="menu-mobile"
            aria-label="Navigation mobile"
            className="border-t border-[var(--color-line)] px-4 pb-4 sm:px-6 md:hidden"
          >
            <ul className="flex flex-col">
              {navItems.map((item) => (
                <li key={item.to} className="border-b border-[var(--color-line)] last:border-b-0">
                  <NavLink
                    to={item.to}
                    end={item.end}
                    onClick={() => setMenuOpen(false)}
                    className={({ isActive }) => `${linkClass(isActive)} border-b-0 py-3`}
                  >
                    {item.label}
                  </NavLink>
                </li>
              ))}
            </ul>
          </nav>
        )}
      </header>

      <main id="contenu">
        <Outlet />
      </main>
    </div>
  )
}
