import { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { getDashboardStats } from '../api/dashboard'
import { getReportingProfile } from '../api/reporting'
import type { DashboardStats, ReportingProfile, ReportingIndicator, Role } from '../types'
import { StatCard } from '../components/StatCard'
import { RiskDonut } from '../components/RiskDonut'
import { extractErrorMessage } from '../api/client'
import { SEGMENT_LABELS, STATUS_LABELS } from '../lib/formatters'
import { useAuth } from '../context/AuthContext'
import { Alert } from '../components/ui/Alert'
import { TableShell } from '../components/ui/TableShell'
import { Illustration } from '../components/ui/Illustration'

function profileForRole(role: Role | null): string | null {
  if (!role) return null
  if (role === 'analyst') return 'analyst'
  if (role === 'supervisor') return 'supervisor'
  if (role === 'risques' || role === 'controle_interne') return 'risques'
  if (role === 'direction') return 'direction'
  if (role === 'auditor') return 'audit'
  return null
}

function indMeta(ind?: ReportingIndicator): string {
  if (!ind) return ''
  const formula = ind.formule || ind.formula
  const period = ind.periode || ind.period
  const population = ind.population
  return [formula && `Formule : ${formula}`, period && `Période : ${period}`, population && `Population : ${population}`]
    .filter(Boolean)
    .join(' | ')
}

function IndicatorTable({ indicators }: { indicators: Record<string, ReportingIndicator> }) {
  const rows = Object.entries(indicators || {})
  if (rows.length === 0) return null
  return (
    <div className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6 mb-6">
      <h2 className="font-display text-lg mb-3">Indicateurs (formule, période, population)</h2>
      <TableShell label="Indicateurs, formule, période et population" minWidth="44rem">
          <thead>
            <tr className="text-left text-xs uppercase tracking-wide text-[var(--color-mineral)]">
              <th className="py-2 pr-3">Indicateur</th>
              <th className="py-2 pr-3">Valeur</th>
              <th className="py-2 pr-3">Formule</th>
              <th className="py-2 pr-3">Période</th>
              <th className="py-2">Population</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(([k, ind]) => (
              <tr key={k} className="border-t border-[var(--color-line)] align-top">
                <td className="py-2 pr-3 font-medium">{k.replace(/_/g, ' ')}</td>
                <td className="py-2 pr-3 font-mono-num whitespace-pre-wrap">
                  {typeof ind.value === 'object' ? JSON.stringify(ind.value) : String(ind.value ?? '—')}
                </td>
                <td className="py-2 pr-3 text-xs">{ind.formule || ind.formula || '—'}</td>
                <td className="py-2 pr-3 text-xs">{ind.periode || ind.period || '—'}</td>
                <td className="py-2 text-xs">{ind.population || '—'}</td>
              </tr>
            ))}
          </tbody>
      </TableShell>
    </div>
  )
}

function DashboardBanner() {
  return (
    <figure className="mb-6 overflow-hidden rounded-sm border border-[var(--color-line)] bg-white shadow-sm">
      <Illustration
        name="bandeau-tableau-de-bord"
        alt=""
        decorative
        className="h-28 w-full object-cover object-center sm:h-40 md:h-48"
        loading="eager"
      />
    </figure>
  )
}

export function DashboardPage() {
  const { role } = useAuth()
  const profile = useMemo(() => profileForRole(role), [role])
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [report, setReport] = useState<ReportingProfile | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    const load = async () => {
      try {
        if (profile) {
          const r = await getReportingProfile(profile)
          if (!cancelled) setReport(r)
        } else {
          const s = await getDashboardStats()
          if (!cancelled) setStats(s)
        }
      } catch (err) {
        if (!cancelled) setError(extractErrorMessage(err))
      }
    }
    load()
    return () => { cancelled = true }
  }, [profile])

  if (profile) {
    return (
      <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
        <DashboardBanner />
        <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <h1 className="font-display text-2xl">Tableau de bord — {report?.label || profile}</h1>
          {role === 'analyst' && (
            <Link to="/loans/new" className="self-start rounded-sm bg-[var(--color-charcoal)] px-4 py-2 text-sm font-medium text-[var(--color-ivory)] sm:self-auto">
              Nouvelle demande de crédit
            </Link>
          )}
        </div>
        {report?.synthetic_data && (
          <div className="mb-4 rounded-sm border border-amber-300 bg-amber-50 px-4 py-2 text-sm text-amber-900">
            {report.synthetic_notice || 'Données de test / environnement hors production.'}
          </div>
        )}
        {report?.nominative_data === false && (
          <div className="mb-4 rounded-sm border border-[var(--color-line)] bg-[var(--color-ivory-raised)] px-4 py-2 text-sm text-[var(--color-mineral)]">
            Vue direction : agrégats uniquement, sans données nominatives.
          </div>
        )}
        {error && <Alert>{error}</Alert>}
        {!report ? (
          <p className="text-[var(--color-mineral)]">Chargement...</p>
        ) : (
          <>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
              {Object.entries(report.indicators || {}).slice(0, 4).map(([k, ind]) => (
                <div key={k} className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-4" title={indMeta(ind)}>
                  <div className="text-xs uppercase tracking-wide text-[var(--color-mineral)] mb-1">{k.replace(/_/g, ' ')}</div>
                  <div className="font-mono-num text-lg">
                    {typeof ind.value === 'object' ? <span className="text-xs whitespace-pre-wrap">{JSON.stringify(ind.value)}</span> : String(ind.value ?? '—')}
                  </div>
                  <div className="text-[10px] text-[var(--color-mineral)] mt-1">formule/période/population : survoler le tableau</div>
                </div>
              ))}
            </div>
            <IndicatorTable indicators={report.indicators || {}} />
            {Array.isArray(report.dossiers) && (
              <div className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6 mb-6">
                <h2 className="font-display text-lg mb-3">Dossiers</h2>
                <ul className="space-y-1 text-sm">
                  {report.dossiers.slice(0, 30).map((d: any) => (
                    <li key={d.id} className="flex justify-between border-t border-[var(--color-line)] py-1">
                      <span>{String(d.id).slice(0, 8)}… — {d.statut || d.status || ''}</span>
                      <span className="font-mono-num">{d.montant_fcfa ?? d.requested_amount_fcfa ?? ''} — {d.delai_jours != null ? `${d.delai_jours} j` : ''}</span>
                    </li>
                  ))}
                  {report.dossiers.length === 0 && <li className="text-[var(--color-mineral)]">Aucun dossier.</li>}
                </ul>
              </div>
            )}
            {report.journal_audit && (
              <div className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6 mb-6">
                <h2 className="font-display text-lg mb-2">Journal, rejeu des décisions, double validation</h2>
                <p className="text-xs text-[var(--color-mineral)] mb-2">Journal chaîné : {report.journal_audit.chain_valid ? 'intègre (échantillon)' : `anomalie (${report.journal_audit.first_invalid_sequence ?? '?'})`}</p>
                <p className="text-xs">Décisions rejouables : {Array.isArray(report.rejeu_decisions) ? report.rejeu_decisions.length : 0} — Doubles validations : {Array.isArray(report.double_validations) ? report.double_validations.length : 0}</p>
              </div>
            )}
          </>
        )}
      </div>
    )
  }

  // Legacy dashboard (admin / autres rôles non Lot 5C)
  const pendingReview = stats
    ? (stats.status_breakdown.en_revue ?? 0) + (stats.status_breakdown.en_attente_validation ?? 0)
    : 0
  const ppApplications = stats?.applications_by_client_type?.personne_physique ?? 0
  const pmApplications = stats?.applications_by_client_type?.personne_morale ?? 0
  const ppCustomers = stats?.customers_by_client_type?.personne_physique ?? 0
  const pmCustomers = stats?.customers_by_client_type?.personne_morale ?? 0
  const ppScore = stats?.average_risk_index_by_client_type?.personne_physique ?? null
  const ppStatuses = stats?.status_breakdown_by_client_type?.personne_physique ?? {}
  const pmStatuses = stats?.status_breakdown_by_client_type?.personne_morale ?? {}

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <DashboardBanner />
      <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="font-display text-2xl">Tableau de bord</h1>
        <Link to="/loans/new" className="self-start rounded-sm bg-[var(--color-charcoal)] px-4 py-2 text-sm font-medium text-[var(--color-ivory)] sm:self-auto">
          Nouvelle demande de crédit
        </Link>
      </div>
      {error && <Alert>{error}</Alert>}
      {!stats ? (
        <p className="text-[var(--color-mineral)]">Chargement...</p>
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <StatCard label="Demandes totales" value={String(stats.total_applications)} />
            <StatCard label="Taux d'acceptation" value={`${stats.acceptance_rate_percent}%`} />
            <StatCard label="Indice de risque moyen — particuliers" value={ppScore !== null ? ppScore.toFixed(0) : '—'} sublabel="issu de règles, sur 850" />
            <StatCard label="En revue" value={String(pendingReview)} />
          </div>
          <div className="grid grid-cols-1 gap-4 mb-8 sm:grid-cols-2">
            <StatCard label="Clients particuliers" value={String(ppCustomers)} />
            <StatCard label="Clients entreprises" value={String(pmCustomers)} />
            <StatCard label="Entreprises — 2e validation attendue" value={String(stats.company_pending_second_validation)} />
            <StatCard label="Alertes fraude ouvertes" value={String(stats.open_fraud_alerts)} />
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
            <div className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
              <h2 className="font-display text-lg mb-1">Particuliers</h2>
              <p className="text-xs text-[var(--color-mineral)] mb-4">Indice issu de règles et analyse d'endettement.</p>
              <ul className="space-y-2 text-sm">
                <li className="flex justify-between"><span>Demandes</span><span className="font-mono-num">{ppApplications}</span></li>
                <li className="flex justify-between"><span>En revue</span><span className="font-mono-num">{ppStatuses.en_revue ?? 0}</span></li>
                <li className="flex justify-between"><span>En attente de validation</span><span className="font-mono-num">{ppStatuses.en_attente_validation ?? 0}</span></li>
                <li className="flex justify-between"><span>Indice de risque moyen</span><span className="font-mono-num">{ppScore !== null ? ppScore.toFixed(1) : '—'}</span></li>
              </ul>
            </div>
            <div className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
              <h2 className="font-display text-lg mb-1">Entreprises</h2>
              <p className="text-xs text-[var(--color-mineral)] mb-4">Ratios par exercice, aucun indice unique, double validation.</p>
              <ul className="space-y-2 text-sm">
                <li className="flex justify-between"><span>Demandes</span><span className="font-mono-num">{pmApplications}</span></li>
                <li className="flex justify-between"><span>En revue</span><span className="font-mono-num">{pmStatuses.en_revue ?? 0}</span></li>
                <li className="flex justify-between"><span>2e validation attendue</span><span className="font-mono-num">{pmStatuses.en_attente_validation ?? 0}</span></li>
                <li className="flex justify-between"><span>Dossiers sans indice unique</span><span className="font-mono-num">{stats.company_without_score}</span></li>
              </ul>
            </div>
          </div>
          <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
            <div className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
              <h2 className="font-display text-lg mb-4">Répartition des risques — particuliers</h2>
              <RiskDonut distribution={stats.risk_distribution} />
            </div>
            <div className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
              <h2 className="font-display text-lg mb-4">Portefeuille par segment</h2>
              <ul className="space-y-2">
                {Object.entries(stats.segment_distribution).map(([seg, count]) => (
                  <li key={seg} className="flex justify-between text-sm">
                    <span>{SEGMENT_LABELS[seg] ?? seg}</span>
                    <span className="font-mono-num">{count}</span>
                  </li>
                ))}
              </ul>
              <div className="mt-5 pt-4 border-t border-[var(--color-line)]">
                <p className="text-xs font-mono-num uppercase tracking-wide text-[var(--color-mineral)] mb-2">Statuts entreprises</p>
                <ul className="space-y-1">
                  {Object.entries(pmStatuses).length === 0 && <li className="text-xs text-[var(--color-mineral)]">Aucun dossier entreprise.</li>}
                  {Object.entries(pmStatuses).map(([status, count]) => (
                    <li key={status} className="flex justify-between text-xs">
                      <span>{STATUS_LABELS[status] ?? status}</span>
                      <span className="font-mono-num">{count}</span>
                    </li>
                  ))}
                </ul>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  )
}
