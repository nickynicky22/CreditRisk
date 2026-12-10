import { useEffect, useState, type FormEvent } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  getLoanApplication, submitCommitteeDecision, getLoanHistory, getCompanyReportUrl,
  getAiLoanSummary,
} from '../api/loans'
import type {
  AiLoanSummary, BusinessAnalysis, BusinessRatioValue, DecisionEngineResult, LoanHistory,
} from '../types'
import { RiskIndex } from '../components/RiskIndex'
import { StressScenarios } from '../components/StressScenarios'
import { DerogationsPanel } from '../components/DerogationsPanel'
import { AnnotationTag } from '../components/AnnotationTag'
import {
  formatFcfa, formatPercent, formatDate, riskColorVar, decisionColorVar,
  DECISION_LABELS, STATUS_LABELS, CLIENT_TYPE_LABELS, RISK_LABELS,
} from '../lib/formatters'
import { extractErrorMessage } from '../api/client'
import { Alert } from '../components/ui/Alert'
import { useAuth } from '../context/AuthContext'

const RATIO_KEYS = [
  'dscr',
  'net_debt_to_ebitda',
  'equity_to_total_assets',
  'working_capital_days',
  'revenue_growth',
  'operating_margin',
  'current_ratio',
  'client_concentration',
]

const RATIO_STATUS_LABELS: Record<string, string> = {
  calcule: 'calculé',
  partiel: 'partiel',
  non_calculable: 'non calculable',
}

const RULE_STATUS_LABELS: Record<string, string> = {
  satisfaite: 'Satisfaite',
  non_satisfaite: 'Non satisfaite',
  non_evaluable: 'Non évaluable',
}

function ratioValue(entry: BusinessRatioValue | undefined): string {
  if (!entry || entry.value === null || entry.value === undefined) return '—'
  const suffix = entry.unit === 'pourcent' ? ' %' : entry.unit === 'jours' ? ' j' : entry.unit === 'mois' ? ' mois' : ''
  return `${entry.value}${suffix}`
}

function CompanyAnalysisPanel({ analysis }: { analysis: BusinessAnalysis }) {
  return (
    <>
      <div className="editorial-rule pt-8 mb-8">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-display text-lg">Analyse financière par exercice</h2>
          <AnnotationTag
            label={analysis.overall_status === 'conforme' ? 'Conforme' : analysis.overall_status === 'non_conforme' ? 'Non conforme' : analysis.overall_status}
            colorVar={analysis.overall_status === 'conforme' ? 'var(--color-trust-green)' : 'var(--color-terracotta)'}
          />
        </div>
        <p className="text-xs text-[var(--color-mineral)] mb-4">{analysis.score_notice}</p>
        <div className="overflow-x-auto border border-[var(--color-line)] rounded-sm">
          <table className="w-full text-xs">
            <thead className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] text-left">
              <tr>
                <th className="px-3 py-2 font-medium">Ratio</th>
                {analysis.exercises.map((exercise) => (
                  <th key={exercise.fiscal_year} className="px-3 py-2 font-medium text-right">{exercise.fiscal_year}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {RATIO_KEYS.map((key) => {
                const definition = analysis.ratios[key]
                return (
                  <tr key={key} className="border-t border-[var(--color-line)]">
                    <td className="px-3 py-2">
                      <p>{definition?.label ?? key}</p>
                      <p className="text-[10px] text-[var(--color-mineral)]">{definition?.unit ?? ''}</p>
                    </td>
                    {analysis.exercises.map((exercise) => {
                      const entry = exercise.ratios[key]
                      return (
                        <td key={exercise.fiscal_year} className="px-3 py-2 text-right font-mono-num">
                          <p>{ratioValue(entry)}</p>
                          <p className="text-[10px] text-[var(--color-mineral)]">
                            {RATIO_STATUS_LABELS[entry?.status ?? ''] ?? entry?.status ?? ''}
                          </p>
                        </td>
                      )
                    })}
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        <p className="text-[11px] text-[var(--color-mineral)] mt-2">
          Le DSCR par exercice rapporte l'EBE de l'exercice à l'annuité totale du dossier
          (engagements en cours + nouvelle demande) : il est indicatif.
        </p>
      </div>

      <div className="editorial-rule pt-8 mb-8">
        <h2 className="font-display text-lg mb-4">Règles du référentiel {analysis.referential.code}</h2>
        <div className="overflow-x-auto border border-[var(--color-line)] rounded-sm">
          <table className="w-full text-xs">
            <thead className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] text-left">
              <tr>
                <th className="px-3 py-2 font-medium">Règle</th>
                <th className="px-3 py-2 font-medium">Seuil</th>
                <th className="px-3 py-2 font-medium text-right">Valeur</th>
                <th className="px-3 py-2 font-medium">Statut</th>
              </tr>
            </thead>
            <tbody>
              {analysis.rules.map((rule) => (
                <tr key={rule.code} className="border-t border-[var(--color-line)]">
                  <td className="px-3 py-2">{rule.label}</td>
                  <td className="px-3 py-2 font-mono-num">{rule.operator} {rule.threshold} {rule.unit}</td>
                  <td className="px-3 py-2 text-right font-mono-num">{rule.value ?? '—'}</td>
                  <td className="px-3 py-2">
                    <span style={{ color: rule.status === 'satisfaite' ? 'var(--color-trust-green)' : rule.status === 'non_satisfaite' ? 'var(--color-terracotta)' : 'var(--color-mineral)' }}>
                      {RULE_STATUS_LABELS[rule.status] ?? rule.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="editorial-rule pt-8 mb-8 grid grid-cols-1 md:grid-cols-2 gap-8">
        <div>
          <h2 className="font-display text-lg mb-4">Alertes</h2>
          {analysis.alerts.length === 0 && <p className="text-sm text-[var(--color-mineral)]">Aucune alerte.</p>}
          <ul className="space-y-3">
            {analysis.alerts.map((alert) => (
              <li key={alert.code} className="text-sm flex gap-3">
                <span style={{ color: alert.severity === 'critique' ? 'var(--color-terracotta)' : alert.severity === 'avertissement' ? 'var(--color-charcoal)' : 'var(--color-mineral)' }}>
                  —
                </span>
                <span>
                  <span className="font-medium uppercase text-[10px] tracking-wide" style={{ color: alert.severity === 'critique' ? 'var(--color-terracotta)' : 'var(--color-mineral)' }}>
                    {alert.severity}
                  </span>
                  <br />{alert.message}
                </span>
              </li>
            ))}
          </ul>
        </div>
        <div>
          <h2 className="font-display text-lg mb-4">Données manquantes</h2>
          {analysis.missing_data.length === 0 && <p className="text-sm text-[var(--color-mineral)]">Aucune donnée requise n'est manquante.</p>}
          <ul className="space-y-2 text-sm">
            {analysis.missing_data.map((item) => (
              <li key={item.code}>
                <span className="font-medium">{item.label}</span>
                <span className="text-[var(--color-mineral)]"> — {item.impact}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="editorial-rule pt-8 mb-8">
        <h2 className="font-display text-lg mb-4">Limites de l'analyse</h2>
        <ul className="space-y-1 text-xs text-[var(--color-mineral)]">
          {analysis.limits.map((limit, index) => <li key={index}>— {limit}</li>)}
        </ul>
      </div>
    </>
  )
}

export function LoanDetailPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()
  const { isDecisionMaker, role } = useAuth()

  const [data, setData] = useState<DecisionEngineResult | null>(null)
  const [history, setHistory] = useState<LoanHistory | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [finalDecision, setFinalDecision] = useState<'approved' | 'approved_with_conditions' | 'declined'>('approved')
  const [justification, setJustification] = useState('')
  const [conditions, setConditions] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [decisionMade, setDecisionMade] = useState(false)
  const [decisionNote, setDecisionNote] = useState<string | null>(null)
  const [aiSummary, setAiSummary] = useState<AiLoanSummary | null>(null)
  const [aiLoading, setAiLoading] = useState(false)
  const [aiError, setAiError] = useState<string | null>(null)

  useEffect(() => {
    if (!id) return
    // Une explication générée pour un autre dossier ne doit jamais rester affichée.
    setAiSummary(null); setAiError(null); setAiLoading(false)
    getLoanApplication(id).then(setData).catch((err) => setError(extractErrorMessage(err)))
    getLoanHistory(id).then(setHistory).catch(() => setHistory(null))
  }, [id])

  async function handleExplain() {
    if (!id) return
    setAiLoading(true); setAiError(null)
    try {
      setAiSummary(await getAiLoanSummary(id))
    } catch (err) {
      setAiError(extractErrorMessage(err))
    } finally {
      setAiLoading(false)
    }
  }

  async function handleDecision(e: FormEvent) {
    e.preventDefault()
    if (!id) return
    setSubmitting(true); setError(null)
    try {
      const result = await submitCommitteeDecision(id, {
        final_decision: finalDecision,
        justification,
        conditions: conditions || undefined,
      })
      setDecisionMade(true)
      setDecisionNote(
        result?.status === 'pending_second_validation'
          ? "Première validation enregistrée. Le dossier attend une seconde validation par une autre personne."
          : 'Décision finale enregistrée.'
      )
      const refreshed = await getLoanApplication(id)
      setData(refreshed)
      getLoanHistory(id).then(setHistory).catch(() => {})
    } catch (err) {
      setError(extractErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  if (error && !data) {
    return (
      <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
        <Alert>{error}</Alert>
      </div>
    )
  }
  if (!data) return <div role="status" className="px-4 py-8 text-sm text-[var(--color-mineral)] sm:px-6 md:px-10">Chargement...</div>

  const { application, factors } = data
  const isCompany = data.client_type === 'personne_morale'
  const analysis = data.company_analysis
  const a = data.affordability

  // LOT 1.B/3C — seuls un superviseur (dossiers de son agence), la direction
  // PME et le comité prononcent la décision finale. Le plafond exact et la
  // séparation des tâches sont appliqués par l'API.
  // Un directeur PME ne décide jamais un particulier : le formulaire lui est
  // masqué, même si l'API le refuserait de toute façon.
  const canDecide = (
    isDecisionMaker
    && role !== 'pme_director'
    && !decisionMade
    && application.status === 'en_revue'
  )
  const canValidateCompany = (
    isCompany
    && isDecisionMaker
    && !decisionMade
    && data.delegation?.eligible === true
    && (application.status === 'en_revue' || application.status === 'en_attente_validation')
  )
  const companyRank = application.status === 'en_attente_validation' ? 2 : 1
  const favorable = factors.filter((_, i) => i < Math.ceil(factors.length / 2))
  const vigilance = factors.filter((_, i) => i >= Math.ceil(factors.length / 2))

  return (
    <div className="mx-auto max-w-3xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-1">
        <p className="font-mono-num text-xs uppercase tracking-widest text-[var(--color-mineral)]">
          {isCompany ? 'Dossier entreprise' : 'Dossier de crédit'} · {CLIENT_TYPE_LABELS[data.client_type]}
        </p>
        <AnnotationTag label={STATUS_LABELS[application.status] ?? application.status} colorVar={decisionColorVar(application.status)} />
      </div>
      <h1 className="font-display text-3xl mb-1">
        {isCompany && analysis?.company_name ? analysis.company_name : formatFcfa(application.requested_amount_fcfa)}
      </h1>
      <p className="text-sm text-[var(--color-mineral)] mb-3">
        {formatFcfa(application.requested_amount_fcfa)} · {application.duration_months} mois · taux nominal {application.proposed_rate_percent} %
      </p>
      <p className="text-sm text-[var(--color-mineral)] mb-8">
        TEG <span className="font-mono-num">{application.proposed_taeg_percent ?? '—'} %</span>
        {' '}(frais {formatFcfa(application.fees_fcfa)} · assurance {formatFcfa(application.insurance_fcfa)} · commissions {formatFcfa(application.commission_fcfa)} · autres {formatFcfa(application.other_fees_fcfa)})
      </p>

      {!data.analysis_reliable && data.reliability_note && (
        <p className="text-sm border-l-2 pl-4 mb-8" style={{ borderColor: 'var(--color-terracotta)', color: 'var(--color-terracotta)' }}>
          {data.reliability_note}
        </p>
      )}

      {isCompany ? (
        <>
          <div className="flex flex-col items-center mb-8 border border-[var(--color-line)] rounded-sm p-6 bg-[var(--color-ivory-raised)]">
            <p className="font-mono-num text-xs uppercase tracking-widest text-[var(--color-mineral)] mb-2">Recommandation</p>
            <AnnotationTag
              label={DECISION_LABELS[data.decision_status] ?? data.decision_status}
              colorVar={decisionColorVar(data.decision_status)}
            />
            <p className="text-xs text-[var(--color-mineral)] mt-3 text-center">
              Aucun indice unique ni probabilité de défaut n'est calculé pour une personne morale.
              La décision est humaine et exige deux validations distinctes.
            </p>
          </div>

          <div className="editorial-rule pt-8 mb-8">
            <h2 className="font-display text-lg mb-4">Explication</h2>
            <p className="text-sm leading-relaxed">{data.explanation}</p>
          </div>

          {analysis && <CompanyAnalysisPanel analysis={analysis} />}

          <div className="editorial-rule pt-8 mb-8">
            <h2 className="font-display text-lg mb-4">Double validation</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {[1, 2].map((rank) => {
                const validation = data.validations.find((item) => item.validation_rank === rank)
                return (
                  <div key={rank} className="border border-[var(--color-line)] rounded-sm p-4">
                    <p className="font-mono-num text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-2">Validation {rank}/2</p>
                    {validation ? (
                      <>
                        <p className="text-sm font-medium">{validation.validator_name}</p>
                        <p className="text-xs mb-2" style={{ color: decisionColorVar(validation.decision) }}>
                          {DECISION_LABELS[validation.decision] ?? validation.decision}
                        </p>
                        <p className="text-xs text-[var(--color-mineral)]">{validation.justification}</p>
                        {validation.conditions && <p className="text-xs mt-2">Conditions : {validation.conditions}</p>}
                      </>
                    ) : (
                      <p className="text-sm text-[var(--color-mineral)]">En attente</p>
                    )}
                  </div>
                )
              })}
            </div>

            {data.delegation && (
              <p className="text-xs text-[var(--color-mineral)] mt-4">
                Votre délégation ({data.delegation.role}) :{' '}
                {data.delegation.eligible
                  ? `jusqu'à ${data.delegation.max_amount_fcfa ? formatFcfa(Number(data.delegation.max_amount_fcfa)) : 'sans plafond'}`
                  : data.delegation.reason}
              </p>
            )}
          </div>

          {canValidateCompany && (
            <form onSubmit={handleDecision} className="editorial-rule pt-8 mb-8">
              <h2 className="font-display text-lg mb-2">
                {companyRank === 1 ? 'Première validation (1/2)' : 'Seconde validation (2/2)'}
              </h2>
              <p className="text-xs text-[var(--color-mineral)] mb-5">
                {companyRank === 1
                  ? "La première validation ne prononce pas la décision : elle transmet le dossier à une seconde personne habilitée. Elle est obligatoire même en cas de refus."
                  : "La seconde validation, prononcée par une autre personne, enregistre la décision finale. Un même utilisateur ne peut pas signer les deux."}
              </p>
              <div className="flex gap-3 mb-5 flex-wrap">
                {(['approved', 'approved_with_conditions', 'declined'] as const).map((d) => (
                  <button key={d} type="button" onClick={() => setFinalDecision(d)} className="px-4 py-2 rounded-sm text-sm font-medium border"
                    style={finalDecision === d ? { backgroundColor: decisionColorVar(d), borderColor: decisionColorVar(d), color: 'var(--color-ivory)' } : { borderColor: 'var(--color-line)', color: 'var(--color-mineral)' }}>
                    {DECISION_LABELS[d]}
                  </button>
                ))}
              </div>
              {finalDecision === 'approved_with_conditions' && (
                <textarea placeholder="Conditions (ex: garantie complémentaire requise)..." value={conditions} onChange={(e) => setConditions(e.target.value)}
                  className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm mb-4 h-16 bg-white" />
              )}
              <textarea required minLength={5} placeholder="Justification de la validation..." value={justification} onChange={(e) => setJustification(e.target.value)}
                className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm mb-4 h-24 bg-white" />
              {error && <Alert>{error}</Alert>}
              <button type="submit" disabled={submitting} className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-5 py-2.5 rounded-sm text-sm font-medium disabled:opacity-40">
                {submitting ? 'Envoi...' : companyRank === 1 ? 'Enregistrer la première validation' : 'Prononcer la décision finale'}
              </button>
            </form>
          )}

          {decisionNote && (
            <div className="border-l-2 pt-1 pl-4 text-sm mb-6" style={{ borderColor: 'var(--color-trust-green)' }}>
              {decisionNote}{' '}
              <button onClick={() => navigate('/loans')} className="underline">Retour à la liste</button>
            </div>
          )}

          <div className="editorial-rule pt-8 mb-8">
            <h2 className="font-display text-lg mb-2">Rapport d'entreprise</h2>
            <p className="text-xs text-[var(--color-mineral)] mb-3">
              PDF distinct du rapport des particuliers : ratios par exercice, règles, alertes, données manquantes et double validation.
            </p>
            <a href={getCompanyReportUrl(application.id)} target="_blank" rel="noreferrer"
               className="inline-block border border-[var(--color-charcoal)] px-4 py-2 rounded-sm text-sm">
              Ouvrir le rapport PDF
            </a>
          </div>
        </>
      ) : (
        <>
          <div className="flex flex-col items-center mb-10">
            {a ? (
              <RiskIndex
                index={data.risk_index ?? data.score_final ?? 0}
                statusLabel={RISK_LABELS[data.risk_level] ?? data.risk_level}
                colorVar={riskColorVar(data.risk_level)}
                affordability={a}
                maxIndex={data.referential?.score_max ?? 850}
              />
            ) : (
              <p className="text-sm text-[var(--color-mineral)]">Analyse d'endettement indisponible.</p>
            )}
            <div className="mt-5"><AnnotationTag label={`Recommandation moteur — ${DECISION_LABELS[data.decision_status] ?? data.decision_status}`} colorVar={decisionColorVar(data.decision_status)} /></div>
          </div>

          {favorable.length > 0 && (
            <div className="editorial-rule pt-8 mb-8">
              <h2 className="font-display text-lg mb-4">Ce qui renforce le dossier</h2>
              <ul className="space-y-2">{favorable.map((f, i) => <li key={i} className="flex gap-3 text-sm"><span style={{ color: 'var(--color-trust-green)' }}>—</span>{f}</li>)}</ul>
            </div>
          )}
          {vigilance.length > 0 && (
            <div className="editorial-rule pt-8 mb-8">
              <h2 className="font-display text-lg mb-4">Points de vigilance</h2>
              <ul className="space-y-2">{vigilance.map((f, i) => <li key={i} className="flex gap-3 text-sm"><span style={{ color: 'var(--color-terracotta)' }}>—</span>{f}</li>)}</ul>
            </div>
          )}

          <div className="editorial-rule pt-8 mb-8">
            <h2 className="font-display text-lg mb-4">Explication issue des règles</h2>
            <p className="text-sm leading-relaxed">{data.explanation}</p>
            {data.referential?.code && (
              <p className="text-xs text-[var(--color-mineral)] mt-2">
                Référentiel {data.referential.code} — les seuils sont lus dans cette version.
              </p>
            )}
          </div>

          <div className="editorial-rule pt-8 mb-8">
            <div className="flex items-start justify-between gap-4 mb-3">
              <div>
                <h2 className="font-display text-lg mb-1">Explication assistée</h2>
                <p className="text-xs text-[var(--color-mineral)]">
                  L'IA ne décide pas. Le résultat des règles reste la référence ; toute
                  contradiction est signalée et la recommandation des règles est conservée.
                </p>
              </div>
              <button
                onClick={handleExplain}
                disabled={aiLoading}
                className="shrink-0 border border-[var(--color-charcoal)] px-4 py-2 rounded-sm text-sm disabled:opacity-40"
              >
                {aiLoading ? 'Génération...' : aiSummary ? 'Régénérer' : 'Générer l\'explication'}
              </button>
            </div>
            {aiError && <p className="text-sm mb-3" style={{ color: 'var(--color-risk-tres-eleve)' }}>{aiError}</p>}
            {aiSummary && (
              <div className="border border-[var(--color-line)] rounded-sm p-4">
                {aiSummary.conflict?.detected && (
                  <p className="text-sm mb-3 border-l-2 pl-3" style={{ borderColor: 'var(--color-terracotta)', color: 'var(--color-terracotta)' }}>
                    {aiSummary.conflict.message}
                  </p>
                )}
                {aiSummary.fallback?.used && (
                  <p className="text-xs mb-3 text-[var(--color-mineral)]">
                    Explication locale utilisée ({aiSummary.fallback.reason ?? 'repli'}).
                    {aiSummary.mode === 'disabled' ? ' Le mode IA est désactivé.' : ''}
                  </p>
                )}
                <p className="text-sm leading-relaxed whitespace-pre-line">{aiSummary.summary}</p>
                <p className="text-[11px] text-[var(--color-mineral)] mt-3">
                  Mode {aiSummary.mode} · fournisseur {aiSummary.provider} · référentiel {aiSummary.referential_version}
                </p>
              </div>
            )}
          </div>

          {a && (
            <div className="editorial-rule pt-8 mb-10 grid grid-cols-1 gap-6 sm:grid-cols-2">
              <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">DTI</p><p className="font-mono-num text-lg">{formatPercent(a.dti_ratio)}</p></div>
              <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Reste à vivre</p><p className="font-mono-num text-lg">{formatFcfa(a.remaining_living_amount_fcfa)}</p></div>
              <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Mensualité</p><p className="font-mono-num text-lg">{formatFcfa(a.new_installment_fcfa)}</p></div>
              {a.segment && (
                <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Profil de revenu</p><p className="text-lg">{a.segment}</p></div>
              )}
              {a.minimum_living_fcfa != null && (
                <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Reste à vivre minimum</p><p className="font-mono-num text-lg">{formatFcfa(a.minimum_living_fcfa)}</p></div>
              )}
              {a.dependents_count != null && (
                <div><p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-1">Personnes à charge</p><p className="font-mono-num text-lg">{a.dependents_count}</p></div>
              )}
            </div>
          )}

          {a?.data_complete === false && (
            <div role="status" className="border-l-2 pl-4 mb-10 text-sm" style={{ borderColor: 'var(--color-terracotta)', color: 'var(--color-terracotta)' }}>
              Dossier incomplet : aucune conformité n'est prononcée.
              {a.missing_data?.length ? ` Données manquantes : ${a.missing_data.join(', ')}.` : ''}
            </div>
          )}

          <StressScenarios scenarios={data.stress_scenarios ?? []} />

          <DerogationsPanel
            applicationId={data.application.id}
            applicationStatus={data.application.status}
            dtiBeforePercent={data.affordability
              ? (data.affordability.dti_ratio <= 1 ? data.affordability.dti_ratio * 100 : data.affordability.dti_ratio)
              : null}
          />

          {canDecide && (
            <form onSubmit={handleDecision} className="editorial-rule pt-8">
              <h2 className="font-display text-lg mb-2">Validation de la décision</h2>
              <p className="text-xs text-[var(--color-mineral)] mb-5">Aucune décision n'est automatique : ce dossier attend qu'un superviseur de son agence ou le comité de crédit le valide, avec justification.</p>
              <div className="flex gap-3 mb-5">
                {(['approved', 'approved_with_conditions', 'declined'] as const).map((d) => (
                  <button key={d} type="button" onClick={() => setFinalDecision(d)} className="px-4 py-2 rounded-sm text-sm font-medium border"
                    style={finalDecision === d ? { backgroundColor: decisionColorVar(d), borderColor: decisionColorVar(d), color: 'var(--color-ivory)' } : { borderColor: 'var(--color-line)', color: 'var(--color-mineral)' }}>
                    {DECISION_LABELS[d]}
                  </button>
                ))}
              </div>
              {finalDecision === 'approved_with_conditions' && (
                <textarea placeholder="Conditions (ex: garantie complémentaire requise)..." value={conditions} onChange={(e) => setConditions(e.target.value)}
                  className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm mb-4 h-16 bg-white" />
              )}
              <textarea required minLength={5} placeholder="Justification de la décision..." value={justification} onChange={(e) => setJustification(e.target.value)}
                className="w-full border border-[var(--color-line)] rounded-sm px-3 py-2 text-sm mb-4 h-24 bg-white" />
              {error && <Alert>{error}</Alert>}
              <button type="submit" disabled={submitting} className="bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-5 py-2.5 rounded-sm text-sm font-medium disabled:opacity-40">
                {submitting ? 'Envoi...' : 'Valider la décision'}
              </button>
            </form>
          )}

          {decisionMade && (
            <div className="border-l-2 pt-1 pl-4 text-sm" style={{ borderColor: 'var(--color-trust-green)' }}>
              Décision enregistrée. <button onClick={() => navigate('/loans')} className="underline">Retour à la liste</button>
            </div>
          )}
        </>
      )}

      {history && (
        <div className="editorial-rule pt-8 mt-10">
          <h2 className="font-display text-lg mb-1">Historique du dossier</h2>
          <p className="text-xs text-[var(--color-mineral)] mb-4">
            {history.client_type === 'personne_morale' ? 'Parcours entreprise — double validation' : 'Parcours particulier'} · {history.customer_name}
          </p>
          <ol className="space-y-3">
            {history.transitions.map((transition, index) => (
              <li key={index} className="text-sm flex gap-3">
                <span className="font-mono-num text-xs text-[var(--color-mineral)] min-w-20">{transition.occurred_at ? formatDate(transition.occurred_at) : '—'}</span>
                <span>
                  <span className="font-medium">{STATUS_LABELS[transition.to_status] ?? transition.to_status}</span>
                  <span className="text-[var(--color-mineral)]"> par {transition.actor_name ?? 'utilisateur inconnu'}</span>
                  <br />
                  <span className="text-xs text-[var(--color-mineral)]">{transition.reason}</span>
                </span>
              </li>
            ))}
          </ol>
        </div>
      )}
    </div>
  )
}
