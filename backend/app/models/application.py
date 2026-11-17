import uuid
from sqlalchemy import (
    Column, String, Boolean, DateTime, Date, Numeric, SmallInteger, Integer, BigInteger,
    ForeignKey, ForeignKeyConstraint, Text, CheckConstraint, func, UniqueConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB

from app.services.statuses import STATUSES

STATUS_VALUES_SQL = "status IN (" + ", ".join(f"'{s}'" for s in STATUSES) + ")"

from app.database import Base


class LoanApplication(Base):
    __tablename__ = "loan_applications"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    loan_type_id = Column(SmallInteger, ForeignKey("loan_types.id"), nullable=False)

    requested_amount_fcfa = Column(Numeric(14, 2), nullable=False)
    currency = Column(String(10), nullable=False, default="XOF")
    duration_months = Column(SmallInteger, nullable=False)
    proposed_rate_percent = Column(Numeric(5, 2), nullable=False)
    proposed_taeg_percent = Column(Numeric(5, 2))
    # P0 — le plafond d'usure porte sur le TAEG : frais et assurance doivent être saisis
    # pour que le contrôle ait un sens (migration 0001_p0_correctifs.sql).
    fees_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    insurance_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    commission_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    other_fees_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    repayment_frequency = Column(String(20), nullable=False, default="mensuelle")
    requested_disbursement_date = Column(Date)
    grace_period_months = Column(SmallInteger, nullable=False, default=0)
    personal_contribution_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    financed_amount_fcfa = Column(Numeric(14, 2))
    contribution_ratio = Column(Numeric(6, 4))

    loan_purpose = Column(String(40), nullable=False)

    application_channel = Column(String(20), nullable=False, default="agence")
    processing_branch = Column(String(150))
    # LOT 2.E — vocabulaire fermé : neuf statuts, aucune valeur libre.
    status = Column(String(30), nullable=False, default="brouillon")

    usury_rate_checked = Column(Boolean, nullable=False, default=False)
    usury_rate_compliant = Column(Boolean)
    # LOT 2D — consultation bureau credit obligatoire avant toute decision
    credit_bureau_consulted = Column(Boolean, nullable=False, default=False)
    credit_bureau_report_id = Column(UUID(as_uuid=True), nullable=True)
    credit_bureau_consultation_date = Column(DateTime(timezone=True), nullable=True)
    credit_bureau_service_unavailable = Column(Boolean, nullable=False, default=False)
    # LOT 2D -- Données personnelles et conservation
    consent_obtained = Column(Boolean, nullable=False, default=False)
    consent_date = Column(Date)
    consent_reference = Column(String(100))
    data_retention_period = Column(String(50), default='standard')  # standard, long_term, archival
    anonymization_date = Column(DateTime(timezone=True), nullable=True)
    is_anonymized = Column(Boolean, nullable=False, default=False)
    credit_bureau_error_message = Column(String(255), nullable=True)

    submitted_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    # LOT 1.A — agence propriétaire du dossier, figée à la saisie. Un superviseur
    # ne voit et ne tranche que les dossiers de cette agence (règle provisoire).
    agency = Column(String(120), nullable=True, index=True)
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    # LOT 2G — délais et notification : chronomètre de traitement par segment
    delai_debut_traitement = Column(DateTime(timezone=True), nullable=True)
    delai_segment = Column(String(20), nullable=True)
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_loan_applications_agency_submitted", "agency", "submitted_at"),
        Index("ix_loan_applications_customer_id", "customer_id"),
        Index("ix_loan_applications_status_submitted", "status", "submitted_at"),
        Index("ix_loan_applications_submitted_at_id", "submitted_at", "id"),
        UniqueConstraint("id", "customer_id", name="uq_application_customer"),
        CheckConstraint(STATUS_VALUES_SQL, name="ck_loan_applications_status"),
    )


class AffordabilityAssessment(Base):
    __tablename__ = "affordability_assessments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)

    dti_ratio = Column(Numeric(6, 4), nullable=False)
    pti_ratio = Column(Numeric(6, 4), nullable=False)
    lti_ratio = Column(Numeric(6, 4), nullable=False)
    foir_ratio = Column(Numeric(6, 4), nullable=False)

    disposable_income_fcfa = Column(Numeric(14, 2), nullable=False)
    repayment_capacity_fcfa = Column(Numeric(14, 2), nullable=False)
    remaining_living_amount_fcfa = Column(Numeric(14, 2), nullable=False)
    new_installment_fcfa = Column(Numeric(14, 2), nullable=False)
    meets_affordability_condition = Column(Boolean, nullable=False)

    total_debt_fcfa = Column(Numeric(14, 2), nullable=False)
    bank_debt_fcfa = Column(Numeric(14, 2), nullable=False)
    active_credits_count = Column(Integer, nullable=False, default=0)
    creditor_institutions_count = Column(Integer, nullable=False, default=0)
    max_repayment_capacity_fcfa = Column(Numeric(14, 2))
    max_acceptable_installment_fcfa = Column(Numeric(14, 2))
    max_financeable_amount_fcfa = Column(Numeric(14, 2))
    max_financeable_duration_months = Column(SmallInteger)
    total_monthly_payments_fcfa = Column(Numeric(14, 2), nullable=False)
    safety_margin_fcfa = Column(Numeric(14, 2))

    # LOT 2B — traçabilité du calcul et complétude du dossier. Les colonnes
    # restent nullables : un dossier antérieur au LOT 2B n'a pas de segment.
    segment = Column(String(30))
    retained_income_fcfa = Column(Numeric(14, 2))
    minimum_living_fcfa = Column(Numeric(14, 2))
    dependents_count = Column(Integer)
    data_complete = Column(Boolean)
    missing_data = Column(JSONB)

    employment_stability_score = Column(Numeric(5, 2), nullable=False)
    calculated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["loan_application_id", "customer_id"],
            ["loan_applications.id", "loan_applications.customer_id"],
            ondelete="CASCADE",
        ),
        UniqueConstraint("loan_application_id", name="uq_affordability_application"),
    )


class ApplicationStatusTransition(Base):
    """Journal des changements de statut d'un dossier (LOT 2.E).

    Chaque ligne est écrite par le service de transition AVANT la mise à jour du
    statut, dans la même transaction ; un déclencheur PostgreSQL refuse toute
    modification de statut qui n'a pas sa ligne de journal.
    """
    __tablename__ = "application_status_transitions"

    id = Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    loan_application_id = Column(
        UUID(as_uuid=True), ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_status = Column(String(30))
    to_status = Column(String(30), nullable=False)
    actor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    reason = Column(Text, nullable=False)
    request_id = Column(String(64))
    transaction_id = Column(BigInteger, nullable=False)
    occurred_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_status_transitions_app_occurred", "loan_application_id", "occurred_at"),
    )


class AffordabilityStressScenario(Base):
    __tablename__ = "affordability_stress_scenarios"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    affordability_assessment_id = Column(UUID(as_uuid=True), ForeignKey("affordability_assessments.id", ondelete="CASCADE"), nullable=False)
    scenario_type = Column(String(30), nullable=False)
    stressed_disposable_income_fcfa = Column(Numeric(14, 2), nullable=False)
    stressed_dti_ratio = Column(Numeric(6, 4), nullable=False)
    passes_scenario = Column(Boolean, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
