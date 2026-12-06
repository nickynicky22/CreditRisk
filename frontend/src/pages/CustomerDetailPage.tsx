import { useEffect, useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router-dom'
import { exportCustomer, getCustomer, listCustomerDocuments, uploadCustomerDocument } from '../api/customers'
import { extractErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'
import type { CustomerDetail, DocumentAttachment } from '../types'
import { CLIENT_TYPE_LABELS, SEGMENT_LABELS, formatDate } from '../lib/formatters'

const DOCUMENT_TYPES = [
  'cni', 'passeport', 'titre_sejour', 'justificatif_domicile', 'bulletin_salaire',
  'releve_bancaire', 'contrat_travail', 'avis_imposition', 'photo', 'autre',
]

const DOCUMENT_STATUS: Record<string, string> = {
  recu: 'Reçu', verifie: 'Vérifié', rejete: 'Rejeté', expire: 'Expiré',
}

const KNOWLEDGE_STATUS: Record<string, string> = {
  conformes: 'Conformes', a_complement: 'À compléter', bloquant: 'Bloquant',
}

function displayName(customer: CustomerDetail): string {
  return customer.client_type === 'personne_morale'
    ? (customer.company_name ?? '—')
    : `${customer.first_name ?? ''} ${customer.last_name ?? ''}`.trim() || '—'
}

export function CustomerDetailPage() {
  const { id } = useParams<{ id: string }>()
  const { canWrite, role } = useAuth()
  const canExport = role === 'compliance_officer' || role === 'auditor'

  const [customer, setCustomer] = useState<CustomerDetail | null>(null)
  const [documents, setDocuments] = useState<DocumentAttachment[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [exporting, setExporting] = useState(false)

  const [documentType, setDocumentType] = useState('cni')
  const [expiryDate, setExpiryDate] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [uploadNotice, setUploadNotice] = useState<string | null>(null)

  function loadDocuments(customerId: string) {
    listCustomerDocuments(customerId)
      .then(setDocuments)
      .catch((err) => setError(extractErrorMessage(err)))
  }

  useEffect(() => {
    if (!id) return
    setLoading(true)
    setError(null)
    getCustomer(id)
      .then((result) => {
        setCustomer(result)
        loadDocuments(result.id)
      })
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [id])

  async function handleUpload(e: FormEvent) {
    e.preventDefault()
    if (!customer || !file) return
    setUploading(true)
    setUploadError(null)
    setUploadNotice(null)
    try {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('document_type', documentType)
      if (expiryDate) formData.append('expiry_date', expiryDate)
      await uploadCustomerDocument(customer.id, formData)
      setUploadNotice('Pièce déposée. Elle reste « Reçu » jusqu’à sa vérification.')
      setFile(null)
      setExpiryDate('')
      loadDocuments(customer.id)
    } catch (err) {
      setUploadError(extractErrorMessage(err))
    } finally {
      setUploading(false)
    }
  }

  async function handleExport() {
    if (!customer) return
    setExporting(true)
    setError(null)
    try {
      const blob = await exportCustomer(customer.id)
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `dossier-${customer.customer_number}.json`
      link.click()
      URL.revokeObjectURL(url)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setExporting(false)
    }
  }

  if (loading) return <div className="px-10 py-12 text-sm text-[var(--color-mineral)]">Chargement...</div>
  if (!customer) {
    return (
      <div className="px-10 py-12 max-w-3xl mx-auto">
        <p className="text-sm" style={{ color: 'var(--color-risk-tres-eleve)' }}>{error ?? 'Client introuvable.'}</p>
        <Link to="/customers" className="text-sm underline mt-4 inline-block">Retour aux clients</Link>
      </div>
    )
  }

  return (
    <div className="px-10 py-12 max-w-5xl mx-auto">
      <Link to="/customers" className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] hover:text-[var(--color-charcoal)]">
        ← Clients
      </Link>

      <div className="flex items-start justify-between gap-6 mt-4 mb-8">
        <div>
          <p className="text-[0.65rem] font-mono-num uppercase tracking-widest text-[var(--color-mineral)]">{customer.customer_number}</p>
          <h1 className="font-display text-2xl mt-1">{displayName(customer)}</h1>
          <p className="text-sm text-[var(--color-mineral)] mt-1">
            {CLIENT_TYPE_LABELS[customer.client_type]} · {SEGMENT_LABELS[customer.segment]}
          </p>
        </div>
        <div className="flex items-center gap-3 shrink-0">
          {canWrite && (
            <Link to={`/loans/new?customerId=${customer.id}`}
              className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-4 py-2 rounded-sm text-sm font-medium">
              Nouvelle demande
            </Link>
          )}
          {canExport && (
            <button type="button" onClick={handleExport} disabled={exporting}
              className="border border-[var(--color-charcoal)] px-4 py-2 rounded-sm text-sm disabled:opacity-40">
              {exporting ? 'Export...' : 'Exporter le dossier'}
            </button>
          )}
        </div>
      </div>

      {error && <p className="text-sm mb-4" style={{ color: 'var(--color-risk-tres-eleve)' }}>{error}</p>}

      <div className="editorial-rule pt-8 mb-8 grid grid-cols-2 md:grid-cols-4 gap-6">
        <div>
          <p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Conformité</p>
          <p className="text-sm">{customer.compliance_status}</p>
        </div>
        <div>
          <p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Connaissance client</p>
          <p className="text-sm">{KNOWLEDGE_STATUS[customer.client_knowledge_status] ?? customer.client_knowledge_status}</p>
        </div>
        <div>
          <p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Agence</p>
          <p className="text-sm">{customer.agency ?? '—'}</p>
        </div>
        <div>
          <p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Créé le</p>
          <p className="text-sm">{formatDate(customer.created_at)}</p>
        </div>
        {customer.client_type === 'personne_morale' && (
          <>
            <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">RCCM</p><p className="text-sm">{customer.rccm_number ?? '—'}</p></div>
            <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">NIF / DGI</p><p className="text-sm">{customer.tax_id_dgi ?? '—'}</p></div>
            <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Forme juridique</p><p className="text-sm">{customer.legal_form ?? '—'}</p></div>
            <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Effectif</p><p className="text-sm">{customer.employee_count ?? '—'}</p></div>
          </>
        )}
      </div>

      <section className="mb-10">
        <h2 className="font-display text-lg mb-4">Pièces justificatives</h2>
        <div className="border border-[var(--color-line)] rounded-sm overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] text-left">
              <tr>
                <th className="px-4 py-2 font-medium">Type</th>
                <th className="px-4 py-2 font-medium">Fichier</th>
                <th className="px-4 py-2 font-medium">Statut</th>
                <th className="px-4 py-2 font-medium">Expiration</th>
              </tr>
            </thead>
            <tbody>
              {documents.length === 0 && (
                <tr><td colSpan={4} className="px-4 py-5 text-center text-[var(--color-mineral)]">Aucune pièce déposée.</td></tr>
              )}
              {documents.map((doc) => (
                <tr key={doc.id} className="border-t border-[var(--color-line)]">
                  <td className="px-4 py-2">{doc.document_type}</td>
                  <td className="px-4 py-2 text-xs break-all">{doc.file_name}</td>
                  <td className="px-4 py-2">
                    <span className="text-xs" style={{ color: doc.is_expired ? 'var(--color-terracotta)' : undefined }}>
                      {DOCUMENT_STATUS[doc.status] ?? doc.status}
                      {doc.is_expired ? ' (expirée)' : ''}
                    </span>
                  </td>
                  <td className="px-4 py-2 text-xs text-[var(--color-mineral)]">{doc.expiry_date ? formatDate(doc.expiry_date) : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="text-[11px] text-[var(--color-mineral)] mt-2">
          Le chemin de stockage du fichier n'est pas exposé dans cette vue. La vérification d'une pièce est une action distincte, non proposée ici.
        </p>
      </section>

      {canWrite && (
        <section className="editorial-rule pt-8">
          <h2 className="font-display text-lg mb-2">Déposer une pièce</h2>
          <p className="text-xs text-[var(--color-mineral)] mb-4">PDF, JPEG ou PNG, 5 Mo maximum.</p>
          <form onSubmit={handleUpload} className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="doc-type">Type</label>
              <select id="doc-type" value={documentType} onChange={(e) => setDocumentType(e.target.value)}
                className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white">
                {DOCUMENT_TYPES.map((type) => <option key={type} value={type}>{type}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="doc-expiry">Expiration (optionnel)</label>
              <input id="doc-expiry" type="date" value={expiryDate} onChange={(e) => setExpiryDate(e.target.value)}
                className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white" />
            </div>
            <div>
              <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="doc-file">Fichier</label>
              <input id="doc-file" type="file" required accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                className="w-full text-xs" />
            </div>
            <div className="md:col-span-3">
              {uploadError && <p className="text-sm mb-3" style={{ color: 'var(--color-risk-tres-eleve)' }}>{uploadError}</p>}
              {uploadNotice && <p className="text-sm mb-3" style={{ color: 'var(--color-trust-green)' }}>{uploadNotice}</p>}
              <button type="submit" disabled={uploading || !file}
                className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-4 py-2 rounded-sm text-sm font-medium disabled:opacity-40">
                {uploading ? 'Dépôt...' : 'Déposer la pièce'}
              </button>
            </div>
          </form>
        </section>
      )}
    </div>
  )
}
