// Types miroir exact des schémas Pydantic backend v2

export type Role =
  | 'admin' | 'analyst' | 'supervisor' | 'pme_director' | 'credit_committee'
  | 'back_office' | 'compliance_officer' | 'auditor'
  | 'risques' | 'controle_interne' | 'direction'

export interface User {
  id: string
  email: string
  full_name: string
  role: Role
  // LOT 1.A — périmètre d'agence des rôles superviseur et back-office.
  agency: string | null
  is_active: boolean
  created_at: string
  mfa_enabled?: boolean
  // Mode démonstration : vrais uniquement pour la session de démo.
  is_demo?: boolean
  // 'account' = compte de démonstration ; 'guest' = mode démo libre.
  demo_mode?: DemoMode | null
  demo_expires_at?: string | null
}

export type DemoMode = 'account' | 'guest'

// LOT 1 — le jeton n'est plus renvoyé dans le corps : il est porté par un cookie
// HttpOnly. Seul le rôle est transmis pour l'affichage après connexion.
// LOT 5B — peut porter un défi MFA avant création de session complète.
export interface DemoSessionInfo {
  demo: boolean
  mode: DemoMode
  role: Role
  user: {
    id: string
    email: string
    full_name: string
    role: Role
    agency: string | null
  }
  expires_at: string
  absolute_expires_at: string
  inactivity_minutes: number
  message: string
}

export interface Token {
  token_type: string
  role: Role
  mfa_required?: boolean
  mfa_challenge?: string | null
  message?: string | null
}

export interface MfaEnrollOut {
  secret: string
  provisioning_uri: string
  issuer: string
}

// ---------------------------------------------------------------------------
// Client (personne physique / morale) + sous-objets imbriqués
// ---------------------------------------------------------------------------
export type ClientType = 'personne_physique' | 'personne_morale'
export type Segment = 'particulier' | 'pme' | 'entreprise'
export type Gender = 'M' | 'F' | 'autre'
export type MaritalStatus = 'celibataire' | 'marie' | 'divorce' | 'veuf'
export type EmploymentStatus = 'salarie_prive' | 'fonctionnaire' | 'independant' | 'entrepreneur' | 'retraite' | 'etudiant' | 'sans_emploi' | 'travailleur_informel'
export type ContractType = 'CDI' | 'CDD' | 'temporaire' | 'periode_essai'
export type LiabilityType = 'decouvert' | 'carte_credit' | 'microcredit' | 'credit_immobilier' | 'credit_auto' | 'credit_consommation' | 'autre_dette'
export type AssetType = 'immobilier_terrain' | 'immobilier_maison' | 'immobilier_appartement' | 'vehicule' | 'equipement_professionnel' | 'epargne' | 'placement' | 'compte_autre_etablissement' | 'autre_actif_professionnel'
export type DocumentType = 'cni' | 'passeport' | 'carte_consulaire' | 'attestation_identite'
export type AddressType = 'domicile' | 'travail' | 'precedente' | 'correspondance' | 'siege_social' | 'succursale'

export interface AddressIn {
  address_type: AddressType
  country: string
  city: string
  commune?: string
  address_line: string
  is_current: boolean
}

export interface IdentificationIn {
  document_type: DocumentType
  document_number: string
  issue_date?: string
  expiry_date?: string
  issuing_authority?: string
  issuing_country?: string
}

export interface HouseholdIn {
  marital_status: MaritalStatus
  matrimonial_regime?: string
  children_count: number
  dependents_count: number
  household_size: number
  spouse_employed?: boolean
  spouse_monthly_income_fcfa?: number
  household_charges_fcfa: number
  alimony_paid_fcfa: number
  alimony_received_fcfa: number
  financially_dependent_persons_count: number
}

export interface EmploymentIn {
  profession?: string
  professional_category?: string
  business_sector?: string
  employment_status: EmploymentStatus
  employer_name?: string
  employer_type?: 'public' | 'prive'
  contract_type?: ContractType
  hire_date?: string
  total_seniority_months: number
  current_employer_seniority_months: number
  employers_count_last_years: number
  recent_job_change: boolean
  employment_interruption: boolean
  single_income_dependency: boolean
  single_employer_dependency: boolean
}

export interface IncomeIn {
  monthly_income_fcfa: number
  net_salary_fcfa?: number
  bonuses_commissions_fcfa: number
  secondary_activity_income_fcfa: number
  commercial_income_fcfa: number
  agricultural_income_fcfa: number
  rental_income_fcfa: number
  investment_income_fcfa: number
  pension_income_fcfa: number
  spouse_income_fcfa: number
  remittance_income_fcfa: number
  other_regular_income_fcfa: number
  declared_income_fcfa?: number
  observed_account_inflow_fcfa?: number
}

export interface ExpensesIn {
  rent_fcfa: number
  food_fcfa: number
  transport_fcfa: number
  electricity_water_fcfa: number
  telecom_internet_fcfa: number
  education_fcfa: number
  health_fcfa: number
  insurance_fcfa: number
  professional_charges_fcfa: number
  other_regular_charges_fcfa: number
}

export interface LiabilityIn {
  liability_type: LiabilityType
  creditor_institution: string
  monthly_payment_fcfa: number
  remaining_balance_fcfa: number
}

export interface AssetIn {
  asset_type: AssetType
  description?: string
  declared_value_fcfa?: number
  estimated_value_fcfa?: number
  owner_type?: 'proprietaire' | 'co_proprietaire'
  associated_debt_fcfa: number
}

// ---------------------------------------------------------------------------
// LOT 3A : Personnes morales (Entreprises)
// ---------------------------------------------------------------------------
export interface BusinessStakeholderIn {
  full_name: string
  id_document_type: string
  id_document_number?: string
  role_title: string
  is_legal_representative: boolean
  is_beneficial_owner: boolean
  // LOT 3A — la part peut être inconnue : elle reste absente, jamais 0.
  ownership_percent?: number
  is_pep: boolean
}

export interface BusinessFinancialsIn {
  fiscal_year: number
  closing_date?: string
  revenue_fcfa: number
  ebitda_fcfa: number
  ebit_fcfa: number
  depreciation_amortization_fcfa: number
  financial_charges_fcfa: number
  net_income_fcfa: number
  equity_fcfa: number
  total_assets_fcfa: number
  financial_debt_fcfa: number
  cash_fcfa: number
  inventory_fcfa: number
  accounts_receivable_fcfa: number
  supplier_debt_fcfa: number
  certification_status: 'certifie_sans_reserve' | 'certifie_avec_reserves' | 'non_certifie' | 'en_cours'
  data_source: string
  source_document?: string
}

export interface CompanyTopClientIn {
  fiscal_year: number
  client_rank: number
  client_name: string
  revenue_share_percent: number
  sales_volume_fcfa?: number
}

export interface CompanyCommitmentIn {
  creditor_name: string
  commitment_type: string
  outstanding_balance_fcfa: number
  installment_amount_fcfa: number
  next_due_date?: string
  maturity_date?: string
}

export type DocumentStatus = 'recu' | 'verifie' | 'rejete' | 'expire'

export interface DocumentAttachmentIn {
  document_type: string
  file_name: string
  file_path: string
  status: DocumentStatus
  verification_notes?: string
  expiry_date?: string
}

export interface CustomerCreate {
  client_type: ClientType
  segment: Segment
  first_name?: string
  last_name?: string
  date_of_birth?: string
  gender?: Gender
  nationality?: string
  company_name?: string
  rccm_number?: string
  tax_id_dgi?: string
  incorporation_date?: string
  legal_form?: string
  business_sector?: string
  employee_count?: number
  company_seniority_months?: number
  phone_primary: string
  phone_secondary?: string
  email?: string
  branch?: string
  addresses: AddressIn[]
  identification: IdentificationIn[]
  household?: HouseholdIn
  employment?: EmploymentIn
  income?: IncomeIn
  expenses?: ExpensesIn
  liabilities: LiabilityIn[]
  assets: AssetIn[]
  stakeholders?: BusinessStakeholderIn[]
  financials?: BusinessFinancialsIn[]
  top_clients?: CompanyTopClientIn[]
  commitments?: CompanyCommitmentIn[]
  documents?: DocumentAttachmentIn[]
}

export interface Customer {
  id: string
  customer_number: string
  client_type: ClientType
  segment: Segment
  first_name?: string | null
  last_name?: string | null
  company_name?: string | null
  phone_primary: string
  compliance_status: string
  created_at: string
}

// LOT 2D/3A — fiche détaillée renvoyée par GET /customers/{id}.
export interface CustomerDetail extends Customer {
  rccm_number?: string | null
  tax_id_dgi?: string | null
  legal_form?: string | null
  incorporation_date?: string | null
  business_sector?: string | null
  employee_count?: number | null
  agency?: string | null
  client_knowledge_status: string
  client_knowledge_date?: string | null
  client_knowledge_reference?: string | null
}

export interface DocumentAttachment {
  id: string
  document_type: string
  file_name: string
  status: DocumentStatus
  verification_notes?: string | null
  expiry_date?: string | null
  verified_at?: string | null
  is_expired?: boolean
}

export interface InternalNotification {
  id: number
  notification_type: string
  title: string
  message: string
  link?: string | null
  read_at?: string | null
  created_at: string
}

export interface UserSession {
  id: string
  created_at: string
  last_seen_at?: string | null
  expires_at: string
  ip_hint?: string | null
}

export interface LoanType {
  id: number
  code: string
  label_fr: string
  segment: Segment
  min_rate_percent: number
  max_rate_percent: number
  max_duration_months: number
}

export type LoanPurpose = 'consommation_courante' | 'logement' | 'automobile' | 'etudes' | 'sante' | 'investissement_entreprise' | 'developpement_entreprise' | 'fonds_de_roulement' | 'achat_stock' | 'achat_equipement' | 'agriculture' | 'refinancement' | 'consolidation_dettes'

export type CollateralType =
  | 'hypotheque' | 'nantissement' | 'nantissement_materiel' | 'nantissement_fonds_commerce'
  | 'gage_stocks' | 'caution' | 'caution_solidaire' | 'garantie_personnelle' | 'garantie_bancaire' | 'assurance'

export interface CollateralIn {
  collateral_type: CollateralType
  owner_type?: 'proprietaire' | 'co_proprietaire'
  declared_value_fcfa?: number
  appraised_value_fcfa?: number
  estimated_value_fcfa?: number
  valuation_date?: string
  retention_rate_percent?: number
  lien_rank?: number
  liquidity_level?: 'faible' | 'moyen' | 'eleve'
  location?: string
}

export interface LoanApplicationCreate {
  customer_id: string
  loan_type_id: number
  requested_amount_fcfa: number
  duration_months: number
  proposed_rate_percent: number
  // LOT 2.A — composantes du TEG : tous les frais payés à l'origine et la prime
  // d'assurance doivent être saisis, sinon le contrôle d'usure est faux.
  fees_fcfa?: number
  insurance_fcfa?: number
  commission_fcfa?: number
  other_fees_fcfa?: number
  loan_purpose: LoanPurpose
  collateral: CollateralIn[]
}

// LOT 2.E — vocabulaire fermé des statuts de dossier (machine à états).
export type ApplicationStatus =
  | 'brouillon' | 'incomplet' | 'en_analyse' | 'en_revue' | 'en_attente_validation'
  | 'approuve' | 'refuse' | 'suspendu' | 'annule'

export interface LoanApplication {
  id: string
  customer_id: string
  loan_type_id: number
  requested_amount_fcfa: number
  duration_months: number
  proposed_rate_percent: number
  proposed_taeg_percent: number | null
  fees_fcfa: number
  insurance_fcfa: number
  commission_fcfa: number
  other_fees_fcfa: number
  loan_purpose: LoanPurpose
  status: ApplicationStatus
  usury_rate_compliant: boolean | null
  submitted_at: string
  // LOT 3C — renseigné par l'API, la table des demandes ne porte pas le type.
  client_type?: ClientType
}

export interface AffordabilityOut {
  dti_ratio: number
  pti_ratio: number
  lti_ratio: number
  foir_ratio: number
  disposable_income_fcfa: number
  repayment_capacity_fcfa: number
  remaining_living_amount_fcfa: number
  new_installment_fcfa: number
  meets_affordability_condition: boolean
  max_financeable_amount_fcfa: number
  // LOT 2B — détail du calcul et complétude du dossier.
  segment?: string | null
  retained_income_fcfa?: number | null
  minimum_living_fcfa?: number | null
  dependents_count?: number | null
  data_complete?: boolean | null
  missing_data?: string[] | null
}

// Scénario de choc : information seulement, jamais une décision.
export interface StressScenario {
  scenario_type: string
  stressed_disposable_income_fcfa: number
  stressed_dti_ratio: number
  passes_scenario: boolean
}

export type DecisionStatus =
  | 'approved' | 'approved_with_conditions' | 'manual_review' | 'declined'
  | 'fraud_hold' | 'compliance_hold' | 'kyc_incomplete'
  // LOT 3C — états propres au parcours entreprise.
  | 'incomplete' | 'under_review' | 'pending_second_validation'
export type RiskLevel = 'Faible' | 'Modere' | 'Eleve' | 'Tres_eleve' | 'a_evaluer' | 'indetermine'

// ---------------------------------------------------------------------------
// LOT 3C — analyse personne morale, validations et délégations
// ---------------------------------------------------------------------------
export interface BusinessRatioValue {
  value: string | null
  status: string
  unit?: string
  formula?: string
  reason?: string | null
}

export interface BusinessExercise {
  fiscal_year: number
  closing_date: string | null
  complete: boolean | null
  certification_status: string | null
  data_source: string | null
  missing_fields: string[]
  ratios: Record<string, BusinessRatioValue>
}

export interface BusinessRatio {
  label: string
  unit: string
  convention: string
  value: string | null
  status: string
  formula: string
  reason: string | null
  variants: Record<string, BusinessRatioValue>
}

export interface BusinessRule {
  code: string
  label: string
  ratio: string
  operator: string
  threshold: string
  unit: string
  value: string | null
  status: string
  blocking: boolean
  justification: string
  referential_version: string
  reason?: string
}

export interface BusinessAlert {
  code: string
  severity: 'critique' | 'avertissement' | 'information'
  message: string
  rule_code?: string
}

export interface MissingDataItem {
  code: string
  label: string
  section: string
  impact: string
}

export interface BusinessAnalysis {
  customer_id: string
  company_name: string | null
  analysis_date: string
  fiscal_year: number | null
  referential: {
    code: string
    label: string
    status: string
    effective_from: string
    approval: { reference: string | null; approved_by: string | null; approved_at: string | null }
    checksum_sha256: string
    source: string
    parameters: { bfr_days_basis: number; retained_conventions: Record<string, string> }
  }
  ratios: Record<string, BusinessRatio>
  exercises: BusinessExercise[]
  rules: BusinessRule[]
  overall_status: string
  alerts: BusinessAlert[]
  missing_data: MissingDataItem[]
  limits: string[]
  score_notice: string
}

export interface ApplicationValidation {
  id: string
  validation_rank: 1 | 2
  decision: 'approved' | 'approved_with_conditions' | 'declined'
  justification: string
  conditions: string | null
  validator_id: string
  validator_name: string
  delegated_amount_fcfa: string
  created_at: string | null
}

export interface DelegationInfo {
  eligible: boolean
  role: string
  max_amount_fcfa: string | null
  requires_double_validation: boolean
  approval_reference: string | null
  reason: string | null
  id?: string
  min_amount_fcfa?: string
  effective_from?: string
  effective_to?: string | null
}

export interface LoanApplicationListItem {
  id: string
  customer_id: string
  client_type: ClientType
  customer_number: string
  customer_name: string
  segment: Segment
  requested_amount_fcfa: number
  duration_months: number
  status: ApplicationStatus
  submitted_at: string
}

export interface LoanHistory {
  application_id: string
  client_type: ClientType | null
  customer_name: string | null
  transitions: {
    from_status: string | null
    to_status: string
    actor_id: string
    actor_name: string | null
    reason: string
    request_id: string | null
    occurred_at: string | null
  }[]
  validations: ApplicationValidation[]
}

export interface RuleReferentialSnapshot {
  code: string
  checksum_sha256?: string
  score_min?: number
  score_max?: number
  usury_threshold?: string
  usury_effective_from?: string | null
  rules?: {
    code: string
    label: string
    threshold: string | null
    operator: string | null
    blocking: boolean
    active: boolean
  }[]
}

export interface DecisionEngineResult {
  application: LoanApplication
  decision_status: DecisionStatus
  // LOT 4 — nom métier affiché. `score_final` reste dans le contrat pour les
  // clients historiques, mais n'est plus présenté comme un score de crédit.
  risk_index: number
  score_final?: number
  risk_level: RiskLevel
  // PD, LGD et perte attendue ne sont volontairement pas exposées : aucune n'est
  // calibrée sur des résultats observés (cf. documentation/audit_2026/05_cadrage_IA.md).
  // LOT 3C — null pour une personne morale : aucun indice unique n'est calculé.
  affordability: AffordabilityOut | null
  stress_scenarios?: StressScenario[]
  explanation: string
  factors: string[]
  // Version et seuils du référentiel utilisés pour ce dossier.
  referential?: RuleReferentialSnapshot
  // false si le dossier est incomplet ou l'identité non vérifiée : l'analyse est
  // alors indicative et ne doit pas être présentée comme fiable.
  analysis_reliable: boolean
  reliability_note: string | null
  client_type: ClientType
  company_analysis: BusinessAnalysis | null
  validations: ApplicationValidation[]
  delegation: DelegationInfo | null
  pending_second_validation: boolean
}

export interface CommitteeDecisionIn {
  final_decision: 'approved' | 'approved_with_conditions' | 'declined'
  justification: string
  conditions?: string
}

export interface DashboardStats {
  // LOT 1.A — « global », « agence » ou « portefeuille_personnel ».
  scope: 'global' | 'agence' | 'portefeuille_personnel'
  total_applications: number
  status_breakdown: Record<string, number>
  acceptance_rate_percent: number
  average_risk_index: number | null
  average_score?: number | null
  risk_distribution: Record<string, number>
  total_customers: number
  segment_distribution: Record<string, number>
  open_fraud_alerts: number
  // LOT 3C — les deux segments sont toujours exposés séparément.
  applications_by_client_type: Record<ClientType, number>
  status_breakdown_by_client_type: Record<ClientType, Record<string, number>>
  customers_by_client_type: Record<ClientType, number>
  average_risk_index_by_client_type: Record<ClientType, number | null>
  average_score_by_client_type?: Record<ClientType, number | null>
  company_pending_second_validation: number
  company_without_score: number
}

export interface AiStructuredExplanation {
  constat: string
  points_appui: string[]
  points_vigilance: string[]
  prochaine_etape: string
  position: 'suit_les_regles' | 'conteste_les_regles' | 'incertain'
}

export interface AiLoanSummary {
  application_id: string
  mode: 'disabled' | 'local' | 'gemini'
  provider: string
  model: string
  referential_version: string
  summary: string
  structured: AiStructuredExplanation
  rules: {
    suggested_decision: DecisionStatus
    risk_index: number
    risk_level: RiskLevel
    blocking_rule_codes: string[]
    referential_version: string
  }
  alignment: 'aligned' | 'contradicts' | 'unclear'
  conflict: {
    detected: boolean
    message: string
    rule_codes: string[]
    ai_position: string
    effective_decision: DecisionStatus
  } | null
  fallback: { used: boolean; reason: string | null } | null
  usage: Record<string, number>
}

export interface ApiError {
  detail:
    | string
    | { message: string; existing_customer_id?: string; existing_customer_number?: string; criterion?: string }
}


export interface ReportingIndicator<T = unknown> {
  value: T
  formula?: string
  formule?: string
  period?: string
  periode?: string
  population?: string
  calculable?: boolean
  [k: string]: unknown
}

export interface ReportingProfile {
  profile: string
  label?: string
  generated_at?: string
  synthetic_data: boolean
  nominative_data?: boolean
  synthetic_notice?: string
  indicators: Record<string, ReportingIndicator>
  journal_audit?: {
    chain_valid?: boolean
    first_invalid_sequence?: number | null
  }
  [k: string]: unknown
}
