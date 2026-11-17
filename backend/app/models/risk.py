import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Numeric, SmallInteger, Integer, ForeignKey, ForeignKeyConstraint, Text, func, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.database import Base


class PdPrediction(Base):
    __tablename__ = "pd_predictions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    default_definition = Column(String(100), nullable=False, default="90 jours consécutifs de retard")
    forecast_horizon_months = Column(SmallInteger, nullable=False, default=12)
    observation_window = Column(String(50))
    performance_window = Column(String(50))
    training_population = Column(String(20))
    target_variable = Column(String(50))
    raw_score = Column(Numeric(8, 4))
    pd_estimate = Column(Numeric(6, 4), nullable=False)
    calibration_method = Column(String(50))
    rating_grade = Column(String(10))
    model_version = Column(String(30), nullable=False, default="rule_based_v1")
    model_version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(["loan_application_id", "customer_id"],
                              ["loan_applications.id", "loan_applications.customer_id"], ondelete="CASCADE"),
    )


class LgdPrediction(Base):
    __tablename__ = "lgd_predictions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    exposed_amount_fcfa = Column(Numeric(14, 2), nullable=False)
    available_collateral_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    collateral_value_fcfa = Column(Numeric(14, 2))
    recoverable_value_fcfa = Column(Numeric(14, 2))
    recovery_costs_fcfa = Column(Numeric(14, 2))
    recovery_delay_months = Column(SmallInteger)
    historical_recovery_rate = Column(Numeric(6, 4))
    lgd_estimate = Column(Numeric(6, 4), nullable=False)
    model_version = Column(String(30), nullable=False, default="rule_based_v1")
    model_version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(["loan_application_id", "customer_id"],
                              ["loan_applications.id", "loan_applications.customer_id"], ondelete="CASCADE"),
    )


class EadPrediction(Base):
    __tablename__ = "ead_predictions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    principal_fcfa = Column(Numeric(14, 2), nullable=False)
    accrued_interest_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    fees_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    outstanding_fcfa = Column(Numeric(14, 2))
    is_revolving = Column(Boolean, nullable=False, default=False)
    credit_line_utilization_percent = Column(Numeric(6, 2))
    credit_limit_fcfa = Column(Numeric(14, 2))
    off_balance_commitments_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    probable_future_drawdowns_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    ead_estimate_fcfa = Column(Numeric(14, 2), nullable=False)
    model_version = Column(String(30), nullable=False, default="rule_based_v1")
    model_version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(["loan_application_id", "customer_id"],
                              ["loan_applications.id", "loan_applications.customer_id"], ondelete="CASCADE"),
    )


class ExpectedLoss(Base):
    __tablename__ = "expected_loss"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    pd_prediction_id = Column(UUID(as_uuid=True), ForeignKey("pd_predictions.id"), nullable=False)
    lgd_prediction_id = Column(UUID(as_uuid=True), ForeignKey("lgd_predictions.id"), nullable=False)
    ead_prediction_id = Column(UUID(as_uuid=True), ForeignKey("ead_predictions.id"), nullable=False)
    expected_loss_fcfa = Column(Numeric(14, 2), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("loan_application_id", name="uq_expected_loss_application"),)


class CreditScore(Base):
    __tablename__ = "credit_scores"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)

    score_raw = Column(Numeric(8, 4))
    score_calibrated = Column(Numeric(8, 4))
    score_final = Column(SmallInteger, nullable=False)
    percentile = Column(Numeric(5, 2))
    rating_grade_id = Column(Integer, ForeignKey("credit_rating_scale.id"))
    pd_associated = Column(Numeric(6, 4))
    confidence_level = Column(Numeric(5, 2))

    repayment_capacity_label = Column(String(30))
    debt_level_label = Column(String(30))
    credit_history_label = Column(String(30))
    income_stability_label = Column(String(30))
    bic_label = Column(String(30))
    fraud_score_label = Column(String(30))
    collateral_coverage_percent = Column(Numeric(6, 2))
    overall_risk_label = Column(String(30), nullable=False)

    explanation = Column(Text, nullable=False)
    ai_model_used = Column(String(50), nullable=False)
    model_version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id"))
    raw_ai_response = Column(JSONB)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_credit_scores_application", "loan_application_id"),
        ForeignKeyConstraint(["loan_application_id", "customer_id"],
                              ["loan_applications.id", "loan_applications.customer_id"], ondelete="CASCADE"),
        UniqueConstraint("loan_application_id", name="uq_score_application"),
    )
