import { useEffect, useState, type FormEvent } from 'react'
import { createUser, listUserSessions, listUsers, resetUserPassword } from '../api/users'
import { extractErrorMessage } from '../api/client'
import { PAGE_SIZE } from '../api/pagination'
import { useAuth } from '../context/AuthContext'
import type { Role, User, UserSession } from '../types'
import { formatDate } from '../lib/formatters'
import { Alert } from '../components/ui/Alert'

const ROLES: Role[] = [
  'admin', 'analyst', 'supervisor', 'pme_director', 'credit_committee',
  'back_office', 'compliance_officer', 'auditor', 'risques', 'controle_interne', 'direction',
]

const AGENCY_ROLES: Role[] = ['supervisor', 'back_office']

export function AdminUsersPage() {
  const { isAdmin } = useAuth()
  const [users, setUsers] = useState<User[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const [form, setForm] = useState({
    full_name: '', email: '', password: '', role: 'analyst' as Role, agency: '',
  })

  const [sessionsFor, setSessionsFor] = useState<User | null>(null)
  const [sessions, setSessions] = useState<UserSession[]>([])
  const [sessionsLoading, setSessionsLoading] = useState(false)
  const [resetFor, setResetFor] = useState<User | null>(null)
  const [newPassword, setNewPassword] = useState('')
  const [resetNotice, setResetNotice] = useState<string | null>(null)

  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  function load(targetPage = page) {
    setLoading(true)
    setError(null)
    listUsers(targetPage, PAGE_SIZE)
      .then((result) => {
        setUsers(result.items)
        setTotal(result.total)
        setPage(targetPage)
      })
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load(1) }, [])

  async function handleShowSessions(user: User) {
    setSessionsFor(user)
    setResetFor(null)
    setSessionsLoading(true)
    setSessions([])
    setError(null)
    try {
      setSessions(await listUserSessions(user.id))
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setSessionsLoading(false)
    }
  }

  async function handleResetPassword(e: FormEvent) {
    e.preventDefault()
    if (!resetFor) return
    setSubmitting(true)
    setError(null)
    setResetNotice(null)
    try {
      const result = await resetUserPassword(resetFor.id, newPassword)
      setResetNotice(
        `Mot de passe réinitialisé pour ${resetFor.email}. ${result.revoked_sessions} session(s) révoquée(s).`,
      )
      setNewPassword('')
      setResetFor(null)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  async function handleCreate(e: FormEvent) {
    e.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      await createUser({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        password: form.password,
        role: form.role,
        agency: AGENCY_ROLES.includes(form.role) ? form.agency.trim() : undefined,
      })
      setForm({ full_name: '', email: '', password: '', role: 'analyst', agency: '' })
      load(1)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  if (!isAdmin) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
        <h1 className="font-display text-2xl mb-4">Comptes</h1>
        <p className="text-sm text-[var(--color-mineral)]">
          Accès réservé aux administrateurs. L'administration gère les comptes et ne consulte pas les dossiers.
        </p>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <h1 className="font-display text-2xl mb-2">Comptes</h1>
      <p className="text-sm text-[var(--color-mineral)] mb-6">
        Création et consultation des comptes. Vous pouvez voir les sessions actives et réinitialiser un mot de passe.
      </p>

      <form onSubmit={handleCreate} className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6 mb-8">
        <h2 className="font-display text-lg mb-4">Créer un compte</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="full_name">Nom complet</label>
            <input id="full_name" required minLength={2} value={form.full_name}
              onChange={(e) => setForm({ ...form, full_name: e.target.value })}
              className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white" />
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="email">Email</label>
            <input id="email" type="email" required value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
              className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white" />
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="password">Mot de passe</label>
            <input id="password" type="password" required minLength={12} value={form.password}
              onChange={(e) => setForm({ ...form, password: e.target.value })}
              className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white" />
            <p className="text-[11px] text-[var(--color-mineral)] mt-1">12 caractères minimum.</p>
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="role">Rôle</label>
            <select id="role" value={form.role}
              onChange={(e) => setForm({ ...form, role: e.target.value as Role })}
              className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white">
              {ROLES.map((role) => <option key={role} value={role}>{role}</option>)}
            </select>
          </div>
          {AGENCY_ROLES.includes(form.role) && (
            <div className="md:col-span-2">
              <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="agency">Agence</label>
              <input id="agency" required value={form.agency}
                onChange={(e) => setForm({ ...form, agency: e.target.value })}
                className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white" />
            </div>
          )}
        </div>
        {error && <Alert className="mt-4">{error}</Alert>}
        <button type="submit" disabled={submitting}
          className="mt-5 bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-4 py-2 rounded-sm text-sm font-medium disabled:opacity-40">
          {submitting ? 'Création...' : 'Créer le compte'}
        </button>
      </form>

      <div className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] text-left">
            <tr>
              <th className="px-4 py-2 font-medium">Nom</th>
              <th className="px-4 py-2 font-medium">Email</th>
              <th className="px-4 py-2 font-medium">Rôle</th>
              <th className="px-4 py-2 font-medium">Agence</th>
              <th className="px-4 py-2 font-medium">MFA</th>
              <th className="px-4 py-2 font-medium">Créé le</th>
              <th className="px-4 py-2 font-medium">Actions</th>
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={7} className="px-4 py-6 text-center text-[var(--color-mineral)]">Chargement...</td></tr>}
            {!loading && users.length === 0 && (
              <tr><td colSpan={7} className="px-4 py-6 text-center text-[var(--color-mineral)]">Aucun compte.</td></tr>
            )}
            {users.map((user) => (
              <tr key={user.id} className="border-t border-[var(--color-line)]">
                <td className="px-4 py-2">{user.full_name}</td>
                <td className="px-4 py-2">{user.email}</td>
                <td className="px-4 py-2 text-xs">{user.role}</td>
                <td className="px-4 py-2 text-xs text-[var(--color-mineral)]">{user.agency || '—'}</td>
                <td className="px-4 py-2 text-xs">{user.mfa_enabled ? 'activée' : 'non'}</td>
                <td className="px-4 py-2 text-xs text-[var(--color-mineral)]">{formatDate(user.created_at)}</td>
                <td className="px-4 py-2 text-xs whitespace-nowrap">
                  <button type="button" onClick={() => handleShowSessions(user)}
                    className="underline underline-offset-2 mr-3">Sessions</button>
                  <button type="button" onClick={() => { setResetFor(user); setSessionsFor(null); setResetNotice(null) }}
                    className="underline underline-offset-2">Mot de passe</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {sessionsFor && (
        <section className="mt-6 bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
          <div className="flex items-center justify-between gap-3 mb-3">
            <h2 className="font-display text-lg">Sessions actives — {sessionsFor.email}</h2>
            <button type="button" onClick={() => setSessionsFor(null)} className="text-xs underline underline-offset-2">Fermer</button>
          </div>
          {sessionsLoading ? (
            <p role="status" className="text-sm text-[var(--color-mineral)]">Chargement...</p>
          ) : sessions.length === 0 ? (
            <p className="text-sm text-[var(--color-mineral)]">Aucune session active.</p>
          ) : (
            <ul className="text-sm space-y-2">
              {sessions.map((session) => (
                <li key={session.id} className="flex flex-wrap justify-between gap-2 border-t border-[var(--color-line)] pt-2">
                  <span>Dernière activité : {session.last_seen_at ? formatDate(session.last_seen_at) : '—'}</span>
                  <span className="text-xs text-[var(--color-mineral)]">Expire : {formatDate(session.expires_at)}</span>
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      {resetFor && (
        <form onSubmit={handleResetPassword} className="mt-6 bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
          <div className="flex items-center justify-between gap-3 mb-3">
            <h2 className="font-display text-lg">Réinitialiser — {resetFor.email}</h2>
            <button type="button" onClick={() => setResetFor(null)} className="text-xs underline underline-offset-2">Annuler</button>
          </div>
          <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="reset-password">Nouveau mot de passe</label>
          <input id="reset-password" type="password" required minLength={12} value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white" />
          <p className="text-[11px] text-[var(--color-mineral)] mt-1">12 caractères minimum. Toutes les sessions du compte seront fermées.</p>
          <button type="submit" disabled={submitting}
            className="mt-4 bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-4 py-2 rounded-sm text-sm font-medium disabled:opacity-40">
            {submitting ? 'Réinitialisation...' : 'Réinitialiser le mot de passe'}
          </button>
        </form>
      )}

      {resetNotice && <Alert variant="success" className="mt-4">{resetNotice}</Alert>}

      <div className="flex items-center justify-between mt-4">
        <p className="text-xs text-[var(--color-mineral)] font-mono-num">{total} compte{total > 1 ? 's' : ''}</p>
        <div className="flex items-center gap-2">
          <button type="button" disabled={page <= 1 || loading} onClick={() => load(page - 1)}
            className="border border-[var(--color-line)] px-3 py-1.5 rounded-sm text-xs disabled:opacity-40">Précédent</button>
          <span className="font-mono-num text-xs text-[var(--color-mineral)]">Page {page} / {totalPages}</span>
          <button type="button" disabled={page >= totalPages || loading} onClick={() => load(page + 1)}
            className="border border-[var(--color-line)] px-3 py-1.5 rounded-sm text-xs disabled:opacity-40">Suivant</button>
        </div>
      </div>
    </div>
  )
}
