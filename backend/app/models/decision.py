import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Date, Numeric, SmallInteger, ForeignKey, ForeignKeyConstraint, Text, func, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY

from app.database import Base


class DecisionEngineStep(Base):
    __tablename__ = "decision_engine_steps"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    step_number = Column(SmallInteger, nullable=False)
    step_name = Column(String(50), nullable=False)
    status = Column(String(20), nullable=False, default="en_attente")
    detail = Column(JSONB)
    started_at = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))

    __table_args__ = (
        ForeignKeyConstraint(["loan_application_id", "customer_id"],
                              ["loan_applications.id", "loan_applications.customer_id"], ondelete="CASCADE"),
        UniqueConstraint("loan_application_id", "step_number", name="uq_step_application"),
    )


class CreditDecision(Base):
    __tablename__ = "credit_decisions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    decided_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    decision_status = Column(String(30), nullable=False)
    conditions = Column(Text)
    is_automatic = Column(Boolean, nullable=False, default=True)
    overrode_model_recommendation = Column(Boolean, nullable=False, default=False)
    justification = Column(Text, nullable=False)
    requires_human_review = Column(Boolean, nullable=False, default=False)
    reviewed_by_committee = Column(Boolean, nullable=False, default=False)
    applied_rule_codes = Column(ARRAY(String))
    # Carte rule_code → RuleVersion.id, figée avec la décision.
    applied_rule_versions = Column(JSONB)
    rules_snapshot = Column(JSONB)
    notification_sent_at = Column(DateTime(timezone=True), nullable=True)
    deadline = Column(DateTime(timezone=True), nullable=True)
    decided_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(["loan_application_id", "customer_id"],
                              ["loan_applications.id", "loan_applications.customer_id"], ondelete="CASCADE"),
    )


class DecisionReason(Base):
    __tablename__ = "decision_reasons"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    credit_decision_id = Column(UUID(as_uuid=True), ForeignKey("credit_decisions.id", ondelete="CASCADE"), nullable=False)
    reason_rank = Column(SmallInteger, nullable=False)
    factor_label = Column(String(200), nullable=False)
    factor_direction = Column(String(10), nullable=False)
    contribution_weight = Column(Numeric(6, 4))
    rule_triggered = Column(String(50), ForeignKey("decision_rules.rule_code"))


class CreditPricing(Base):
    __tablename__ = "credit_pricing"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    risk_based_rate_percent = Column(Numeric(5, 2), nullable=False)
    fees_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    commissions_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    insurance_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    final_taeg_percent = Column(Numeric(5, 2), nullable=False)
    usury_threshold_percent = Column(Numeric(5, 2), nullable=False)
    is_usury_compliant = Column(Boolean, nullable=False)
    required_collateral_level = Column(String(20))
    pricing_tier = Column(String(20))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(["loan_application_id", "customer_id"],
                              ["loan_applications.id", "loan_applications.customer_id"], ondelete="CASCADE"),
        UniqueConstraint("loan_application_id", name="uq_pricing_application"),
    )


class PortfolioExposure(Base):
    __tablename__ = "portfolio_exposures"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    exposure_date = Column(Date, nullable=False)
    total_exposure_fcfa = Column(Numeric(16, 2), nullable=False)
    group_exposure_fcfa = Column(Numeric(16, 2))
    sector_concentration_percent = Column(Numeric(6, 2))
    geographic_concentration_percent = Column(Numeric(6, 2))
    product_concentration_percent = Column(Numeric(6, 2))
    segment_concentration_percent = Column(Numeric(6, 2))
    collateral_concentration_percent = Column(Numeric(6, 2))
    risk_correlation_score = Column(Numeric(6, 4))
    is_large_exposure = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PortfolioSegment(Base):
    __tablename__ = "portfolio_segments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    segment_date = Column(Date, nullable=False)
    segment_name = Column(String(100), nullable=False)
    segment_type = Column(String(30), nullable=False)
    exposure_fcfa = Column(Numeric(16, 2), nullable=False)
    default_rate = Column(Numeric(6, 4))
    recovery_rate = Column(Numeric(6, 4))
    risk_migration_notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())



class ObservedResult(Base):
    __tablename__ = "observed_results"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    observed_at = Column(DateTime(timezone=True), server_default=func.now())
    # Type d'observation : remboursement, retard, défaut_90j
    observation_type = Column(String(30), nullable=False)
    # Résultat observé binaire ou catégoriel
    outcome = Column(String(50), nullable=False)
    # Montant en retard ou restants
    amount_fcfa = Column(Numeric(14, 2), nullable=True)
    # Nombre de jours de retard
    days_late = Column(SmallInteger, nullable=True)
    # Référence au crédit décerné (si applicable)
    credit_id = Column(UUID(as_uuid=True), nullable=True)
    # Qui a saisi l'observation (seule une role habilitée)
    recorded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    # Journalisation
    reason = Column(Text, nullable=True)

    __table_args__ = (
        ForeignKeyConstraint(
            ["loan_application_id", "customer_id"],
            ["loan_applications.id", "loan_applications.customer_id"],
            ondelete="CASCADE",
        ),
    )
