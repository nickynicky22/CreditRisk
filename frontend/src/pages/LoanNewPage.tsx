import { useEffect, useState, type FormEvent } from 'react'
import { useSearchParams, Link } from 'react-router-dom'
import { listLoanTypes, createLoanApplication } from '../api/loans'
import { getCustomer, listCustomers } from '../api/customers'
import { extractErrorMessage } from '../api/client'
import type { LoanType, Customer, DecisionEngineResult, LoanPurpose, CollateralIn, CollateralType } from '../types'
import { RiskIndex } from '../components/RiskIndex'
import { StressScenarios } from '../components/StressScenarios'
import { AnnotationTag } from '../components/AnnotationTag'
import { formatFcfa, formatPercent, riskColorVar, decisionColorVar, DECISION_LABELS, RISK_LABELS } from '../lib/formatters'
import { Alert } from '../components/ui/Alert'
import { Button } from '../components/ui/Button'

const LOAN_PURPOSES: { value: LoanPurpose; label: string }[] = [
  { value: 'consommation_courante', label: 'Consommation courante' },
  { value: 'logement', label: 'Logement' },
  { value: 'automobile', label: 'Automobile' },
  { value: 'etudes', label: 'Études' },
  { value: 'sante', label: 'Santé' },
  { value: 'investissement_entreprise', label: "Investissement / création d'entreprise" },
  { value: 'developpement_entreprise', label: "Développement d'entreprise" },
  { value: 'fonds_de_roulement', label: 'Fonds de roulement' },
  { value: 'achat_stock', label: 'Achat de stock' },
  { value: 'achat_equipement', label: 'Achat de matériel / équipement' },
  { value: 'agriculture', label: 'Agriculture' },
  { value: 'refinancement', label: 'Refinancement' },
  { value: 'consolidation_dettes', label: 'Consolidation de dettes' },
]

const inputClass = 'w-full border border-[var(--color-line)] rounded-sm px-3 py-2 bg-white text-sm focus:outline-none focus:ring-1 focus:ring-[var(--color-charcoal)]'
const labelClass = 'block text-xs font-mono-num uppercase tracking-wide mb-1 text-[var(--color-mineral)]'

export function LoanNewPage() {
  const [searchParams] = useSearchParams()
  const preselectedCustomerId = searchParams.get('customerId')

  const [loanTypes, setLoanTypes] = useState<LoanType[]>([])
  const [customers, setCustomers] = useState<Customer[]>([])
  const [selectedCustomer, setSelectedCustomer] = useState<Customer | null>(null)

  const [customerId, setCustomerId] = useState(preselectedCustomerId ?? '')
  const [loanTypeId, setLoanTypeId] = useState<number | ''>('')
  const [amount, setAmount] = useState(0)
  const [duration, setDuration] = useState(12)
  const [rate, setRate] = useState(0)
  // LOT 2.A — ces frais sont déduits du net pour le TEG : les omettre fausse le
  // contrôle du plafond d'usure.
  const [fees, setFees] = useState(0)
  const [insurance, setInsurance] = useState(0)
  const [commission, setCommission] = useState(0)
  const [otherFees, setOtherFees] = useState(0)
  const [purpose, setPurpose] = useState<LoanPurpose>('consommation_courante')
  const [wantsCollateral, setWantsCollateral] = useState(false)
  const [collateral, setCollateral] = useState<CollateralIn>({ collateral_type: 'hypotheque' })

  const [result, setResult] = useState<DecisionEngineResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [fieldErrors, setFieldErrors] = useState<Record<string, string>>({})

  useEffect(() => {
    listLoanTypes().then(setLoanTypes).catch((err) => setError(extractErrorMessage(err)))
    if (!preselectedCustomerId) {
      listCustomers(undefined, undefined, 1, 200)
        .then((result) => setCustomers(result.items))
        .catch((err) => setError(extractErrorMessage(err)))
    }
  }, [preselectedCustomerId])

  useEffect(() => {
    if (customerId) getCustomer(customerId).then(setSelectedCustomer).catch(() => setSelectedCustomer(null))
  }, [customerId])

  const selectedLoanType = loanTypes.find((lt) => lt.id === loanTypeId)

  // Validation côté client : elle nomme le champ fautif et place le focus
  // dessus. Le serveur reste l'autorité finale (règles et plafond d'usure).
  function validate(): boolean {
    const next: Record<string, string> = {}
    if (!customerId) next.customer = 'Sélectionnez un client.'
    if (!loanTypeId) next.loanType = 'Sélectionnez un type de prêt.'
    if (!amount || amount <= 0) next.amount = 'Saisissez un montant supérieur à zéro.'
    if (!duration || duration < 1) next.duration = 'La durée doit être d’au moins 1 mois.'
    else if (selectedLoanType && duration > selectedLoanType.max_duration_months) {
      next.duration = `La durée maximale pour ce type de prêt est de ${selectedLoanType.max_duration_months} mois.`
    }
    if (rate < 0) next.rate = 'Le taux ne peut pas être négatif.'
    setFieldErrors(next)
    const first = ['customer', 'loanType', 'amount', 'duration', 'rate'].find((key) => next[key])
    if (first) document.getElementById(`loan-${first}`)?.focus()
    return Object.keys(next).length === 0
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    if (!validate()) return
    setError(null); setLoading(true); setResult(null)
    try {
      const res = await createLoanApplication({
        customer_id: customerId, loan_type_id: Number(loanTypeId), requested_amount_fcfa: amount,
        duration_months: duration, proposed_rate_percent: rate, loan_purpose: purpose,
        fees_fcfa: fees, insurance_fcfa: insurance, commission_fcfa: commission, other_fees_fcfa: otherFees,
        collateral: wantsCollateral ? [collateral] : [],
      })
      setResult(res)
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  if (result) {
    if (result.client_type === 'personne_morale') {
      const application = result.application
      const analysis = result.company_analysis
      return (
        <div className="mx-auto max-w-2xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
          <p className="font-mono-num text-xs uppercase tracking-widest text-[var(--color-mineral)] mb-1">Dossier entreprise {application.id.slice(0, 8)}</p>
          <h1 className="font-display text-3xl mb-1">Dossier entreprise enregistré</h1>
          <p className="text-sm text-[var(--color-mineral)] mb-3">
            {formatFcfa(application.requested_amount_fcfa)} demandés sur {application.duration_months} mois
          </p>
          <div className="mb-6">
            <AnnotationTag label={DECISION_LABELS[result.decision_status] ?? result.decision_status} colorVar={decisionColorVar(result.decision_status)} />
          </div>

          {!result.analysis_reliable && result.reliability_note && (
            <p className="text-sm border-l-2 pl-4 mb-8" style={{ borderColor: 'var(--color-terracotta)', color: 'var(--color-terracotta)' }}>
              {result.reliability_note}
            </p>
          )}

          <div className="editorial-rule pt-8 mb-8">
            <h2 className="font-display text-lg mb-4">Analyse personne morale</h2>
            <p className="text-sm leading-relaxed mb-4">{result.explanation}</p>
            <p className="text-xs text-[var(--color-mineral)] mb-4">
              Aucun indice unique ni probabilité de défaut n'est calculé pour une entreprise.
              L'analyse par ratios est disponible dans le dossier ; la décision exige deux validations.
            </p>
            {analysis && (
              <div className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-2">
                <div>
                  <p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Référentiel</p>
                  <p>{analysis.referential.code}</p>
                </div>
                <div>
                  <p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Exercices analysés</p>
                  <p className="font-mono-num">{analysis.exercises.length}</p>
                </div>
                <div>
                  <p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Statut global</p>
                  <p>{analysis.overall_status}</p>
                </div>
                <div>
                  <p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Alertes / données manquantes</p>
                  <p className="font-mono-num">{analysis.alerts.length} / {analysis.missing_data.length}</p>
                </div>
              </div>
            )}
          </div>

          {result.factors.length > 0 && (
            <div className="editorial-rule pt-8 mb-8">
              <h2 className="font-display text-lg mb-4">Points d'attention</h2>
              <ul className="space-y-2">{result.factors.map((f, i) => <li key={i} className="flex gap-3 text-sm"><span style={{ color: 'var(--color-terracotta)' }}>—</span>{f}</li>)}</ul>
            </div>
          )}

          <div className="flex gap-4">
            <Link to={`/loans/${application.id}`} className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-5 py-2.5 rounded-sm text-sm font-medium">Voir le dossier</Link>
            <Link to="/loans" className="border border-[var(--color-charcoal)] px-5 py-2.5 rounded-sm text-sm">Retour à la liste</Link>
          </div>
        </div>
      )
    }

    const { affordability: a, application, factors } = result
    const favorable = factors.filter((_, i) => i < Math.ceil(factors.length / 2))
    const vigilance = factors.filter((_, i) => i >= Math.ceil(factors.length / 2))

    return (
      <div className="mx-auto max-w-2xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
        <p className="font-mono-num text-xs uppercase tracking-widest text-[var(--color-mineral)] mb-1">Dossier {application.id.slice(0, 8)}</p>
        <h1 className="font-display text-3xl mb-1">Résultat de l'analyse</h1>
        <p className="text-sm text-[var(--color-mineral)] mb-3">{formatFcfa(application.requested_amount_fcfa)} demandés sur {application.duration_months} mois</p>
        <p className="text-sm text-[var(--color-mineral)] mb-6">
          Taux nominal {application.proposed_rate_percent} % · TEG retenu{' '}
          <span className="font-mono-num">{application.proposed_taeg_percent ?? '—'} %</span>
          {' '}(frais {formatFcfa(application.fees_fcfa)} · assurance {formatFcfa(application.insurance_fcfa)} · commissions {formatFcfa(application.commission_fcfa)} · autres {formatFcfa(application.other_fees_fcfa)})
        </p>

        {!result.analysis_reliable && result.reliability_note && (
          <p className="text-sm border-l-2 pl-4 mb-8" style={{ borderColor: 'var(--color-terracotta)', color: 'var(--color-terracotta)' }}>
            {result.reliability_note}
          </p>
        )}

        <div className="flex flex-col items-center mb-10">
          {a ? (
            <RiskIndex
              index={result.risk_index ?? result.score_final ?? 0}
              statusLabel={RISK_LABELS[result.risk_level] ?? result.risk_level}
              colorVar={riskColorVar(result.risk_level)}
              affordability={a}
              maxIndex={result.referential?.score_max ?? 850}
            />
          ) : (
            <p className="text-sm text-[var(--color-mineral)]">Analyse d'endettement indisponible.</p>
          )}
          <div className="mt-5"><AnnotationTag label={`Recommandation moteur — ${DECISION_LABELS[result.decision_status] ?? result.decision_status}`} colorVar={decisionColorVar(result.decision_status)} /></div>
        </div>

        <div className="editorial-rule pt-8 mb-8">
          <h2 className="font-display text-lg mb-4">Ce qui renforce le dossier</h2>
          <ul className="space-y-2">
            {(favorable.length ? favorable : ['Aucun facteur particulièrement favorable identifié']).map((f, i) => (
              <li key={i} className="flex gap-3 text-sm"><span style={{ color: 'var(--color-trust-green)' }}>—</span>{f}</li>
            ))}
          </ul>
        </div>
        {vigilance.length > 0 && (
          <div className="editorial-rule pt-8 mb-8">
            <h2 className="font-display text-lg mb-4">Points de vigilance</h2>
            <ul className="space-y-2">{vigilance.map((f, i) => <li key={i} className="flex gap-3 text-sm"><span style={{ color: 'var(--color-terracotta)' }}>—</span>{f}</li>)}</ul>
          </div>
        )}

        <div className="editorial-rule pt-8 mb-8">
          <h2 className="font-display text-lg mb-4">Explication issue des règles</h2>
          <p className="text-sm leading-relaxed">{result.explanation}</p>
          <p className="text-xs text-[var(--color-mineral)] mt-2">
            L'explication assistée, séparée du résultat des règles, est disponible dans le dossier.
          </p>
        </div>

        {a && (
          <div className="editorial-rule pt-8 mb-10 grid grid-cols-1 gap-6 sm:grid-cols-2">
            <div><p className={labelClass}>Taux d'endettement (DTI)</p><p className="font-mono-num text-lg">{formatPercent(a.dti_ratio)}</p></div>
            <div><p className={labelClass}>Reste à vivre</p><p className="font-mono-num text-lg">{formatFcfa(a.remaining_living_amount_fcfa)}</p></div>
            <div><p className={labelClass}>Mensualité estimée</p><p className="font-mono-num text-lg">{formatFcfa(a.new_installment_fcfa)}</p></div>
            {a.segment && <div><p className={labelClass}>Profil de revenu</p><p className="text-lg">{a.segment}</p></div>}
            {a.minimum_living_fcfa != null && <div><p className={labelClass}>Reste à vivre minimum</p><p className="font-mono-num text-lg">{formatFcfa(a.minimum_living_fcfa)}</p></div>}
          </div>
        )}

        {a?.data_complete === false && (
          <div role="status" className="border-l-2 pl-4 mb-8 text-sm" style={{ borderColor: 'var(--color-terracotta)', color: 'var(--color-terracotta)' }}>
            Dossier incomplet : aucune conformité n'est prononcée.
            {a.missing_data?.length ? ` Données manquantes : ${a.missing_data.join(', ')}.` : ''}
          </div>
        )}

        <StressScenarios scenarios={result.stress_scenarios ?? []} />

        <div className="flex gap-4">
          <Link to={`/loans/${application.id}`} className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-5 py-2.5 rounded-sm text-sm font-medium">Voir le dossier</Link>
          <Link to="/loans" className="border border-[var(--color-charcoal)] px-5 py-2.5 rounded-sm text-sm">Retour à la liste</Link>
        </div>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <h1 className="font-display text-3xl mb-8">Nouvelle demande de crédit</h1>
      <form onSubmit={handleSubmit} className="space-y-8">
        <div>
          {preselectedCustomerId && selectedCustomer ? (
            <div>
              <label className={labelClass}>Client</label>
              <p className="text-sm font-medium">{selectedCustomer.client_type === 'personne_morale' ? selectedCustomer.company_name : `${selectedCustomer.first_name} ${selectedCustomer.last_name}`} — {selectedCustomer.customer_number}</p>
            </div>
          ) : (
            <div>
              <label className={labelClass} htmlFor="loan-customer">Client</label>
              <select id="loan-customer" required className={inputClass} aria-invalid={fieldErrors.customer ? true : undefined} aria-describedby={fieldErrors.customer ? 'loan-customer-error' : undefined} value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
                <option value="">— Sélectionner —</option>
                {customers.map((c) => (
                  <option key={c.id} value={c.id}>{c.client_type === 'personne_morale' ? c.company_name : `${c.first_name} ${c.last_name}`} ({c.customer_number})</option>
                ))}
              </select>
              {fieldErrors.customer && <p id="loan-customer-error" className="mt-1 text-xs" style={{ color: 'var(--color-risk-tres-eleve)' }}>{fieldErrors.customer}</p>}
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2">
          <div className="col-span-1 sm:col-span-2">
            <label className={labelClass} htmlFor="loan-loanType">Type de prêt</label>
            <select id="loan-loanType" required className={inputClass} aria-invalid={fieldErrors.loanType ? true : undefined} aria-describedby={fieldErrors.loanType ? 'loan-loanType-error' : undefined} value={loanTypeId} onChange={(e) => setLoanTypeId(Number(e.target.value))}>
              <option value="">— Sélectionner —</option>
              {loanTypes.map((lt) => <option key={lt.id} value={lt.id}>{lt.label_fr} ({lt.min_rate_percent}%–{lt.max_rate_percent}%, max {lt.max_duration_months} mois)</option>)}
            </select>
            {fieldErrors.loanType && <p id="loan-loanType-error" className="mt-1 text-xs" style={{ color: 'var(--color-risk-tres-eleve)' }}>{fieldErrors.loanType}</p>}
          </div>
          <div className="col-span-1 sm:col-span-2">
            <label className={labelClass} htmlFor="loan-purpose">Objet du crédit</label>
            <select id="loan-purpose" required className={inputClass} value={purpose} onChange={(e) => setPurpose(e.target.value as LoanPurpose)}>
              {LOAN_PURPOSES.map((p) => <option key={p.value} value={p.value}>{p.label}</option>)}
            </select>
          </div>
          <div>
            <label className={labelClass} htmlFor="loan-amount">Montant demandé (FCFA)</label>
            <input id="loan-amount" required type="number" min={1} className={inputClass} aria-invalid={fieldErrors.amount ? true : undefined} aria-describedby={fieldErrors.amount ? 'loan-amount-error' : undefined} value={amount} onChange={(e) => setAmount(Number(e.target.value))} />
            {fieldErrors.amount && <p id="loan-amount-error" className="mt-1 text-xs" style={{ color: 'var(--color-risk-tres-eleve)' }}>{fieldErrors.amount}</p>}
          </div>
          <div>
            <label className={labelClass} htmlFor="loan-duration">Durée (mois)</label>
            <input id="loan-duration" required type="number" min={1} max={selectedLoanType?.max_duration_months} className={inputClass} aria-invalid={fieldErrors.duration ? true : undefined} aria-describedby={fieldErrors.duration ? 'loan-duration-error' : undefined} value={duration} onChange={(e) => setDuration(Number(e.target.value))} />
            {fieldErrors.duration && <p id="loan-duration-error" className="mt-1 text-xs" style={{ color: 'var(--color-risk-tres-eleve)' }}>{fieldErrors.duration}</p>}
          </div>
          <div className="col-span-1 sm:col-span-2">
            <label className={labelClass} htmlFor="loan-rate">Taux nominal proposé (%)</label>
            <input id="loan-rate" required type="number" step="0.1" min={0} className={inputClass} aria-invalid={fieldErrors.rate ? true : undefined} aria-describedby={fieldErrors.rate ? 'loan-rate-error' : undefined} value={rate} onChange={(e) => setRate(Number(e.target.value))} />
            {fieldErrors.rate && <p id="loan-rate-error" className="mt-1 text-xs" style={{ color: 'var(--color-risk-tres-eleve)' }}>{fieldErrors.rate}</p>}
          </div>
          <div><label className={labelClass}>Frais de dossier (FCFA)</label><input type="number" min={0} className={inputClass} value={fees} onChange={(e) => setFees(Number(e.target.value))} /></div>
          <div><label className={labelClass}>Assurance emprunteur (FCFA)</label><input type="number" min={0} className={inputClass} value={insurance} onChange={(e) => setInsurance(Number(e.target.value))} /></div>
          <div><label className={labelClass}>Commissions (FCFA)</label><input type="number" min={0} className={inputClass} value={commission} onChange={(e) => setCommission(Number(e.target.value))} /></div>
          <div><label className={labelClass}>Autres frais (FCFA)</label><input type="number" min={0} className={inputClass} value={otherFees} onChange={(e) => setOtherFees(Number(e.target.value))} /></div>
          <p className="col-span-1 text-xs text-[var(--color-mineral)] sm:col-span-2">
            Le TEG est calculé sur le net mis à disposition (montant moins frais, commissions et autres frais)
            et sur des échéances incluant l'assurance. Le plafond d'usure s'applique à ce TEG, pas au taux nominal.
          </p>
        </div>

        <div>
          <label className="flex items-center gap-2 text-sm mb-3">
            <input type="checkbox" checked={wantsCollateral} onChange={(e) => setWantsCollateral(e.target.checked)} />
            Ce dossier est adossé à une garantie
          </label>
          {wantsCollateral && (
            <div className="grid grid-cols-1 gap-4 bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-4 sm:grid-cols-2">
              <div>
                <label className={labelClass}>Type de garantie</label>
                <select className={inputClass} value={collateral.collateral_type} onChange={(e) => setCollateral((c) => ({ ...c, collateral_type: e.target.value as CollateralType }))}>
                  <option value="hypotheque">Hypothèque</option>
                  <option value="nantissement">Nantissement de fonds de commerce</option>
                  <option value="nantissement_materiel">Nantissement de matériel / équipement</option>
                  <option value="gage_stocks">Gage sur stocks</option>
                  <option value="caution">Caution solidaire</option>
                  <option value="garantie_bancaire">Garantie bancaire à première demande</option>
                  <option value="assurance">Délégation d'assurance</option>
                </select>
              </div>
              <div>
                <label className={labelClass}>Valeur estimée (FCFA)</label>
                <input required={selectedCustomer?.client_type === 'personne_morale'} type="number" min={0} className={inputClass} value={collateral.estimated_value_fcfa ?? collateral.appraised_value_fcfa ?? ''} onChange={(e) => { const value = e.target.value === '' ? undefined : Number(e.target.value); setCollateral((c) => ({ ...c, estimated_value_fcfa: value, appraised_value_fcfa: value })) }} />
              </div>
              <div>
                <label className={labelClass}>Date d'évaluation</label>
                <input required={selectedCustomer?.client_type === 'personne_morale'} type="date" className={inputClass} value={collateral.valuation_date ?? ''} onChange={(e) => setCollateral((c) => ({ ...c, valuation_date: e.target.value || undefined }))} />
              </div>
              <div>
                <label className={labelClass}>Quotité retenue (%)</label>
                <input required={selectedCustomer?.client_type === 'personne_morale'} type="number" min={0} max={100} className={inputClass} value={collateral.retention_rate_percent ?? ''} onChange={(e) => setCollateral((c) => ({ ...c, retention_rate_percent: e.target.value === '' ? undefined : Number(e.target.value) }))} />
              </div>
              <div>
                <label className={labelClass}>Rang</label>
                <input required={selectedCustomer?.client_type === 'personne_morale'} type="number" min={1} className={inputClass} value={collateral.lien_rank ?? ''} onChange={(e) => setCollateral((c) => ({ ...c, lien_rank: e.target.value === '' ? undefined : Number(e.target.value) }))} />
              </div>
              {selectedCustomer?.client_type === 'personne_morale' && (
                <p className="col-span-1 text-xs text-[var(--color-mineral)] sm:col-span-2">
                  Pour une personne morale, la valeur estimée, la date d'évaluation, la quotité retenue
                  et le rang sont exigés. Une valeur absente n'est jamais remplacée par 70 % ou 1.
                </p>
              )}
            </div>
          )}
        </div>

        {error && <Alert>{error}</Alert>}

        <Button type="submit" disabled={loading || !customerId} className="px-6 py-2.5">
          {loading ? 'Analyse en cours...' : 'Analyser le dossier'}
        </Button>
      </form>
    </div>
  )
}
