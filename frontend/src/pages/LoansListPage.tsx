import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { listLoanApplications } from '../api/loans'
import { PAGE_SIZE } from '../api/pagination'
import type { ClientType, LoanApplicationListItem } from '../types'
import { formatFcfa, formatDate, STATUS_LABELS, CLIENT_TYPE_LABELS } from '../lib/formatters'
import { extractErrorMessage } from '../api/client'
import { Alert } from '../components/ui/Alert'
import { TableShell } from '../components/ui/TableShell'
import { Illustration } from '../components/ui/Illustration'

// LOT 2.E — filtres alignés sur le vocabulaire canonique des statuts.
const STATUS_FILTERS = ['', 'en_revue', 'en_attente_validation', 'incomplet', 'suspendu', 'approuve', 'refuse', 'annule']

const CLIENT_FILTERS: { value: '' | ClientType; label: string }[] = [
  { value: '', label: 'Tous les segments' },
  { value: 'personne_physique', label: 'Particuliers' },
  { value: 'personne_morale', label: 'Entreprises' },
]

export function LoansListPage() {
  const [applications, setApplications] = useState<LoanApplicationListItem[]>([])
  const [statusFilter, setStatusFilter] = useState('')
  const [clientType, setClientType] = useState<'' | ClientType>('')
  const [query, setQuery] = useState('')
  const [appliedQuery, setAppliedQuery] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  // LOT 5 — pagination : le total vient de l'en-tête X-Total-Count.
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  useEffect(() => {
    setLoading(true)
    setError(null)
    listLoanApplications(
      {
        status: statusFilter || undefined,
        clientType: clientType || undefined,
        q: appliedQuery || undefined,
      },
      page,
      PAGE_SIZE,
    )
      .then((result) => {
        setApplications(result.items)
        setTotal(result.total)
      })
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [statusFilter, clientType, appliedQuery, page])

  function handleSearch(e: FormEvent) {
    e.preventDefault()
    setPage(1)
    setAppliedQuery(query.trim())
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <h1 className="font-display text-2xl">Demandes de crédit</h1>
        <Link to="/loans/new" className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-4 py-2 rounded-sm text-sm font-medium">Nouvelle demande</Link>
      </div>

      <form onSubmit={handleSearch} className="mb-4 flex flex-wrap gap-2">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Rechercher un client, une entreprise ou un numéro..."
          className="min-w-0 flex-1 basis-48 border border-[var(--color-line)] rounded-sm px-3 py-2 bg-white text-sm focus:outline-none focus:ring-1 focus:ring-[var(--color-charcoal)]"
        />
        <button type="submit" className="border border-[var(--color-charcoal)] px-4 py-2 rounded-sm text-sm">Rechercher</button>
        {appliedQuery && (
          <button type="button" onClick={() => { setQuery(''); setAppliedQuery('') }} className="text-xs text-[var(--color-mineral)] underline">
            Effacer
          </button>
        )}
      </form>

      <div className="mb-3 flex gap-2 flex-wrap">
        {CLIENT_FILTERS.map((filter) => (
          <button
            key={filter.value || 'all-types'}
            onClick={() => { setClientType(filter.value); setPage(1) }}
            className="px-3 py-1.5 rounded-sm text-xs font-medium border"
            style={clientType === filter.value
              ? { backgroundColor: 'var(--color-charcoal)', color: 'var(--color-ivory)', borderColor: 'var(--color-charcoal)' }
              : { borderColor: 'var(--color-line)', color: 'var(--color-mineral)' }}
          >
            {filter.label}
          </button>
        ))}
      </div>

      <div className="mb-6 flex gap-2 flex-wrap">
        {STATUS_FILTERS.map((s) => (
          <button key={s || 'all'} onClick={() => { setStatusFilter(s); setPage(1) }}
            className="px-3 py-1.5 rounded-sm text-xs font-medium border"
            style={statusFilter === s ? { backgroundColor: 'var(--color-charcoal)', color: 'var(--color-ivory)', borderColor: 'var(--color-charcoal)' } : { borderColor: 'var(--color-line)', color: 'var(--color-mineral)' }}>
            {s ? STATUS_LABELS[s] : 'Tous les statuts'}
          </button>
        ))}
      </div>

      {error && <Alert>{error}</Alert>}

      {!loading && applications.length === 0 ? (
        <div className="rounded-sm border border-[var(--color-line)] bg-[var(--color-ivory-raised)] px-4 py-10 text-center text-[var(--color-mineral)]">
          <Illustration
            name="etat-vide-demandes"
            alt=""
            decorative
            className="mx-auto mb-3 h-36 w-36 max-w-full object-contain"
            loading="lazy"
          />
          <p>Aucune demande trouvée.</p>
        </div>
      ) : (
      <TableShell label="Liste des demandes de crédit">
          <thead className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] text-left">
            <tr>
              <th className="px-4 py-2 font-medium">Client</th>
              <th className="px-4 py-2 font-medium">Segment</th>
              <th className="px-4 py-2 font-medium">Montant</th>
              <th className="px-4 py-2 font-medium">Durée</th>
              <th className="px-4 py-2 font-medium">Statut</th>
              <th className="px-4 py-2 font-medium">Soumise le</th>
              <th></th>
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={7} className="px-4 py-6 text-center text-[var(--color-mineral)]">Chargement...</td></tr>}
            {applications.map((a) => (
              <tr key={a.id} className="border-t border-[var(--color-line)] hover:bg-[var(--color-ivory)]">
                <td className="px-4 py-2">
                  <p className="font-medium">{a.customer_name}</p>
                  <p className="text-xs text-[var(--color-mineral)] font-mono-num">{a.customer_number}</p>
                </td>
                <td className="px-4 py-2 text-xs text-[var(--color-mineral)]">{CLIENT_TYPE_LABELS[a.client_type]}</td>
                <td className="px-4 py-2 font-mono-num">{formatFcfa(a.requested_amount_fcfa)}</td>
                <td className="px-4 py-2">{a.duration_months} mois</td>
                <td className="px-4 py-2">{STATUS_LABELS[a.status] ?? a.status}</td>
                <td className="px-4 py-2 text-[var(--color-mineral)]">{formatDate(a.submitted_at)}</td>
                <td className="px-4 py-2 text-right"><Link to={`/loans/${a.id}`} className="underline underline-offset-2">Voir</Link></td>
              </tr>
            ))}
          </tbody>
      </TableShell>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 mt-4">
        <p className="text-xs text-[var(--color-mineral)] font-mono-num">
          {total} demande{total > 1 ? 's' : ''}
        </p>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={page <= 1 || loading}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="border border-[var(--color-line)] px-3 py-1.5 rounded-sm text-xs disabled:opacity-40"
          >
            Précédent
          </button>
          <span className="font-mono-num text-xs text-[var(--color-mineral)]">
            Page {page} / {totalPages}
          </span>
          <button
            type="button"
            disabled={page >= totalPages || loading}
            onClick={() => setPage((p) => p + 1)}
            className="border border-[var(--color-line)] px-3 py-1.5 rounded-sm text-xs disabled:opacity-40"
          >
            Suivant
          </button>
        </div>
      </div>
    </div>
  )
}
