from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class CollateralIn(BaseModel):
    collateral_type: str = Field(
        pattern="^(hypotheque|nantissement|nantissement_materiel|nantissement_fonds_commerce|gage_stocks|caution|caution_solidaire|garantie_personnelle|garantie_bancaire|assurance)$"
    )
    owner_type: Optional[str] = Field(default=None, pattern="^(proprietaire|co_proprietaire)$")
    declared_value_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    appraised_value_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    estimated_value_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    valuation_date: Optional[date] = None
    # LOT 3A — aucune quotité ni rang par défaut : une valeur absente reste
    # absente et est signalée, elle n'est pas remplacée par 70 % ou 1.
    retention_rate_percent: Optional[Decimal] = Field(default=None, ge=0, le=100)
    lien_rank: Optional[int] = Field(default=None, ge=1)
    liquidity_level: Optional[str] = Field(default=None, pattern="^(faible|moyen|eleve)$")
    location: Optional[str] = None


class LoanApplicationCreate(BaseModel):
    customer_id: UUID
    loan_type_id: int
    requested_amount_fcfa: Decimal = Field(gt=0)
    duration_months: int = Field(gt=0)
    proposed_rate_percent: Decimal = Field(ge=0)
    # P0-6 — le plafond d'usure porte sur le TAEG : frais et assurance sont des
    # composantes obligatoires du calcul et ne peuvent plus être ignorés.
    fees_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    insurance_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    commission_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    other_fees_fcfa: Decimal = Field(default=Decimal(0), ge=0)
    loan_purpose: str = Field(pattern="^(consommation_courante|logement|automobile|etudes|sante|investissement_entreprise|developpement_entreprise|fonds_de_roulement|achat_stock|achat_equipement|agriculture|refinancement|consolidation_dettes)$")
    collateral: List[CollateralIn] = []


class LoanApplicationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    customer_id: UUID
    # LOT 3C — renseigné par le routeur : la table des demandes ne porte pas le
    # type de client, qui appartient à la fiche.
    client_type: Optional[str] = None
    loan_type_id: int
    requested_amount_fcfa: float
    duration_months: int
    proposed_rate_percent: float
    proposed_taeg_percent: Optional[float] = None
    fees_fcfa: float = 0
    insurance_fcfa: float = 0
    commission_fcfa: float = 0
    other_fees_fcfa: float = 0
    loan_purpose: str
    status: str
    usury_rate_compliant: Optional[bool]
    submitted_at: datetime
    # LOT 2D — données personnelles : consentement, durée de conservation et
    # anonymisation doivent être exportables avec le dossier (accès/rectification).
    consent_obtained: bool = False
    data_retention_period: Optional[str] = None
    is_anonymized: bool = False


class AffordabilityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    dti_ratio: float
    pti_ratio: float
    lti_ratio: float
    foir_ratio: float
    disposable_income_fcfa: float
    repayment_capacity_fcfa: float
    remaining_living_amount_fcfa: float
    new_installment_fcfa: float
    meets_affordability_condition: bool
    max_financeable_amount_fcfa: float
    # LOT 2B — détail du calcul et complétude du dossier.
    segment: Optional[str] = None
    retained_income_fcfa: Optional[float] = None
    minimum_living_fcfa: Optional[float] = None
    dependents_count: Optional[int] = None
    data_complete: Optional[bool] = None
    missing_data: Optional[List[str]] = None


class StressScenarioOut(BaseModel):
    """Scénario de choc, exposé à titre informatif uniquement."""
    model_config = ConfigDict(from_attributes=True)
    scenario_type: str
    stressed_disposable_income_fcfa: float
    stressed_dti_ratio: float
    passes_scenario: bool


class DecisionEngineResult(BaseModel):
    """Résultat d'instruction exposé à l'interface.

    La PD, la LGD et la perte attendue sont volontairement ABSENTES de ce contrat :
    aucune d'elles n'est calibrée sur des résultats observés (cf. documentation/
    audit_2026/05_cadrage_IA.md). Les exposer laisserait croire à une mesure
    bancaire alors qu'il s'agit d'une sortie de règles. Elles restent calculées et
    stockées en base pour un usage interne de suivi, jamais présentées comme un
    résultat.
    """
    application: LoanApplicationOut
    decision_status: str
    # LOT 4 — nom métier exposé à l'interface. `score_final` reste accepté pour
    # les clients historiques, mais n'est plus affiché comme un score de crédit.
    risk_index: int = 0
    score_final: int = 0
    risk_level: str
    affordability: Optional[AffordabilityOut] = None
    # Les chocs ne participent jamais à la décision : information seulement.
    stress_scenarios: List[StressScenarioOut] = Field(default_factory=list)
    explanation: str
    factors: List[str]
    # Version et seuils du référentiel effectivement utilisés pour ce dossier.
    # La réponse de l'IA reprend cette même version.
    referential: dict = Field(default_factory=dict)
    # LOT 2.E — un dossier incomplet ou non vérifié ne doit jamais être présenté
    # comme analysé de façon fiable, même si le moteur a produit un score.
    analysis_reliable: bool = False
    reliability_note: Optional[str] = None
    # LOT 3C — personnes morales : analyse par ratios, double validation et
    # délégation. Ces blocs restent vides pour une personne physique, dont le
    # parcours et les règles ne changent pas.
    client_type: str = "personne_physique"
    company_analysis: Optional[dict] = None
    validations: List[dict] = []
    delegation: Optional[dict] = None
    pending_second_validation: bool = False


class LoanApplicationListItem(BaseModel):
    """Ligne de liste : le type de client et son nom sont exposés pour que la
    recherche et l'historique distinguent explicitement les deux segments."""
    id: UUID
    customer_id: UUID
    client_type: str
    customer_number: str
    customer_name: str
    segment: str
    requested_amount_fcfa: float
    duration_months: int
    status: str
    submitted_at: datetime


class StatusTransitionIn(BaseModel):
    target_status: str = Field(min_length=1, max_length=30)
    reason: str = Field(min_length=5, max_length=1000)


class CommitteeDecisionIn(BaseModel):
    final_decision: str = Field(pattern="^(approved|approved_with_conditions|declined)$")
    justification: str = Field(min_length=5)
    conditions: Optional[str] = None
    # LOT 2C — un refus est toujours motivé par l'un des 14 codes codifiés.
    refusal_code: Optional[str] = Field(default=None, pattern="^R(0[1-9]|1[0-4])$")


class RepaymentTrackingUpdate(BaseModel):
    """LOT 1.C — mise à jour du suivi de remboursement d'un crédit décaissé.

    Tous les champs sont optionnels ; seuls ceux fournis sont modifiés. Chaque
    modification est journalisée avec l'ancienne et la nouvelle valeur.
    """
    installments_paid: Optional[int] = Field(default=None, ge=0)
    installments_remaining: Optional[int] = Field(default=None, ge=0)
    remaining_balance_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    days_late_current: Optional[int] = Field(default=None, ge=0)
    fully_repaid: Optional[bool] = None
