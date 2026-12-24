import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { Illustration } from './ui/Illustration'
import { getUnreadCount } from '../api/notifications'
import { extractErrorMessage } from '../api/client'

const baseNavItems: { to: string; label: string; end?: boolean }[] = [
  { to: '/', label: 'Tableau de bord', end: true },
  { to: '/customers', label: 'Clients' },
  { to: '/loans', label: 'Demandes' },
  { to: '/methodologie', label: 'Méthode' },
]

export function Layout() {
  const { role, isDemo, demoMode, logout, resetDemo } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [menuOpen, setMenuOpen] = useState(false)
  const [unread, setUnread] = useState(0)
  const [demoMessage, setDemoMessage] = useState<string | null>(null)
  const [demoError, setDemoError] = useState<string | null>(null)
  const [demoBusy, setDemoBusy] = useState(false)
  // Incrémenté après une réinitialisation : remonte la page courante pour
  // recharger immédiatement les données fictives d'origine.
  const [pageKey, setPageKey] = useState(0)

  // Le compteur se rafraîchit à chaque changement de page, sans interrogation
  // périodique : une seule requête légère par navigation.
  useEffect(() => {
    getUnreadCount()
      .then(setUnread)
      .catch(() => setUnread(0))
  }, [location.pathname, pageKey])

  // Le back-office n'a pas accès au reporting ; l'administration ne voit que les comptes.
  // En démonstration, la gestion du compte réel et des comptes admin est masquée
  // (et refusée côté serveur).
  const navItems = [
    ...baseNavItems,
    ...(role && role !== 'back_office' ? [{ to: '/reports', label: 'Rapports' }] : []),
    { to: '/notifications', label: unread > 0 ? `Notifications (${unread})` : 'Notifications' },
    ...(role === 'admin' && !isDemo ? [{ to: '/admin/users', label: 'Comptes' }] : []),
    ...(isDemo ? [] : [{ to: '/compte', label: 'Mon compte' }]),
  ]

  async function handleLogout() {
    // Déconnexion réelle ou sortie de démonstration (révocation + suppression du schéma).
    await logout()
    navigate('/login')
  }

  async function handleResetDemo() {
    if (
      !window.confirm(
        'Réinitialiser les données de démonstration ? Toutes vos modifications seront perdues.',
      )
    ) {
      return
    }
    setDemoBusy(true)
    setDemoError(null)
    setDemoMessage(null)
    try {
      const message = await resetDemo()
      setDemoMessage(message)
      setMenuOpen(false)
      navigate('/', { replace: true })
      setPageKey((key) => key + 1)
    } catch (err) {
      setDemoError(extractErrorMessage(err))
    } finally {
      setDemoBusy(false)
    }
  }

  const linkClass = (isActive: boolean) =>
    `flex min-h-9 items-center border-b-2 pb-1 text-sm font-mono-num uppercase tracking-wide transition-colors ${
      isActive
        ? 'border-[var(--color-trust-green)] text-[var(--color-trust-green)]'
        : 'border-transparent text-[var(--color-mineral)] hover:text-[var(--color-charcoal)]'
    }`

  return (
    <div className="min-h-screen bg-[var(--color-ivory)]">
      <a href="#contenu" className="skip-link">Aller au contenu</a>

      {isDemo && (
        <section
          aria-label="Information sur le mode démonstration"
          className="border-b border-[var(--color-terracotta)] bg-[var(--color-charcoal)] text-[var(--color-ivory)]"
        >
          <div className="mx-auto max-w-5xl px-4 py-3 sm:px-6 md:px-10">
            <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between sm:gap-6">
              <div className="min-w-0">
                <p className="inline-flex items-center border-l-2 border-[var(--color-terracotta)] bg-white/10 px-2.5 py-1 font-mono-num text-[0.7rem] font-semibold uppercase tracking-[0.16em]">
                  {demoMode === 'account' ? 'Compte démo' : 'Mode démo libre'}
                </p>
                <p className="mt-2 text-xs leading-relaxed text-[var(--color-ivory)]/85 sm:text-sm">
                  {demoMode === 'account'
                    ? 'Vous utilisez un compte de démonstration. Les données affichées sont fictives.'
                    : 'Vous explorez cette application sans compte. Vos modifications sont temporaires.'}
                </p>
              </div>
              <div className="flex shrink-0 flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={handleResetDemo}
                  disabled={demoBusy}
                  className="inline-flex min-h-9 items-center justify-center rounded-sm border border-white/35 px-3 py-2 text-xs font-medium transition-colors hover:bg-white/10 disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {demoBusy ? 'Réinitialisation...' : 'Réinitialiser la démo'}
                </button>
                <button
                  type="button"
                  onClick={handleLogout}
                  className="inline-flex min-h-9 items-center justify-center rounded-sm bg-[var(--color-ivory)] px-3 py-2 text-xs font-medium text-[var(--color-charcoal)] transition-opacity hover:opacity-90"
                >
                  Quitter la démonstration
                </button>
              </div>
            </div>
            {(demoMessage || demoError) && (
              <div className="mt-3 space-y-1">
                {demoMessage && (
                  <p
                    role="status"
                    aria-live="polite"
                    className="border-l-2 border-[var(--color-trust-green-light)] pl-2 text-xs text-[var(--color-ivory)]"
                  >
                    {demoMessage}
                  </p>
                )}
                {demoError && (
                  <p
                    role="alert"
                    className="border-l-2 border-[var(--color-terracotta)] pl-2 text-xs text-[var(--color-ivory)]"
                  >
                    {demoError}
                  </p>
                )}
              </div>
            )}
          </div>
        </section>
      )}

      <header className="border-b border-[var(--color-line)] bg-[var(--color-ivory-raised)]">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-4 sm:px-6 md:px-10 md:py-5">
          <Link to="/" className="min-w-0 shrink-0" aria-label="CreditRisk — retour au tableau de bord">
            <Illustration
              name="logo-creditrisk"
              alt="CreditRisk — analyse de risque de crédit"
              className="h-14 w-auto max-w-[9.5rem] object-contain sm:h-16 sm:max-w-[11rem]"
              loading="eager"
            />
          </Link>

          <nav aria-label="Navigation principale" className="hidden items-center gap-6 md:flex">
            {navItems.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => linkClass(isActive)}>
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="flex items-center gap-3 sm:gap-4">
            {!isDemo && (
              <>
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
              </>
            )}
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
        <Outlet key={pageKey} />
      </main>
    </div>
  )
}
