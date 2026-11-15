export function formatFcfa(amount: number): string {
  return new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 0 }).format(amount) + ' FCFA'
}

export function formatPercent(ratio: number, decimals = 1): string {
  return (ratio * 100).toFixed(decimals) + ' %'
}

export function formatDate(isoDate: string): string {
  return new Intl.DateTimeFormat('fr-FR', { day: '2-digit', month: 'short', year: 'numeric' }).format(
    new Date(isoDate)
  )
}

export const RISK_LABELS: Record<string, string> = {
  Faible: 'Risque faible',
  Modere: 'Risque modéré',
  Eleve: 'Risque élevé',
  Tres_eleve: 'Risque très élevé',
}

// Recommandation du moteur (decision_status) — vocabulaire distinct de celui du dossier.
export const DECISION_LABELS: Record<string, string> = {
  approved: 'Approuvée',
  approved_with_conditions: 'Approuvée sous conditions',
  manual_review: 'Revue manuelle (comité)',
  declined: 'Refusée',
  fraud_hold: 'Bloquée — suspicion de fraude',
  compliance_hold: 'Bloquée — conformité',
  kyc_incomplete: 'KYC incomplet',
}

// LOT 2.E — statuts du dossier (machine à états), vocabulaire fermé.
export const STATUS_LABELS: Record<string, string> = {
  brouillon: 'Brouillon',
  incomplet: 'Incomplet',
  en_analyse: 'En analyse',
  en_revue: 'En revue',
  en_attente_validation: 'En attente de validation',
  approuve: 'Approuvé',
  refuse: 'Refusé',
  suspendu: 'Suspendu',
  annule: 'Annulé',
}

export function riskColorVar(riskLevel: string): string {
  const map: Record<string, string> = {
    Faible: 'var(--color-risk-faible)',
    Modere: 'var(--color-risk-modere)',
    Eleve: 'var(--color-risk-eleve)',
    Tres_eleve: 'var(--color-risk-tres-eleve)',
  }
  return map[riskLevel] ?? 'var(--color-mineral)'
}

export function decisionColorVar(decision: string): string {
  // Gère les deux vocabulaires : recommandation du moteur et statut du dossier.
  const favorable = ['approved', 'approved_with_conditions', 'approuve']
  const attention = [
    'manual_review', 'kyc_incomplete',
    'brouillon', 'incomplet', 'en_analyse', 'en_revue', 'en_attente_validation', 'suspendu',
  ]
  const defavorable = ['declined', 'fraud_hold', 'compliance_hold', 'refuse', 'annule']
  if (favorable.includes(decision)) return 'var(--color-risk-faible)'
  if (attention.includes(decision)) return 'var(--color-risk-modere)'
  if (defavorable.includes(decision)) return 'var(--color-risk-tres-eleve)'
  return 'var(--color-mineral)'
}

export const CLIENT_TYPE_LABELS: Record<string, string> = {
  personne_physique: 'Personne physique',
  personne_morale: 'Personne morale (entreprise)',
}

export const SEGMENT_LABELS: Record<string, string> = {
  particulier: 'Particulier',
  pme: 'PME',
  entreprise: 'Entreprise',
}
