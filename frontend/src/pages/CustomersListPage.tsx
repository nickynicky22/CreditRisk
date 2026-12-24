import { useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { listCustomers } from '../api/customers'
import { PAGE_SIZE } from '../api/pagination'
import type { ClientType, Customer } from '../types'
import { formatDate, CLIENT_TYPE_LABELS } from '../lib/formatters'
import { extractErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { Alert } from '../components/ui/Alert'
import { TableShell } from '../components/ui/TableShell'
import { Illustration } from '../components/ui/Illustration'

const CLIENT_FILTERS: { value: '' | ClientType; label: string }[] = [
  { value: '', label: 'Tous' },
  { value: 'personne_physique', label: 'Particuliers' },
  { value: 'personne_morale', label: 'Entreprises' },
]

export function CustomersListPage() {
  const { canWrite } = useAuth()
  const [customers, setCustomers] = useState<Customer[]>([])
  const [query, setQuery] = useState('')
  const [clientType, setClientType] = useState<'' | ClientType>('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  // LOT 5 — pagination : total lu dans l'en-tête X-Total-Count.
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE))

  function load(q?: string, type?: ClientType, targetPage = 1) {
    setLoading(true)
    setError(null)
    setPage(targetPage)
    listCustomers(q, type, targetPage, PAGE_SIZE)
      .then((result) => {
        setCustomers(result.items)
        setTotal(result.total)
      })
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false))
  }

  useEffect(() => { load() }, [])

  function handleSearch(e: FormEvent) {
    e.preventDefault()
    load(query || undefined, clientType || undefined, 1)
  }

  function selectType(type: '' | ClientType) {
    setClientType(type)
    load(query || undefined, type || undefined, 1)
  }

  function displayName(c: Customer): string {
    return c.client_type === 'personne_morale' ? (c.company_name ?? '—') : `${c.first_name ?? ''} ${c.last_name ?? ''}`.trim()
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <div className="flex items-center justify-between mb-6">
        <h1 className="font-display text-2xl text-[var(--color-charcoal)]">Clients</h1>
        {canWrite && (
          <Link to="/customers/new" className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-4 py-2 rounded-sm text-sm font-medium">
            Nouveau client
          </Link>
        )}
      </div>

      <div className="mb-4 flex gap-2 flex-wrap">
        {CLIENT_FILTERS.map((filter) => (
          <button
            key={filter.value || 'all-types'}
            onClick={() => selectType(filter.value)}
            className="px-3 py-1.5 rounded-sm text-xs font-medium border"
            style={clientType === filter.value
              ? { backgroundColor: 'var(--color-charcoal)', color: 'var(--color-ivory)', borderColor: 'var(--color-charcoal)' }
              : { borderColor: 'var(--color-line)', color: 'var(--color-mineral)' }}
          >
            {filter.label}
          </button>
        ))}
      </div>

      <form onSubmit={handleSearch} className="mb-6 flex gap-2">
        <input
          value={query} onChange={(e) => setQuery(e.target.value)}
          placeholder="Rechercher par nom, entreprise ou numéro client..."
          className="flex-1 border border-[var(--color-line)] rounded-sm px-3 py-2 bg-white focus:outline-none focus:ring-1 focus:ring-[var(--color-charcoal)]"
        />
        <button type="submit" className="border border-[var(--color-charcoal)] text-[var(--color-charcoal)] px-4 py-2 rounded-sm text-sm">
          Rechercher
        </button>
      </form>

      {error && <Alert>{error}</Alert>}

      {!loading && customers.length === 0 ? (
        <div className="rounded-sm border border-[var(--color-line)] bg-[var(--color-ivory-raised)] px-4 py-10 text-center text-[var(--color-mineral)]">
          <Illustration
            name="etat-vide-clients"
            alt=""
            decorative
            className="mx-auto mb-3 h-36 w-36 max-w-full object-contain"
            loading="lazy"
          />
          <p>Aucun client trouvé.</p>
        </div>
      ) : (
      <TableShell label="Liste des clients">
          <thead className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] text-left">
            <tr>
              <th className="px-4 py-2 font-medium">N° Client</th>
              <th className="px-4 py-2 font-medium">Nom / Raison sociale</th>
              <th className="px-4 py-2 font-medium">Type</th>
              <th className="px-4 py-2 font-medium">Téléphone</th>
              <th className="px-4 py-2 font-medium">Conformité</th>
              <th className="px-4 py-2 font-medium">Ajouté le</th>
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={6} className="px-4 py-6 text-center text-[var(--color-mineral)]">Chargement...</td></tr>}
            {customers.map((c) => (
              <tr key={c.id} className="border-t border-[var(--color-line)] hover:bg-[var(--color-ivory)]">
                <td className="px-4 py-2 font-mono-num">
                  <Link to={`/customers/${c.id}`} className="underline underline-offset-2">{c.customer_number}</Link>
                </td>
                <td className="px-4 py-2">{displayName(c)}</td>
                <td className="px-4 py-2 text-xs text-[var(--color-mineral)]">{CLIENT_TYPE_LABELS[c.client_type]}</td>
                <td className="px-4 py-2 font-mono-num">{c.phone_primary}</td>
                <td className="px-4 py-2 text-xs">{c.compliance_status}</td>
                <td className="px-4 py-2 text-[var(--color-mineral)]">{formatDate(c.created_at)}</td>
              </tr>
            ))}
          </tbody>
      </TableShell>
      )}

      <div className="flex flex-wrap items-center justify-between gap-3 mt-4">
        <p className="text-xs text-[var(--color-mineral)] font-mono-num">
          {total} client{total > 1 ? 's' : ''}
        </p>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={page <= 1 || loading}
            onClick={() => load(query || undefined, clientType || undefined, page - 1)}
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
            onClick={() => load(query || undefined, clientType || undefined, page + 1)}
            className="border border-[var(--color-line)] px-3 py-1.5 rounded-sm text-xs disabled:opacity-40"
          >
            Suivant
          </button>
        </div>
      </div>
    </div>
  )
}
