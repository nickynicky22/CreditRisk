from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict, model_validator


# ---------------------------------------------------------------------------
# Sous-objets imbriqués (Parties 1-6 : Personnes physiques)
# ---------------------------------------------------------------------------
class AddressIn(BaseModel):
    address_type: str = Field(default="domicile", pattern="^(domicile|travail|precedente|correspondance|siege_social|succursale)$")
    country: str = "Côte d'Ivoire"
    city: str
    commune: Optional[str] = None
    address_line: str
    is_current: bool = True


class IdentificationIn(BaseModel):
    document_type: str = Field(pattern="^(cni|passeport|carte_consulaire|attestation_identite|rccm|dfe)$")
    document_number: str
    issue_date: Optional[date] = None
    expiry_date: Optional[date] = None
    issuing_authority: Optional[str] = None
    issuing_country: Optional[str] = None


class HouseholdIn(BaseModel):
    marital_status: str = Field(pattern="^(celibataire|marie|divorce|veuf)$")
    matrimonial_regime: Optional[str] = None
    children_count: int = Field(default=0, ge=0)
    dependents_count: int = Field(default=0, ge=0)
    household_size: int = Field(default=1, ge=1)
    spouse_employed: Optional[bool] = None
    spouse_monthly_income_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    household_charges_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    alimony_paid_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    alimony_received_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    financially_dependent_persons_count: int = Field(default=0, ge=0)


class EmploymentIn(BaseModel):
    profession: Optional[str] = None
    professional_category: Optional[str] = None
    business_sector: Optional[str] = None
    employment_status: str = Field(pattern="^(salarie_prive|fonctionnaire|independant|entrepreneur|retraite|etudiant|sans_emploi|travailleur_informel)$")
    employer_name: Optional[str] = None
    employer_type: Optional[str] = Field(default=None, pattern="^(public|prive)$")
    contract_type: Optional[str] = Field(default=None, pattern="^(CDI|CDD|temporaire|periode_essai)$")
    # LOT 2B — profil « convention employeur » : seuil de DTI distinct.
    convention_employeur: bool = False
    hire_date: Optional[date] = None
    total_seniority_months: int = Field(default=0, ge=0)
    current_employer_seniority_months: int = Field(default=0, ge=0)
    employers_count_last_years: int = Field(default=0, ge=0)
    recent_job_change: bool = False
    employment_interruption: bool = False
    single_income_dependency: bool = False
    single_employer_dependency: bool = False


class IncomeIn(BaseModel):
    monthly_income_fcfa: Decimal = Field(ge=0)
    net_salary_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    # LOT 2B — répartition fixe / variable : le moteur retient 70 % des
    # revenus variables. Laissées nulles, les colonnes existantes restent
    # inchangées et le calcul retombe sur le revenu mensuel déclaré.
    fixed_income_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    variable_income_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    income_avg_12m_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    bonuses_commissions_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    secondary_activity_income_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    commercial_income_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    agricultural_income_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    rental_income_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    investment_income_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    pension_income_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    spouse_income_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    remittance_income_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    other_regular_income_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    declared_income_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    observed_account_inflow_fcfa: Optional[Decimal] = Field(default=None, ge=0)


class ExpensesIn(BaseModel):
    rent_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    food_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    transport_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    electricity_water_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    telecom_internet_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    education_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    health_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    insurance_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    professional_charges_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    other_regular_charges_fcfa: Decimal = Field(default=Decimal(0), ge=0)


class LiabilityIn(BaseModel):
    liability_type: str = Field(pattern="^(decouvert|carte_credit|microcredit|credit_immobilier|credit_auto|credit_consommation|autre_dette)$")
    creditor_institution: str
    monthly_payment_fcfa: Decimal = Field(ge=0)
    remaining_balance_fcfa: Decimal = Field(ge=0)


class AssetIn(BaseModel):
    asset_type: str = Field(pattern="^(immobilier_terrain|immobilier_maison|immobilier_appartement|vehicule|equipement_professionnel|epargne|placement|compte_autre_etablissement|autre_actif_professionnel)$")
    description: Optional[str] = None
    declared_value_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    estimated_value_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    owner_type: Optional[str] = Field(default=None, pattern="^(proprietaire|co_proprietaire)$")
    associated_debt_fcfa: Decimal = Field(default=Decimal(0), ge=0)


# ---------------------------------------------------------------------------
# Sous-objets imbriqués (LOT 3A : Personnes morales)
# ---------------------------------------------------------------------------
class BusinessStakeholderIn(BaseModel):
    """Représentant légal ou bénéficiaire effectif d'une entreprise.

    La part détenue est optionnelle : une part inconnue reste None et est
    signalée par la complétude. Elle n'est jamais remplacée par 0.
    """
    full_name: str = Field(min_length=1, max_length=255)
    id_document_type: str = Field(default="cni", pattern="^(cni|passeport|carte_consulaire|attestation_identite)$")
    id_document_number: Optional[str] = Field(default=None, max_length=80)
    role_title: str = Field(default="Gérant", min_length=1, max_length=100)
    is_legal_representative: bool = False
    is_beneficial_owner: bool = False
    ownership_percent: Optional[Decimal] = Field(default=None, ge=0, le=100)
    is_pep: bool = False

    @model_validator(mode="after")
    def check_role(self):
        if not (self.is_legal_representative or self.is_beneficial_owner):
            raise ValueError(
                "Chaque personne doit être représentant légal ou bénéficiaire effectif."
            )
        return self


class BusinessStakeholderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    full_name: str
    id_document_type: str
    id_document_number: Optional[str] = None
    role_title: str
    is_legal_representative: bool
    is_beneficial_owner: bool
    ownership_percent: Optional[Decimal] = None
    is_pep: bool


class BusinessFinancialsIn(BaseModel):
    """États financiers par exercice : les 13 agrégats SYSCOHADA sont exigés.

    Aucun champ financier n'a de valeur par défaut. Une valeur absente produit
    une erreur 422 nommant le champ, jamais un 0.
    """
    fiscal_year: int = Field(ge=1900, le=2100)
    closing_date: Optional[date] = None

    revenue_fcfa: Decimal = Field(..., ge=0)
    ebitda_fcfa: Decimal
    ebit_fcfa: Decimal
    depreciation_amortization_fcfa: Decimal = Field(..., ge=0)
    financial_charges_fcfa: Decimal = Field(..., ge=0)
    net_income_fcfa: Decimal
    equity_fcfa: Decimal
    total_assets_fcfa: Decimal = Field(..., ge=0)
    financial_debt_fcfa: Decimal = Field(..., ge=0)
    cash_fcfa: Decimal = Field(..., ge=0)
    inventory_fcfa: Decimal = Field(..., ge=0)
    accounts_receivable_fcfa: Decimal = Field(..., ge=0)
    supplier_debt_fcfa: Decimal = Field(..., ge=0)

    certification_status: str = Field(
        ...,
        pattern="^(certifie_sans_reserve|certifie_avec_reserves|non_certifie|en_cours)$",
    )
    data_source: str = Field(..., min_length=1, max_length=60)
    source_document: Optional[str] = Field(default=None, max_length=150)


class BusinessFinancialsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    fiscal_year: int
    closing_date: Optional[date] = None
    revenue_fcfa: Optional[Decimal] = None
    ebitda_fcfa: Optional[Decimal] = None
    ebit_fcfa: Optional[Decimal] = None
    depreciation_amortization_fcfa: Optional[Decimal] = None
    financial_charges_fcfa: Optional[Decimal] = None
    net_income_fcfa: Optional[Decimal] = None
    equity_fcfa: Optional[Decimal] = None
    total_assets_fcfa: Optional[Decimal] = None
    financial_debt_fcfa: Optional[Decimal] = None
    cash_fcfa: Optional[Decimal] = None
    inventory_fcfa: Optional[Decimal] = None
    accounts_receivable_fcfa: Optional[Decimal] = None
    supplier_debt_fcfa: Optional[Decimal] = None
    certification_status: Optional[str] = None
    data_source: Optional[str] = None
    source_document: Optional[str] = None
    is_complete: bool = False


class CompanyTopClientIn(BaseModel):
    """Part du chiffre d'affaires des trois premiers clients."""
    fiscal_year: int = Field(ge=1900, le=2100)
    client_rank: int = Field(ge=1, le=3)
    client_name: str = Field(min_length=1, max_length=200)
    revenue_share_percent: Decimal = Field(ge=0, le=100)
    sales_volume_fcfa: Optional[Decimal] = Field(default=None, ge=0)


class CompanyTopClientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    fiscal_year: int
    client_rank: int
    client_name: str
    revenue_share_percent: Decimal
    sales_volume_fcfa: Optional[Decimal] = None


class CompanyCommitmentIn(BaseModel):
    """Engagements bancaires existants (créancier, solde, échéances)."""
    creditor_name: str = Field(min_length=1, max_length=200)
    commitment_type: str = Field(
        default="credit_moyen_terme",
        pattern="^(credit_bail|credit_moyen_terme|credit_court_terme|decouvert|leasing|emprunt_obligataire|autre)$",
    )
    outstanding_balance_fcfa: Decimal = Field(ge=0)
    installment_amount_fcfa: Decimal = Field(ge=0)
    next_due_date: Optional[date] = None
    maturity_date: Optional[date] = None

    @model_validator(mode="after")
    def check_dates(self):
        if self.next_due_date and self.maturity_date and self.next_due_date > self.maturity_date:
            raise ValueError("La prochaine échéance ne peut pas être postérieure à la maturité.")
        return self


class CompanyCommitmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    creditor_name: str
    commitment_type: str
    outstanding_balance_fcfa: Decimal
    installment_amount_fcfa: Decimal
    next_due_date: Optional[date] = None
    maturity_date: Optional[date] = None


class DocumentAttachmentIn(BaseModel):
    """Justificatif et statut du document."""
    document_type: str = Field(min_length=1, max_length=50)
    file_name: str = Field(min_length=1, max_length=255)
    file_path: str = Field(min_length=1)
    status: str = Field(default="recu", pattern="^(recu|verifie|rejete|expire)$")
    verification_notes: Optional[str] = None
    expiry_date: Optional[date] = None

    @model_validator(mode="after")
    def check_rejection_reason(self):
        if self.status == "rejete" and not (self.verification_notes or "").strip():
            raise ValueError("Un justificatif rejeté doit porter un motif de rejet.")
        return self


class DocumentAttachmentOut(BaseModel):
    # Le chemin de stockage reste interne : il n'est jamais renvoyé au client.
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    document_type: str
    file_name: str
    status: str
    verification_notes: Optional[str] = None
    expiry_date: Optional[date] = None
    verified_at: Optional[datetime] = None
    is_expired: bool = False


# ---------------------------------------------------------------------------
# Client (racine)
# ---------------------------------------------------------------------------
class CustomerCreate(BaseModel):
    client_type: str = Field(pattern="^(personne_physique|personne_morale)$")
    segment: str = Field(pattern="^(particulier|pme|entreprise)$")

    # Personne physique
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    date_of_birth: Optional[date] = None
    gender: Optional[str] = Field(default=None, pattern="^(M|F|autre)$")
    nationality: Optional[str] = None

    # Personne morale (Entreprise)
    company_name: Optional[str] = None
    rccm_number: Optional[str] = None
    tax_id_dgi: Optional[str] = None
    incorporation_date: Optional[date] = None
    legal_form: Optional[str] = None
    business_sector: Optional[str] = None
    employee_count: Optional[int] = Field(default=None, ge=0)
    company_seniority_months: Optional[int] = Field(default=None, ge=0)

    # Contact
    phone_primary: str
    phone_secondary: Optional[str] = None
    email: Optional[str] = None
    branch: Optional[str] = None

    # Sous-objets imbriqués communs et particuliers
    addresses: List[AddressIn] = Field(min_length=1)
    identification: List[IdentificationIn] = []
    household: Optional[HouseholdIn] = None       # requis si personne_physique
    employment: Optional[EmploymentIn] = None     # requis si personne_physique
    income: Optional[IncomeIn] = None             # requis si personne_physique
    expenses: Optional[ExpensesIn] = None
    liabilities: List[LiabilityIn] = []
    assets: List[AssetIn] = []

    # Sous-objets imbriqués personnes morales (Lot 3A)
    stakeholders: List[BusinessStakeholderIn] = []
    financials: List[BusinessFinancialsIn] = []
    top_clients: List[CompanyTopClientIn] = []
    commitments: List[CompanyCommitmentIn] = []
    documents: List[DocumentAttachmentIn] = []

    @model_validator(mode="after")
    def check_conditional_fields(self):
        if self.client_type == "personne_physique":
            if self.segment != "particulier":
                raise ValueError("Une personne physique relève du segment « particulier ».")
            missing = [f for f in ("first_name", "last_name", "date_of_birth") if getattr(self, f) is None]
            if missing:
                raise ValueError(f"Champs obligatoires pour une personne physique : {missing}")
            if self.date_of_birth:
                age_years = (date.today() - self.date_of_birth).days / 365.25
                if age_years < 18:
                    raise ValueError("Le client doit avoir au moins 18 ans")
                if age_years > 100:
                    raise ValueError("Date de naissance invalide")
            if self.household is None or self.employment is None or self.income is None:
                raise ValueError("household, employment et income sont obligatoires pour une personne physique")
        else:
            if self.segment not in ("pme", "entreprise"):
                raise ValueError("Une personne morale relève des segments « pme » ou « entreprise ».")

            missing_pm = []
            for f in ("company_name", "rccm_number", "tax_id_dgi", "legal_form",
                      "incorporation_date", "business_sector", "employee_count"):
                if getattr(self, f) is None or getattr(self, f) == "":
                    missing_pm.append(f)
            if missing_pm:
                raise ValueError(f"Champs obligatoires pour une personne morale : {missing_pm}")

            if not any(address.address_type == "siege_social" for address in self.addresses):
                raise ValueError("Une adresse de siège social est obligatoire pour une personne morale.")

            if not self.stakeholders:
                raise ValueError("Au moins un représentant légal ou dirigeant doit être renseigné pour l'entreprise")
            if not any(s.is_legal_representative for s in self.stakeholders):
                raise ValueError("L'entreprise doit avoir au moins un représentant légal (is_legal_representative = True)")

            ownership_total = sum(
                (s.ownership_percent for s in self.stakeholders if s.ownership_percent is not None),
                Decimal("0"),
            )
            if ownership_total > Decimal("100.00"):
                raise ValueError(f"La somme des parts détenues ({ownership_total}%) ne peut excéder 100%")

            years = [f.fiscal_year for f in self.financials]
            if len(years) != len(set(years)):
                raise ValueError("Un même exercice financier ne peut être saisi deux fois.")

            clients_by_year: dict[int, list[CompanyTopClientIn]] = {}
            for client in self.top_clients:
                clients_by_year.setdefault(client.fiscal_year, []).append(client)
            for year, clients in clients_by_year.items():
                ranks = [c.client_rank for c in clients]
                if len(ranks) != len(set(ranks)):
                    raise ValueError(f"Chaque client principal de l'exercice {year} doit avoir un rang distinct (1, 2 ou 3)")
                total_share = sum((c.revenue_share_percent for c in clients), Decimal("0"))
                if total_share > Decimal("100.00"):
                    raise ValueError(
                        f"La somme de la part du CA des clients principaux de {year} "
                        f"({total_share}%) ne peut excéder 100%"
                    )

        return self


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    customer_number: str
    client_type: str
    segment: str
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    company_name: Optional[str] = None
    rccm_number: Optional[str] = None
    tax_id_dgi: Optional[str] = None
    legal_form: Optional[str] = None
    incorporation_date: Optional[date] = None
    business_sector: Optional[str] = None
    employee_count: Optional[int] = None
    phone_primary: str
    compliance_status: str
    agency: Optional[str] = None
    client_knowledge_status: str = Field(default="a_complement", pattern="^(conformes|a_complement|bloquant)")  # LOT 2D Section B
    client_knowledge_date: Optional[date] = None  # LOT 2D Section B
    client_knowledge_reference: Optional[str] = Field(default=None, max_length=100)  # LOT 2D Section B
    created_at: datetime
