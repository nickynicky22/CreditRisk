import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { approveDerogation, createDerogation, listDerogations, type Derogation } from '../api/governance'
import { extractErrorMessage } from '../api/client'
import { useAuth } from '../context/AuthContext'

const REQUEST_ROLES = ['analyst', 'supervisor', 'pme_director', 'credit_committee', 'risques']
const APPROVE_ROLES = ['supervisor', 'credit_committee', 'risques']
const OPEN_STATUSES = ['en_analyse', 'en_revue', 'en_attente_validation']

const STATUS_LABELS: Record<string, string> = {
  en_attente: 'En attente', approuvee: 'Approuvée', refusee: 'Refusée',
}

interface Props {
  applicationId: string
  applicationStatus: string
  dtiBeforePercent: number | null
}

export function DerogationsPanel({ applicationId, applicationStatus, dtiBeforePercent }: Props) {
  const { role } = useAuth()
  const canRequest = role !== null && REQUEST_ROLES.includes(role)
  const canApprove = role !== null && APPROVE_ROLES.includes(role)
  const canRequestNow = canRequest && OPEN_STATUSES.includes(applicationStatus)

  const [derogations, setDerogations] = useState<Derogation[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [ruleCode, setRuleCode] = useState('')
  const [reason, setReason] = useState('')
  const [dtiAfter, setDtiAfter] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [approveReasons, setApproveReasons] = useState<Record<string, string>>({})
  const [approvingId, setApprovingId] = useState<string | null>(null)

  const load = useCallback(() => {
    setLoading(true)
    listDerogations(applicationId)
      .then(setDerogations)
      .catch((err) => setError(extractErrorMessage(err)))
      .finally(() => setLoading(false))
  }, [applicationId])

  useEffect(() => { load() }, [load])

  async function handleCreate(e: FormEvent) {
    e.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      await createDerogation({
        loan_application_id: applicationId,
        rule_code: ruleCode.trim(),
        reason: reason.trim(),
        dti_after_percent: Number(dtiAfter),
      })
      setRuleCode(''); setReason(''); setDtiAfter('')
      load()
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  async function handleApprove(derogation: Derogation) {
    setApprovingId(derogation.id)
    setError(null)
    try {
      await approveDerogation(derogation.id, approveReasons[derogation.id])
      load()
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setApprovingId(null)
    }
  }

  return (
    <section className="editorial-rule pt-8 mb-8">
      <h2 className="font-display text-lg mb-1">Dérogations encadrées</h2>
      <p className="text-xs text-[var(--color-mineral)] mb-4">
        Plafond de 10 points de DTI. Le demandeur ne peut pas approuver sa propre dérogation.
        {dtiBeforePercent !== null ? ` DTI initial : ${dtiBeforePercent.toFixed(1)} %.` : ''}
      </p>

      {loading && <p className="text-sm text-[var(--color-mineral)]">Chargement...</p>}
      {error && <p className="text-sm mb-3" style={{ color: 'var(--color-risk-tres-eleve)' }}>{error}</p>}

      {!loading && derogations.length === 0 && (
        <p className="text-sm text-[var(--color-mineral)] mb-4">Aucune dérogation pour ce dossier.</p>
      )}

      {derogations.length > 0 && (
        <div className="border border-[var(--color-line)] rounded-sm overflow-hidden mb-5">
          <table className="w-full text-sm">
            <thead className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] text-left">
              <tr>
                <th className="px-4 py-2 font-medium">Règle</th>
                <th className="px-4 py-2 font-medium">DTI</th>
                <th className="px-4 py-2 font-medium">Motif</th>
                <th className="px-4 py-2 font-medium">Statut</th>
                <th className="px-4 py-2 font-medium">Action</th>
              </tr>
            </thead>
            <tbody>
              {derogations.map((derogation) => (
                <tr key={derogation.id} className="border-t border-[var(--color-line)] align-top">
                  <td className="px-4 py-3 text-xs">{derogation.rule_code}</td>
                  <td className="px-4 py-3 text-xs font-mono-num">
                    {derogation.dti_before_percent.toFixed(1)} → {derogation.dti_after_percent.toFixed(1)} %
                  </td>
                  <td className="px-4 py-3 text-xs max-w-xs">{derogation.reason}</td>
                  <td className="px-4 py-3 text-xs">{STATUS_LABELS[derogation.status] ?? derogation.status}</td>
                  <td className="px-4 py-3">
                    {canApprove && derogation.status === 'en_attente' ? (
                      <div className="flex flex-col gap-2">
                        <input
                          aria-label={`Motif d'approbation ${derogation.rule_code}`}
                          placeholder="Motif d'approbation (optionnel)"
                          value={approveReasons[derogation.id] ?? ''}
                          onChange={(e) => setApproveReasons({ ...approveReasons, [derogation.id]: e.target.value })}
                          className="border border-[var(--color-line)] rounded-sm px-2 py-1 text-xs bg-white"
                        />
                        <button type="button" onClick={() => handleApprove(derogation)} disabled={approvingId === derogation.id}
                          className="border border-[var(--color-charcoal)] px-3 py-1.5 rounded-sm text-xs disabled:opacity-40">
                          {approvingId === derogation.id ? 'Approbation...' : 'Approuver'}
                        </button>
                      </div>
                    ) : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {canRequestNow && (
        <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="derogation-rule">Règle</label>
            <input id="derogation-rule" required minLength={2} value={ruleCode} onChange={(e) => setRuleCode(e.target.value)}
              placeholder="ex. DTI_MAX" className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white" />
          </div>
          <div>
            <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="derogation-dti">DTI après (%)</label>
            <input id="derogation-dti" type="number" required min={0} max={100} step="0.1" value={dtiAfter}
              onChange={(e) => setDtiAfter(e.target.value)}
              className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm bg-white" />
          </div>
          <div className="md:col-span-2">
            <label className="block text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1" htmlFor="derogation-reason">Motif (20 caractères minimum)</label>
            <textarea id="derogation-reason" required minLength={20} value={reason} onChange={(e) => setReason(e.target.value)}
              className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm h-10 bg-white" />
          </div>
          <div className="md:col-span-4">
            <button type="submit" disabled={submitting}
              className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-4 py-2 rounded-sm text-sm font-medium disabled:opacity-40">
              {submitting ? 'Envoi...' : 'Demander une dérogation'}
            </button>
          </div>
        </form>
      )}

      {canRequest && !canRequestNow && (
        <p className="text-xs text-[var(--color-mineral)]">
          Une dérogation ne peut être demandée que depuis un dossier en analyse, en revue ou en attente de validation.
        </p>
      )}
    </section>
  )
}
