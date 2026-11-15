import uuid
from sqlalchemy import Column, String, DateTime, Date, Numeric, Integer, ForeignKey, Text, func
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class CustomerTemporalFeatures(Base):
    __tablename__ = "customer_temporal_features"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    computed_at = Column(DateTime(timezone=True), server_default=func.now())

    income_3m_fcfa = Column(Numeric(14, 2))
    income_6m_fcfa = Column(Numeric(14, 2))
    income_12m_fcfa = Column(Numeric(14, 2))
    income_24m_fcfa = Column(Numeric(14, 2))
    income_36m_fcfa = Column(Numeric(14, 2))
    late_payments_3m = Column(Integer, nullable=False, default=0)
    late_payments_6m = Column(Integer, nullable=False, default=0)
    late_payments_12m = Column(Integer, nullable=False, default=0)
    late_payments_24m = Column(Integer, nullable=False, default=0)
    late_payments_36m = Column(Integer, nullable=False, default=0)
    transactions_7d = Column(Integer, nullable=False, default=0)
    transactions_30d = Column(Integer, nullable=False, default=0)
    transactions_60d = Column(Integer, nullable=False, default=0)
    overdraft_days_90d = Column(Integer, nullable=False, default=0)
    incidents_12m = Column(Integer, nullable=False, default=0)

    days_since_last_incident = Column(Integer)
    days_since_last_loan = Column(Integer)
    days_since_last_application = Column(Integer)
    account_seniority_days = Column(Integer)
    oldest_loan_seniority_days = Column(Integer)
    relationship_seniority_days = Column(Integer)
    days_past_due_bucket_30 = Column(Integer, nullable=False, default=0)
    days_past_due_bucket_60 = Column(Integer, nullable=False, default=0)
    days_past_due_bucket_90 = Column(Integer, nullable=False, default=0)
    feature_version = Column(String(20), nullable=False, default="v1")


class CustomerBehavioralScores(Base):
    __tablename__ = "customer_behavioral_scores"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    computed_at = Column(DateTime(timezone=True), server_default=func.now())

    income_stability_score = Column(Numeric(5, 2))
    cash_flow_stability_score = Column(Numeric(5, 2))
    payment_behavior_score = Column(Numeric(5, 2))
    savings_behavior_score = Column(Numeric(5, 2))
    credit_utilization_score = Column(Numeric(5, 2))
    account_activity_score = Column(Numeric(5, 2))
    financial_stress_score = Column(Numeric(5, 2))
    debt_pressure_score = Column(Numeric(5, 2))
    customer_relationship_score = Column(Numeric(5, 2))
    credit_application_frequency_score = Column(Numeric(5, 2))
    feature_version = Column(String(20), nullable=False, default="v1")


class MacroeconomicIndicator(Base):
    __tablename__ = "macroeconomic_indicators"
    id = Column(Integer, primary_key=True)
    indicator_date = Column(Date, nullable=False)
    inflation_rate = Column(Numeric(6, 4))
    gdp_growth_rate = Column(Numeric(6, 4))
    unemployment_rate = Column(Numeric(6, 4))
    bceao_policy_rate = Column(Numeric(6, 4))
    market_interest_rate = Column(Numeric(6, 4))
    fx_rate_xof_usd = Column(Numeric(10, 4))
    fx_rate_xof_eur = Column(Numeric(10, 4))
    commodity_price_index = Column(Numeric(10, 4))
    agricultural_indicator = Column(Numeric(10, 4))
    source = Column(String(100), nullable=False, default="BCEAO")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class PortfolioStressTest(Base):
    __tablename__ = "portfolio_stress_tests"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    scenario_name = Column(String(100), nullable=False)
    scenario_type = Column(String(30), nullable=False)
    description = Column(Text)
    stressed_pd_multiplier = Column(Numeric(6, 4))
    stressed_lgd_multiplier = Column(Numeric(6, 4))
    stressed_ead_multiplier = Column(Numeric(6, 4))
    resulting_expected_loss_fcfa = Column(Numeric(16, 2))
    capital_impact_fcfa = Column(Numeric(16, 2))
    portfolio_at_risk_percent = Column(Numeric(6, 2))
    run_at = Column(DateTime(timezone=True), server_default=func.now())
    run_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
