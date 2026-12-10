import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import { createCustomer } from '../api/customers'
import { extractErrorMessage } from '../api/client'
import { Alert } from '../components/ui/Alert'
import type {
  CustomerCreate, LiabilityIn, ClientType,
  BusinessStakeholderIn, BusinessFinancialsIn, CompanyTopClientIn, CompanyCommitmentIn,
  DocumentAttachmentIn, DocumentStatus,
} from '../types'

// ---------------------------------------------------------------------------
// LOT 3A — brouillons de saisie. Aucun montant, aucune part et aucun statut
// financier n'est pré-rempli : une valeur absente reste vide et bloque la
// soumission, sauf choix explicite d'enregistrer un dossier incomplet.
// ---------------------------------------------------------------------------
type FinancialDraft = {
  fiscal_year: number
  closing_date: string
  revenue_fcfa: number | ''
  ebitda_fcfa: number | ''
  ebit_fcfa: number | ''
  depreciation_amortization_fcfa: number | ''
  financial_charges_fcfa: number | ''
  net_income_fcfa: number | ''
  equity_fcfa: number | ''
  total_assets_fcfa: number | ''
  financial_debt_fcfa: number | ''
  cash_fcfa: number | ''
  inventory_fcfa: number | ''
  accounts_receivable_fcfa: number | ''
  supplier_debt_fcfa: number | ''
  certification_status: BusinessFinancialsIn['certification_status'] | ''
  data_source: string
  source_document: string
}

type TopClientDraft = {
  fiscal_year: number
  client_rank: number
  client_name: string
  revenue_share_percent: number | ''
}

type CommitmentDraft = {
  creditor_name: string
  commitment_type: string
  outstanding_balance_fcfa: number | ''
  installment_amount_fcfa: number | ''
  next_due_date: string
  maturity_date: string
}

type DocumentDraft = {
  document_type: string
  file_name: string
  file_path: string
  status: DocumentStatus
  verification_notes: string
  expiry_date: string
}

const FINANCIAL_FIELDS: { key: keyof FinancialDraft; label: string }[] = [
  { key: 'revenue_fcfa', label: "1. Chiffre d'affaires" },
  { key: 'ebitda_fcfa', label: "2. Excédent brut d'exploitation (EBE)" },
  { key: 'ebit_fcfa', label: "3. Résultat d'exploitation (REX)" },
  { key: 'depreciation_amortization_fcfa', label: '4. Dotations aux amortissements' },
  { key: 'financial_charges_fcfa', label: '5. Charges financières' },
  { key: 'net_income_fcfa', label: '6. Résultat net' },
  { key: 'equity_fcfa', label: '7. Fonds propres' },
  { key: 'total_assets_fcfa', label: '8. Total du bilan' },
  { key: 'financial_debt_fcfa', label: '9. Dettes financières' },
  { key: 'cash_fcfa', label: '10. Trésorerie' },
  { key: 'inventory_fcfa', label: '11. Stocks' },
  { key: 'accounts_receivable_fcfa', label: '12. Créances clients' },
  { key: 'supplier_debt_fcfa', label: '13. Dettes fournisseurs' },
]

const NUMERIC_FINANCIAL_KEYS = FINANCIAL_FIELDS.map((f) => f.key)

function blankFinancial(year: number): FinancialDraft {
  return {
    fiscal_year: year,
    closing_date: '',
    revenue_fcfa: '',
    ebitda_fcfa: '',
    ebit_fcfa: '',
    depreciation_amortization_fcfa: '',
    financial_charges_fcfa: '',
    net_income_fcfa: '',
    equity_fcfa: '',
    total_assets_fcfa: '',
    financial_debt_fcfa: '',
    cash_fcfa: '',
    inventory_fcfa: '',
    accounts_receivable_fcfa: '',
    supplier_debt_fcfa: '',
    certification_status: '',
    data_source: '',
    source_document: '',
  }
}

function blankFinancials(): FinancialDraft[] {
  const year = new Date().getFullYear()
  return [year - 2, year - 1, year].map(blankFinancial)
}

function blankTopClients(): TopClientDraft[] {
  const year = new Date().getFullYear()
  return [1, 2, 3].map((rank) => ({
    fiscal_year: year,
    client_rank: rank,
    client_name: '',
    revenue_share_percent: '',
  }))
}

const emptyStakeholder: BusinessStakeholderIn = {
  full_name: '',
  id_document_type: 'cni',
  id_document_number: '',
  role_title: '',
  is_legal_representative: true,
  is_beneficial_owner: false,
  ownership_percent: undefined,
  is_pep: false,
}

const emptyCommitment: CommitmentDraft = {
  creditor_name: '',
  commitment_type: 'credit_moyen_terme',
  outstanding_balance_fcfa: '',
  installment_amount_fcfa: '',
  next_due_date: '',
  maturity_date: '',
}

const emptyDocument: DocumentDraft = {
  document_type: 'rccm',
  file_name: '',
  file_path: '',
  status: 'recu',
  verification_notes: '',
  expiry_date: '',
}

const emptyForm: CustomerCreate = {
  client_type: 'personne_physique',
  segment: 'particulier',
  phone_primary: '',
  addresses: [{ address_type: 'domicile', country: "Côte d'Ivoire", city: 'Abidjan', address_line: '', is_current: true }],
  identification: [{ document_type: 'cni', document_number: '' }],
  household: { marital_status: 'celibataire', children_count: 0, dependents_count: 0, household_size: 1, household_charges_fcfa: 0, alimony_paid_fcfa: 0, alimony_received_fcfa: 0, financially_dependent_persons_count: 0 },
  employment: { employment_status: 'salarie_prive', total_seniority_months: 0, current_employer_seniority_months: 0, employers_count_last_years: 0, recent_job_change: false, employment_interruption: false, single_income_dependency: false, single_employer_dependency: false },
  income: { monthly_income_fcfa: 0, bonuses_commissions_fcfa: 0, secondary_activity_income_fcfa: 0, commercial_income_fcfa: 0, agricultural_income_fcfa: 0, rental_income_fcfa: 0, investment_income_fcfa: 0, pension_income_fcfa: 0, spouse_income_fcfa: 0, remittance_income_fcfa: 0, other_regular_income_fcfa: 0 },
  expenses: { rent_fcfa: 0, food_fcfa: 0, transport_fcfa: 0, electricity_water_fcfa: 0, telecom_internet_fcfa: 0, education_fcfa: 0, health_fcfa: 0, insurance_fcfa: 0, professional_charges_fcfa: 0, other_regular_charges_fcfa: 0 },
  liabilities: [],
  assets: [],
  stakeholders: [{ ...emptyStakeholder }],
  financials: [],
  top_clients: [],
  commitments: [],
  documents: [],
}

const emptyLiability: LiabilityIn = { liability_type: 'credit_consommation', creditor_institution: '', monthly_payment_fcfa: 0, remaining_balance_fcfa: 0 }

const inputClass = 'w-full border border-[var(--color-line)] rounded-sm px-3 py-2 bg-white text-sm focus:outline-none focus:ring-1 focus:ring-[var(--color-charcoal)]'
const labelClass = 'block text-xs font-mono-num uppercase tracking-wide mb-1 text-[var(--color-mineral)]'

function financialMissing(fin: FinancialDraft): string[] {
  const missing = NUMERIC_FINANCIAL_KEYS
    .filter((key) => fin[key] === '')
    .map((key) => FINANCIAL_FIELDS.find((f) => f.key === key)?.label ?? String(key))
  if (!fin.certification_status) missing.push('statut de certification')
  if (!fin.data_source.trim()) missing.push('source des états financiers')
  return missing
}

function toFinancial(fin: FinancialDraft): BusinessFinancialsIn {
  const number = (value: number | '') => Number(value)
  return {
    fiscal_year: fin.fiscal_year,
    closing_date: fin.closing_date || undefined,
    revenue_fcfa: number(fin.revenue_fcfa),
    ebitda_fcfa: number(fin.ebitda_fcfa),
    ebit_fcfa: number(fin.ebit_fcfa),
    depreciation_amortization_fcfa: number(fin.depreciation_amortization_fcfa),
    financial_charges_fcfa: number(fin.financial_charges_fcfa),
    net_income_fcfa: number(fin.net_income_fcfa),
    equity_fcfa: number(fin.equity_fcfa),
    total_assets_fcfa: number(fin.total_assets_fcfa),
    financial_debt_fcfa: number(fin.financial_debt_fcfa),
    cash_fcfa: number(fin.cash_fcfa),
    inventory_fcfa: number(fin.inventory_fcfa),
    accounts_receivable_fcfa: number(fin.accounts_receivable_fcfa),
    supplier_debt_fcfa: number(fin.supplier_debt_fcfa),
    certification_status: fin.certification_status as BusinessFinancialsIn['certification_status'],
    data_source: fin.data_source.trim(),
    source_document: fin.source_document.trim() || undefined,
  }
}

export function CustomerNewPage() {
  const navigate = useNavigate()
  const [form, setForm] = useState<CustomerCreate>(emptyForm)
  const [financials, setFinancials] = useState<FinancialDraft[]>(blankFinancials)
  const [topClients, setTopClients] = useState<TopClientDraft[]>(blankTopClients)
  const [commitments, setCommitments] = useState<CommitmentDraft[]>([])
  const [documents, setDocuments] = useState<DocumentDraft[]>([])
  const [allowIncomplete, setAllowIncomplete] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)
  const [existingCustomer, setExistingCustomer] = useState<{ id: string; number: string } | null>(null)

  function update<K extends keyof CustomerCreate>(key: K, value: CustomerCreate[K]) {
    setForm((f) => ({ ...f, [key]: value }))
  }
  function updateAddress(key: string, value: string) {
    setForm((f) => ({ ...f, addresses: [{ ...f.addresses[0], [key]: value }] }))
  }
  function updateHousehold(key: string, value: unknown) {
    setForm((f) => ({ ...f, household: { ...f.household!, [key]: value } }))
  }
  function updateEmployment(key: string, value: unknown) {
    setForm((f) => ({ ...f, employment: { ...f.employment!, [key]: value } }))
  }
  function updateIncome(key: string, value: number) {
    setForm((f) => ({ ...f, income: { ...f.income!, [key]: value } }))
  }
  function updateExpenses(key: string, value: number) {
    setForm((f) => ({ ...f, expenses: { ...f.expenses!, [key]: value } }))
  }

  function setClientType(t: ClientType) {
    setForm((f) => ({
      ...f,
      client_type: t,
      segment: t === 'personne_morale' ? 'pme' : 'particulier',
      household: t === 'personne_physique' ? f.household ?? emptyForm.household : undefined,
      employment: t === 'personne_physique' ? f.employment ?? emptyForm.employment : undefined,
      income: t === 'personne_physique' ? f.income ?? emptyForm.income : undefined,
      stakeholders: t === 'personne_morale'
        ? (f.stakeholders && f.stakeholders.length > 0 ? f.stakeholders : [{ ...emptyStakeholder }])
        : f.stakeholders,
      addresses: [{
        ...f.addresses[0],
        address_type: t === 'personne_morale' ? 'siege_social' : 'domicile',
      }],
    }))
    setAllowIncomplete(false)
  }

  // Dirigeants
  function addStakeholder() {
    setForm((f) => ({ ...f, stakeholders: [...(f.stakeholders ?? []), { ...emptyStakeholder }] }))
  }
  function updateStakeholder(idx: number, key: keyof BusinessStakeholderIn, value: unknown) {
    setForm((f) => {
      const list = [...(f.stakeholders ?? [])]
      list[idx] = { ...list[idx], [key]: value }
      return { ...f, stakeholders: list }
    })
  }
  function removeStakeholder(idx: number) {
    setForm((f) => ({ ...f, stakeholders: (f.stakeholders ?? []).filter((_, i) => i !== idx) }))
  }

  // États financiers
  function updateFinancial(idx: number, key: keyof FinancialDraft, value: unknown) {
    setFinancials((list) => {
      const next = [...list]
      next[idx] = { ...next[idx], [key]: value }
      return next
    })
  }

  // Top clients
  function updateTopClient(idx: number, key: keyof TopClientDraft, value: unknown) {
    setTopClients((list) => {
      const next = [...list]
      next[idx] = { ...next[idx], [key]: value }
      return next
    })
  }

  // Engagements bancaires
  function addCommitment() { setCommitments((list) => [...list, { ...emptyCommitment }]) }
  function updateCommitment(idx: number, key: keyof CommitmentDraft, value: unknown) {
    setCommitments((list) => {
      const next = [...list]
      next[idx] = { ...next[idx], [key]: value }
      return next
    })
  }
  function removeCommitment(idx: number) {
    setCommitments((list) => list.filter((_, i) => i !== idx))
  }

  // Justificatifs
  function addDocument() { setDocuments((list) => [...list, { ...emptyDocument }]) }
  function updateDocument(idx: number, key: keyof DocumentDraft, value: unknown) {
    setDocuments((list) => {
      const next = [...list]
      next[idx] = { ...next[idx], [key]: value }
      return next
    })
  }
  function removeDocument(idx: number) {
    setDocuments((list) => list.filter((_, i) => i !== idx))
  }

  // Dettes & Actifs pour particuliers
  function addLiability() { setForm((f) => ({ ...f, liabilities: [...f.liabilities, { ...emptyLiability }] })) }
  function updateLiability(i: number, key: keyof LiabilityIn, value: string | number) {
    setForm((f) => { const l = [...f.liabilities]; l[i] = { ...l[i], [key]: value }; return { ...f, liabilities: l } })
  }
  function removeLiability(i: number) { setForm((f) => ({ ...f, liabilities: f.liabilities.filter((_, idx) => idx !== i) })) }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault()
    setError(null)
    setExistingCustomer(null)
    const isPhysique = form.client_type === 'personne_physique'

    const payload: CustomerCreate = {
      ...form,
      // Un particulier ne porte aucune donnée d'entreprise : ne pas envoyer le
      // modèle vide de dirigeant ni la pièce d'identité vide au serveur.
      stakeholders: isPhysique ? [] : (form.stakeholders ?? []),
      identification: isPhysique ? form.identification : [],
      financials: [],
      top_clients: [],
      commitments: [],
      documents: [],
    }

    if (!isPhysique) {
      const incomplete = financials.filter((fin) => financialMissing(fin).length > 0)
      if (incomplete.length > 0 && !allowIncomplete) {
        setError(
          `Valeurs manquantes sur les exercices ${incomplete.map((f) => f.fiscal_year).join(', ')}. ` +
          "Aucune valeur ne sera inventée : complétez-les ou cochez explicitement « enregistrer en dossier incomplet ».",
        )
        return
      }

      const startedTopClients = topClients.filter(
        (tc) => tc.client_name.trim() !== '' || tc.revenue_share_percent !== '',
      )
      for (const tc of startedTopClients) {
        if (!tc.client_name.trim()) {
          setError(`Rang #${tc.client_rank} : le nom du client principal est manquant.`)
          return
        }
        if (tc.revenue_share_percent === '') {
          setError(`Client principal « ${tc.client_name} » : la part du CA est manquante (ne pas la remplacer par 0).`)
          return
        }
      }

      const startedCommitments = commitments.filter(
        (c) => c.creditor_name.trim() !== '' || c.outstanding_balance_fcfa !== ''
          || c.installment_amount_fcfa !== '' || c.next_due_date !== '' || c.maturity_date !== '',
      )
      for (const commitment of startedCommitments) {
        if (!commitment.creditor_name.trim()) {
          setError('Un engagement commencé doit désigner son créancier.')
          return
        }
        if (commitment.outstanding_balance_fcfa === '' || commitment.installment_amount_fcfa === '') {
          setError(`Engagement « ${commitment.creditor_name} » : solde ou échéance manquant.`)
          return
        }
      }

      const startedDocuments = documents.filter(
        (d) => d.file_name.trim() !== '' || d.file_path.trim() !== '' || d.verification_notes.trim() !== '',
      )
      for (const doc of startedDocuments) {
        if (!doc.file_name.trim()) {
          setError('Un justificatif commencé doit porter un nom de fichier.')
          return
        }
        if (doc.status === 'rejete' && !doc.verification_notes.trim()) {
          setError(`Justificatif « ${doc.file_name} » : un motif de rejet est obligatoire.`)
          return
        }
      }

      payload.financials = financials
        .filter((fin) => financialMissing(fin).length === 0)
        .map(toFinancial)
      payload.top_clients = startedTopClients.map<CompanyTopClientIn>((tc) => ({
        fiscal_year: tc.fiscal_year,
        client_rank: tc.client_rank,
        client_name: tc.client_name.trim(),
        revenue_share_percent: Number(tc.revenue_share_percent),
      }))
      payload.commitments = startedCommitments.map<CompanyCommitmentIn>((c) => ({
        creditor_name: c.creditor_name.trim(),
        commitment_type: c.commitment_type,
        outstanding_balance_fcfa: Number(c.outstanding_balance_fcfa),
        installment_amount_fcfa: Number(c.installment_amount_fcfa),
        next_due_date: c.next_due_date || undefined,
        maturity_date: c.maturity_date || undefined,
      }))
      payload.documents = startedDocuments.map<DocumentAttachmentIn>((d) => ({
        document_type: d.document_type,
        file_name: d.file_name.trim(),
        file_path: d.file_path.trim() || `/uploads/${d.file_name.trim()}`,
        status: d.status,
        verification_notes: d.verification_notes.trim() || undefined,
        expiry_date: d.expiry_date || undefined,
      }))
    }

    setLoading(true)
    try {
      const customer = await createCustomer(payload)
      navigate(`/loans/new?customerId=${customer.id}`)
    } catch (err) {
      const detail = axios.isAxiosError(err) ? err.response?.data?.detail : undefined
      if (detail && typeof detail === 'object' && detail.existing_customer_id) {
        setExistingCustomer({ id: detail.existing_customer_id, number: detail.existing_customer_number })
      }
      setError(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  const isPhysique = form.client_type === 'personne_physique'

  return (
    <div className="mx-auto max-w-4xl px-4 py-8 sm:px-6 md:px-10 md:py-12">
      <h1 className="font-display text-2xl mb-6">Nouveau client</h1>

      <form onSubmit={handleSubmit} className="space-y-8">
        {/* Type de client */}
        <div className="flex flex-col gap-3 sm:flex-row">
          {(['personne_physique', 'personne_morale'] as ClientType[]).map((t) => (
            <button key={t} type="button" onClick={() => setClientType(t)}
              className="flex-1 px-4 py-3 rounded-sm text-sm font-medium border-2 transition-colors"
              style={t === form.client_type ? { borderColor: 'var(--color-charcoal)', backgroundColor: 'var(--color-charcoal)', color: 'var(--color-ivory)' } : { borderColor: 'var(--color-line)', color: 'var(--color-mineral)' }}>
              {t === 'personne_physique' ? 'Particulier (Personne physique)' : 'Entreprise (Personne morale)'}
            </button>
          ))}
        </div>

        {/* SECTION 1 : IDENTITÉ & IMMATRICULATION */}
        <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
          <legend className="font-display text-base px-2">
            {isPhysique ? 'Identité du particulier' : "Immatriculation & caractéristiques de l'entreprise"}
          </legend>
          {isPhysique ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div><label className={labelClass}>Prénom</label><input required className={inputClass} value={form.first_name ?? ''} onChange={(e) => update('first_name', e.target.value)} /></div>
              <div><label className={labelClass}>Nom</label><input required className={inputClass} value={form.last_name ?? ''} onChange={(e) => update('last_name', e.target.value)} /></div>
              <div><label className={labelClass}>Date de naissance</label><input required type="date" className={inputClass} value={form.date_of_birth ?? ''} onChange={(e) => update('date_of_birth', e.target.value)} /></div>
              <div><label className={labelClass}>Sexe</label>
                <select className={inputClass} value={form.gender ?? ''} onChange={(e) => update('gender', e.target.value as CustomerCreate['gender'])}>
                  <option value="">—</option><option value="M">M</option><option value="F">F</option><option value="autre">Autre</option>
                </select>
              </div>
              <div><label className={labelClass}>Nationalité</label><input className={inputClass} value={form.nationality ?? ''} onChange={(e) => update('nationality', e.target.value)} /></div>
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="col-span-1 sm:col-span-2"><label className={labelClass}>Raison sociale</label><input required className={inputClass} placeholder="Ex: Société Ivoirienne de Négoce" value={form.company_name ?? ''} onChange={(e) => update('company_name', e.target.value)} /></div>
              <div><label className={labelClass}>Forme juridique</label>
                <select required className={inputClass} value={form.legal_form ?? 'SARL'} onChange={(e) => update('legal_form', e.target.value)}>
                  <option value="SARL">SARL (Société à responsabilité limitée)</option>
                  <option value="SA">SA (Société anonyme)</option>
                  <option value="SAS">SAS (Société par actions simplifiée)</option>
                  <option value="SNC">SNC (Société en nom collectif)</option>
                  <option value="GIE">GIE (Groupement d'intérêt économique)</option>
                </select>
              </div>
              <div><label className={labelClass}>Numéro RCCM (Greffe)</label><input required className={inputClass} placeholder="CI-ABJ-2022-B-12345" value={form.rccm_number ?? ''} onChange={(e) => update('rccm_number', e.target.value)} /></div>
              <div><label className={labelClass}>NIF / Compte contribuable (DGI)</label><input required className={inputClass} placeholder="0123456X" value={form.tax_id_dgi ?? ''} onChange={(e) => update('tax_id_dgi', e.target.value)} /></div>
              <div><label className={labelClass}>Date de création légale</label><input required type="date" className={inputClass} value={form.incorporation_date ?? ''} onChange={(e) => update('incorporation_date', e.target.value)} /></div>
              <div><label className={labelClass}>Secteur d'activité</label>
                <select required className={inputClass} value={form.business_sector ?? 'Commerce et Distribution'} onChange={(e) => update('business_sector', e.target.value)}>
                  <option value="Commerce et Distribution">Commerce et Distribution</option>
                  <option value="Industrie et Transformation">Industrie et Transformation</option>
                  <option value="BTP et Construction">BTP et Construction</option>
                  <option value="Services et Technologies">Services et Technologies</option>
                  <option value="Agriculture et Agro-industrie">Agriculture et Agro-industrie</option>
                  <option value="Transport et Logistique">Transport et Logistique</option>
                </select>
              </div>
              <div><label className={labelClass}>Effectif salarié</label><input required type="number" min={0} className={inputClass} value={form.employee_count ?? ''} onChange={(e) => update('employee_count', Number(e.target.value))} /></div>
            </div>
          )}
        </fieldset>

        {/* SECTION 2 : COORDONNÉES ET ADRESSE */}
        <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
          <legend className="font-display text-base px-2">
            {isPhysique ? 'Coordonnées & Domicile' : 'Coordonnées & Siège social'}
          </legend>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div><label className={labelClass}>Téléphone principal</label><input required className={inputClass} value={form.phone_primary} onChange={(e) => update('phone_primary', e.target.value)} /></div>
            <div><label className={labelClass}>Email</label><input type="email" className={inputClass} value={form.email ?? ''} onChange={(e) => update('email', e.target.value)} /></div>
            <div><label className={labelClass}>Ville</label><input required className={inputClass} value={form.addresses[0].city} onChange={(e) => updateAddress('city', e.target.value)} /></div>
            <div><label className={labelClass}>Commune / Quartier</label><input className={inputClass} value={form.addresses[0].commune ?? ''} onChange={(e) => updateAddress('commune', e.target.value)} /></div>
            <div className="col-span-1 sm:col-span-2"><label className={labelClass}>Adresse complète (rue, immeuble)</label><input required className={inputClass} value={form.addresses[0].address_line} onChange={(e) => updateAddress('address_line', e.target.value)} /></div>
          </div>
        </fieldset>

        {/* SECTION 3 : REPRÉSENTANTS LÉGAUX ET BÉNÉFICIAIRES EFFECTIFS */}
        {!isPhysique && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <div className="flex justify-between items-center mb-4">
              <legend className="font-display text-base px-2">Représentants légaux & bénéficiaires effectifs</legend>
              <button type="button" onClick={addStakeholder} className="text-xs border border-[var(--color-charcoal)] px-2 py-1 rounded-sm">+ Ajouter un dirigeant</button>
            </div>
            <div className="space-y-4">
              {(form.stakeholders ?? []).map((st, i) => (
                <div key={i} className="border border-[var(--color-line)] bg-white rounded-sm p-4 relative">
                  {i > 0 && (
                    <button type="button" onClick={() => removeStakeholder(i)} className="absolute top-2 right-2 text-xs text-[var(--color-terracotta)]">Supprimer</button>
                  )}
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                    <div className="col-span-1 sm:col-span-2"><label className={labelClass}>Nom et prénom</label><input required className={inputClass} value={st.full_name} onChange={(e) => updateStakeholder(i, 'full_name', e.target.value)} /></div>
                    <div><label className={labelClass}>Fonction</label><input required className={inputClass} placeholder="Gérant, DG, associé…" value={st.role_title} onChange={(e) => updateStakeholder(i, 'role_title', e.target.value)} /></div>
                    <div>
                      <label className={labelClass}>Type de pièce</label>
                      <select className={inputClass} value={st.id_document_type} onChange={(e) => updateStakeholder(i, 'id_document_type', e.target.value)}>
                        <option value="cni">CNI</option><option value="passeport">Passeport</option><option value="attestation_identite">Attestation</option>
                      </select>
                    </div>
                    <div><label className={labelClass}>N° Pièce d'identité</label><input className={inputClass} value={st.id_document_number ?? ''} onChange={(e) => updateStakeholder(i, 'id_document_number', e.target.value)} /></div>
                    <div><label className={labelClass}>Part du capital (%) — laisser vide si inconnue</label><input type="number" min={0} max={100} className={inputClass} value={st.ownership_percent ?? ''} onChange={(e) => updateStakeholder(i, 'ownership_percent', e.target.value === '' ? undefined : Number(e.target.value))} /></div>
                    <div className="col-span-1 flex gap-6 pt-2 sm:col-span-3">
                      <label className="flex items-center gap-2 text-xs">
                        <input type="checkbox" checked={st.is_legal_representative} onChange={(e) => updateStakeholder(i, 'is_legal_representative', e.target.checked)} />
                        Représentant légal habilité à signer
                      </label>
                      <label className="flex items-center gap-2 text-xs">
                        <input type="checkbox" checked={st.is_beneficial_owner} onChange={(e) => updateStakeholder(i, 'is_beneficial_owner', e.target.checked)} />
                        Bénéficiaire effectif (détention ou contrôle)
                      </label>
                      <label className="flex items-center gap-2 text-xs">
                        <input type="checkbox" checked={st.is_pep} onChange={(e) => updateStakeholder(i, 'is_pep', e.target.checked)} />
                        Personne politiquement exposée (PPE)
                      </label>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </fieldset>
        )}

        {/* SECTION 4 : ÉTATS FINANCIERS SYSCOHADA */}
        {!isPhysique && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <legend className="font-display text-base px-2">États financiers SYSCOHADA (3 exercices requis)</legend>
            <p className="text-xs text-[var(--color-mineral)] mb-4 -mt-2">
              Les 13 agrégats, le statut de certification et la source sont exigés pour chaque exercice.
              Une valeur absente n'est jamais remplacée : elle est signalée. Un dossier sans trois exercices
              complets passe au statut <strong>incomplet</strong>.
            </p>
            <div className="space-y-6">
              {financials.map((fin, i) => {
                const missing = financialMissing(fin)
                return (
                  <div key={i} className="border border-[var(--color-line)] bg-white rounded-sm p-4">
                    <div className="flex flex-wrap justify-between items-center gap-3 mb-3 border-b pb-2">
                      <div className="flex items-center gap-2">
                        <span className="font-medium text-sm">Exercice</span>
                        <input type="number" min={1900} max={2100} className="w-24 border border-[var(--color-line)] rounded-sm px-2 py-1 text-sm" value={fin.fiscal_year} onChange={(e) => updateFinancial(i, 'fiscal_year', Number(e.target.value))} />
                        <span className="text-xs text-[var(--color-mineral)]">Clôture</span>
                        <input type="date" className="border border-[var(--color-line)] rounded-sm px-2 py-1 text-sm" value={fin.closing_date} onChange={(e) => updateFinancial(i, 'closing_date', e.target.value)} />
                      </div>
                      {missing.length > 0 && (
                        <span className="text-xs" style={{ color: 'var(--color-terracotta)' }}>
                          {missing.length} valeur(s) manquante(s) — aucun montant inventé
                        </span>
                      )}
                    </div>
                    <div className="grid grid-cols-1 gap-3 text-xs sm:grid-cols-3">
                      {FINANCIAL_FIELDS.map((field) => (
                        <div key={String(field.key)}>
                          <label className={labelClass}>{field.label} (FCFA)</label>
                          <input
                            type="number"
                            className={inputClass}
                            value={fin[field.key] as number | ''}
                            onChange={(e) => updateFinancial(i, field.key, e.target.value === '' ? '' : Number(e.target.value))}
                          />
                        </div>
                      ))}
                    </div>
                    <div className="grid grid-cols-1 gap-3 mt-3 text-xs sm:grid-cols-3">
                      <div>
                        <label className={labelClass}>Statut de certification</label>
                        <select className={inputClass} value={fin.certification_status} onChange={(e) => updateFinancial(i, 'certification_status', e.target.value)}>
                          <option value="">— Choisir —</option>
                          <option value="certifie_sans_reserve">Certifié sans réserve</option>
                          <option value="certifie_avec_reserves">Certifié avec réserves</option>
                          <option value="non_certifie">Non certifié</option>
                          <option value="en_cours">Certification en cours</option>
                        </select>
                      </div>
                      <div>
                        <label className={labelClass}>Source des états</label>
                        <select className={inputClass} value={fin.data_source} onChange={(e) => updateFinancial(i, 'data_source', e.target.value)}>
                          <option value="">— Choisir —</option>
                          <option value="liasse_fiscale_syscohada">Liasse fiscale SYSCOHADA</option>
                          <option value="etats_financiers_certifies">États financiers certifiés</option>
                          <option value="declaration_dgi">Déclaration DGI</option>
                          <option value="releves_bancaires">Relevés bancaires</option>
                          <option value="autre">Autre</option>
                        </select>
                      </div>
                      <div>
                        <label className={labelClass}>Document source (optionnel)</label>
                        <input className={inputClass} placeholder="Référence de la liasse" value={fin.source_document} onChange={(e) => updateFinancial(i, 'source_document', e.target.value)} />
                      </div>
                    </div>
                  </div>
                )
              })}
            </div>
            {financials.some((fin) => financialMissing(fin).length > 0) && (
              <label className="flex items-start gap-2 text-xs mt-4">
                <input type="checkbox" checked={allowIncomplete} onChange={(e) => setAllowIncomplete(e.target.checked)} />
                <span>
                  Enregistrer malgré des états financiers incomplets. Le dossier passera au statut
                  <strong> incomplet</strong> ; les exercices incomplets ne seront pas enregistrés et aucune valeur ne sera inventée.
                </span>
              </label>
            )}
          </fieldset>
        )}

        {/* SECTION 5 : CONCENTRATION DU CHIFFRE D'AFFAIRES (TOP 3 CLIENTS) */}
        {!isPhysique && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <legend className="font-display text-base px-2">Part du CA des 3 premiers clients (Concentration)</legend>
            <p className="text-xs text-[var(--color-mineral)] mb-3">
              Laisser vide si le client n'est pas significatif. Ne pas saisir 0 à la place d'une part inconnue.
            </p>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              {topClients.map((tc, i) => (
                <div key={i} className="border border-[var(--color-line)] bg-white p-3 rounded-sm">
                  <span className="block font-mono-num text-xs text-[var(--color-mineral)] mb-2 font-medium">Rang #{tc.client_rank}</span>
                  <div className="space-y-2">
                    <div><label className={labelClass}>Exercice</label><input type="number" min={1900} max={2100} className={inputClass} value={tc.fiscal_year} onChange={(e) => updateTopClient(i, 'fiscal_year', Number(e.target.value))} /></div>
                    <div><label className={labelClass}>Client</label><input className={inputClass} placeholder="Nom du client" value={tc.client_name} onChange={(e) => updateTopClient(i, 'client_name', e.target.value)} /></div>
                    <div><label className={labelClass}>Part du CA (%)</label><input type="number" min={0} max={100} className={inputClass} value={tc.revenue_share_percent} onChange={(e) => updateTopClient(i, 'revenue_share_percent', e.target.value === '' ? '' : Number(e.target.value))} /></div>
                  </div>
                </div>
              ))}
            </div>
          </fieldset>
        )}

        {/* SECTION 6 : ENGAGEMENTS BANCAIRES EXISTANTS */}
        {!isPhysique && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <div className="flex justify-between items-center mb-4">
              <legend className="font-display text-base px-2">Engagements bancaires existants (créancier, solde, échéances)</legend>
              <button type="button" onClick={addCommitment} className="text-xs border border-[var(--color-charcoal)] px-2 py-1 rounded-sm">+ Ajouter une ligne de crédit</button>
            </div>
            {commitments.length > 0 ? (
              <div className="space-y-3">
                {commitments.map((com, i) => (
                  <div key={i} className="grid grid-cols-1 gap-3 bg-white sm:grid-cols-2 md:grid-cols-6 border border-[var(--color-line)] p-3 rounded-sm items-end">
                    <div className="col-span-1 sm:col-span-2"><label className={labelClass}>Établissement créancier</label><input required className={inputClass} placeholder="Ex: SGCI, Ecobank..." value={com.creditor_name} onChange={(e) => updateCommitment(i, 'creditor_name', e.target.value)} /></div>
                    <div><label className={labelClass}>Type</label>
                      <select className={inputClass} value={com.commitment_type} onChange={(e) => updateCommitment(i, 'commitment_type', e.target.value)}>
                        <option value="credit_moyen_terme">Crédit moyen terme</option>
                        <option value="credit_court_terme">Crédit court terme</option>
                        <option value="credit_bail">Crédit-bail</option>
                        <option value="decouvert">Découvert</option>
                        <option value="leasing">Leasing</option>
                        <option value="emprunt_obligataire">Emprunt obligataire</option>
                        <option value="autre">Autre</option>
                      </select>
                    </div>
                    <div><label className={labelClass}>Solde restant (FCFA)</label><input required type="number" min={0} className={inputClass} value={com.outstanding_balance_fcfa} onChange={(e) => updateCommitment(i, 'outstanding_balance_fcfa', e.target.value === '' ? '' : Number(e.target.value))} /></div>
                    <div><label className={labelClass}>Échéance périodique (FCFA)</label><input required type="number" min={0} className={inputClass} value={com.installment_amount_fcfa} onChange={(e) => updateCommitment(i, 'installment_amount_fcfa', e.target.value === '' ? '' : Number(e.target.value))} /></div>
                    <div><button type="button" onClick={() => removeCommitment(i)} className="text-xs text-[var(--color-terracotta)] pb-2">Supprimer</button></div>
                    <div><label className={labelClass}>Prochaine échéance</label><input type="date" className={inputClass} value={com.next_due_date} onChange={(e) => updateCommitment(i, 'next_due_date', e.target.value)} /></div>
                    <div><label className={labelClass}>Maturité</label><input type="date" className={inputClass} value={com.maturity_date} onChange={(e) => updateCommitment(i, 'maturity_date', e.target.value)} /></div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[var(--color-mineral)] italic">Aucun engagement bancaire extérieur déclaré.</p>
            )}
          </fieldset>
        )}

        {/* SECTION 7 : JUSTIFICATIFS ET STATUT */}
        {!isPhysique && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <div className="flex justify-between items-center mb-4">
              <legend className="font-display text-base px-2">Justificatifs légaux & statuts de conformité</legend>
              <button type="button" onClick={addDocument} className="text-xs border border-[var(--color-charcoal)] px-2 py-1 rounded-sm">+ Ajouter un justificatif</button>
            </div>
            {documents.length > 0 ? (
              <div className="space-y-3">
                {documents.map((doc, i) => (
                  <div key={i} className="grid grid-cols-1 gap-3 bg-white sm:grid-cols-2 md:grid-cols-6 border border-[var(--color-line)] p-3 rounded-sm items-end">
                    <div>
                      <label className={labelClass}>Type</label>
                      <select className={inputClass} value={doc.document_type} onChange={(e) => updateDocument(i, 'document_type', e.target.value)}>
                        <option value="rccm">RCCM</option>
                        <option value="dfe">DFE</option>
                        <option value="statuts">Statuts</option>
                        <option value="bilan_syscohada">États financiers SYSCOHADA</option>
                        <option value="attestation_fiscale">Attestation fiscale</option>
                        <option value="releve_bancaire">Relevé bancaire</option>
                        <option value="autre">Autre</option>
                      </select>
                    </div>
                    <div><label className={labelClass}>Nom du fichier</label><input required className={inputClass} value={doc.file_name} onChange={(e) => updateDocument(i, 'file_name', e.target.value)} /></div>
                    <div><label className={labelClass}>Référence / chemin</label><input className={inputClass} value={doc.file_path} onChange={(e) => updateDocument(i, 'file_path', e.target.value)} /></div>
                    <div>
                      <label className={labelClass}>Statut</label>
                      <select className={inputClass} value={doc.status} onChange={(e) => updateDocument(i, 'status', e.target.value as DocumentStatus)}>
                        <option value="recu">Reçu</option>
                        <option value="verifie">Vérifié</option>
                        <option value="rejete">Rejeté</option>
                        <option value="expire">Expiré</option>
                      </select>
                    </div>
                    <div><label className={labelClass}>Expiration</label><input type="date" className={inputClass} value={doc.expiry_date} onChange={(e) => updateDocument(i, 'expiry_date', e.target.value)} /></div>
                    <div><button type="button" onClick={() => removeDocument(i)} className="text-xs text-[var(--color-terracotta)] pb-2">Supprimer</button></div>
                    <div className="col-span-1 sm:col-span-2 md:col-span-6"><label className={labelClass}>Motif de rejet / note de vérification (obligatoire si rejeté)</label><input className={inputClass} value={doc.verification_notes} onChange={(e) => updateDocument(i, 'verification_notes', e.target.value)} /></div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[var(--color-mineral)] italic">Aucun justificatif ajouté.</p>
            )}
          </fieldset>
        )}

        {/* SECTIONS PARTICULIERS INTACTES */}
        {isPhysique && form.household && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <legend className="font-display text-base px-2">Situation familiale</legend>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className={labelClass}>Situation matrimoniale</label>
                <select className={inputClass} value={form.household.marital_status} onChange={(e) => updateHousehold('marital_status', e.target.value)}>
                  <option value="celibataire">Célibataire</option><option value="marie">Marié(e)</option>
                  <option value="divorce">Divorcé(e)</option><option value="veuf">Veuf/Veuve</option>
                </select>
              </div>
              <div><label className={labelClass}>Nombre d'enfants</label><input type="number" min={0} className={inputClass} value={form.household.children_count} onChange={(e) => updateHousehold('children_count', Number(e.target.value))} /></div>
              <div><label className={labelClass}>Taille du foyer</label><input type="number" min={1} className={inputClass} value={form.household.household_size} onChange={(e) => updateHousehold('household_size', Number(e.target.value))} /></div>
              <div><label className={labelClass}>Charges du foyer (FCFA)</label><input type="number" min={0} className={inputClass} value={form.household.household_charges_fcfa} onChange={(e) => updateHousehold('household_charges_fcfa', Number(e.target.value))} /></div>
            </div>
          </fieldset>
        )}

        {isPhysique && form.employment && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <legend className="font-display text-base px-2">Situation professionnelle</legend>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className={labelClass}>Statut d'emploi</label>
                <select className={inputClass} value={form.employment.employment_status} onChange={(e) => updateEmployment('employment_status', e.target.value)}>
                  <option value="salarie_prive">Salarié privé</option><option value="fonctionnaire">Fonctionnaire</option>
                  <option value="independant">Indépendant</option><option value="entrepreneur">Entrepreneur</option>
                  <option value="retraite">Retraité</option><option value="etudiant">Étudiant</option>
                  <option value="sans_emploi">Sans emploi</option><option value="travailleur_informel">Travailleur informel</option>
                </select>
              </div>
              <div>
                <label className={labelClass}>Type de contrat</label>
                <select className={inputClass} value={form.employment.contract_type ?? ''} onChange={(e) => updateEmployment('contract_type', e.target.value)}>
                  <option value="">—</option><option value="CDI">CDI</option><option value="CDD">CDD</option>
                  <option value="temporaire">Temporaire</option><option value="periode_essai">Période d'essai</option>
                </select>
              </div>
              <div><label className={labelClass}>Employeur</label><input className={inputClass} value={form.employment.employer_name ?? ''} onChange={(e) => updateEmployment('employer_name', e.target.value)} /></div>
              <div><label className={labelClass}>Profession</label><input className={inputClass} value={form.employment.profession ?? ''} onChange={(e) => updateEmployment('profession', e.target.value)} /></div>
              <div><label className={labelClass}>Ancienneté totale (mois)</label><input type="number" min={0} className={inputClass} value={form.employment.total_seniority_months} onChange={(e) => updateEmployment('total_seniority_months', Number(e.target.value))} /></div>
              <div><label className={labelClass}>Ancienneté employeur actuel (mois)</label><input type="number" min={0} className={inputClass} value={form.employment.current_employer_seniority_months} onChange={(e) => updateEmployment('current_employer_seniority_months', Number(e.target.value))} /></div>
            </div>
          </fieldset>
        )}

        {isPhysique && form.income && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <legend className="font-display text-base px-2">Revenus du particulier</legend>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div><label className={labelClass}>Revenu mensuel (FCFA)</label><input required type="number" min={0} className={inputClass} value={form.income.monthly_income_fcfa} onChange={(e) => updateIncome('monthly_income_fcfa', Number(e.target.value))} /></div>
              <div><label className={labelClass}>Primes / commissions (FCFA)</label><input type="number" min={0} className={inputClass} value={form.income.bonuses_commissions_fcfa} onChange={(e) => updateIncome('bonuses_commissions_fcfa', Number(e.target.value))} /></div>
            </div>
          </fieldset>
        )}

        {isPhysique && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <legend className="font-display text-base px-2">Charges fixes mensuelles</legend>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div><label className={labelClass}>Loyer</label><input type="number" min={0} className={inputClass} value={form.expenses?.rent_fcfa ?? 0} onChange={(e) => updateExpenses('rent_fcfa', Number(e.target.value))} /></div>
              <div><label className={labelClass}>Alimentation</label><input type="number" min={0} className={inputClass} value={form.expenses?.food_fcfa ?? 0} onChange={(e) => updateExpenses('food_fcfa', Number(e.target.value))} /></div>
              <div><label className={labelClass}>Transport</label><input type="number" min={0} className={inputClass} value={form.expenses?.transport_fcfa ?? 0} onChange={(e) => updateExpenses('transport_fcfa', Number(e.target.value))} /></div>
            </div>
          </fieldset>
        )}

        {isPhysique && (
          <fieldset className="bg-[var(--color-ivory-raised)] border border-[var(--color-line)] rounded-sm p-6">
            <legend className="font-display text-base px-2">Dettes / crédits en cours (optionnel)</legend>
            {form.liabilities.map((l, i) => (
              <div key={i} className="grid grid-cols-1 gap-3 mb-3 items-end sm:grid-cols-2 md:grid-cols-4">
                <div><label className={labelClass}>Établissement</label><input required className={inputClass} value={l.creditor_institution} onChange={(e) => updateLiability(i, 'creditor_institution', e.target.value)} /></div>
                <div><label className={labelClass}>Mensualité (FCFA)</label><input required type="number" min={0} className={inputClass} value={l.monthly_payment_fcfa} onChange={(e) => updateLiability(i, 'monthly_payment_fcfa', Number(e.target.value))} /></div>
                <div><label className={labelClass}>Solde restant (FCFA)</label><input required type="number" min={0} className={inputClass} value={l.remaining_balance_fcfa} onChange={(e) => updateLiability(i, 'remaining_balance_fcfa', Number(e.target.value))} /></div>
                <div><button type="button" onClick={() => removeLiability(i)} className="text-xs text-[var(--color-terracotta)] pb-2">Supprimer</button></div>
              </div>
            ))}
            <button type="button" onClick={addLiability} className="text-xs border border-[var(--color-charcoal)] px-3 py-1.5 rounded-sm">+ Ajouter une dette</button>
          </fieldset>
        )}

        {/* Message de conflit (Lot 2.D / 3A) */}
        {existingCustomer && (
          <div className="border border-[var(--color-terracotta)] bg-white p-4 rounded-sm">
            <p className="text-sm font-medium text-[var(--color-terracotta)] mb-2">Une fiche existe déjà pour ce client (N° {existingCustomer.number}).</p>
            <button type="button" onClick={() => navigate(`/loans/new?customerId=${existingCustomer.id}`)} className="text-xs bg-[var(--color-charcoal)] text-[var(--color-ivory)] px-3 py-1.5 rounded-sm font-medium">
              Utiliser la fiche existante et rattacher la demande
            </button>
          </div>
        )}

        {error && !existingCustomer && <Alert>{error}</Alert>}

        <button type="submit" disabled={loading} className="w-full bg-[var(--color-charcoal)] text-[var(--color-ivory)] py-3 rounded-sm text-sm font-medium disabled:opacity-40">
          {loading ? 'Enregistrement en cours...' : isPhysique ? 'Créer le client particulier' : "Créer l'entreprise et passer à la demande de crédit"}
        </button>
      </form>
    </div>
  )
}
