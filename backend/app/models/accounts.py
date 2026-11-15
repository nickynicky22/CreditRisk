import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Date, Numeric, Integer, BigInteger, ForeignKey, Text, FetchedValue, func
from sqlalchemy.dialects.postgresql import UUID, INET

from app.database import Base


class Account(Base):
    __tablename__ = "accounts"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    account_number = Column(String(40), unique=True, nullable=False)
    account_type = Column(String(30), nullable=False)
    currency = Column(String(10), nullable=False, default="XOF")
    branch = Column(String(150))
    opening_date = Column(Date, nullable=False)

    current_balance_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    authorized_overdraft_limit_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    average_balance_fcfa = Column(Numeric(14, 2))
    median_balance_fcfa = Column(Numeric(14, 2))
    min_balance_fcfa = Column(Numeric(14, 2))
    max_balance_fcfa = Column(Numeric(14, 2))
    transactions_count_12m = Column(Integer, nullable=False, default=0)
    deposits_count_12m = Column(Integer, nullable=False, default=0)
    withdrawals_count_12m = Column(Integer, nullable=False, default=0)
    avg_deposit_amount_fcfa = Column(Numeric(14, 2))
    avg_withdrawal_amount_fcfa = Column(Numeric(14, 2))
    monthly_inflow_fcfa = Column(Numeric(14, 2))
    monthly_outflow_fcfa = Column(Numeric(14, 2))
    net_flow_fcfa = Column(Numeric(14, 2), server_default=FetchedValue())  # GENERATED ALWAYS AS en base
    flow_volatility_score = Column(Numeric(5, 2))

    deposit_regularity_score = Column(Numeric(5, 2))
    savings_behavior_score = Column(Numeric(5, 2))
    positive_balance_maintenance_score = Column(Numeric(5, 2))

    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class AccountBalance(Base):
    __tablename__ = "account_balances"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    balance_date = Column(Date, nullable=False)
    balance_fcfa = Column(Numeric(14, 2), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Transaction(Base):
    __tablename__ = "transactions"
    id = Column(BigInteger, primary_key=True)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    transaction_date = Column(DateTime(timezone=True), nullable=False)
    transaction_type = Column(String(20), nullable=False)
    amount_fcfa = Column(Numeric(14, 2), nullable=False)
    balance_after_fcfa = Column(Numeric(14, 2))
    counterparty = Column(String(200))
    description = Column(Text)
    is_unusual = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AccountIncident(Base):
    __tablename__ = "account_incidents"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    account_id = Column(UUID(as_uuid=True), ForeignKey("accounts.id", ondelete="CASCADE"), nullable=False)
    incident_date = Column(Date, nullable=False)
    incident_type = Column(String(30), nullable=False)
    amount_fcfa = Column(Numeric(14, 2))
    days_negative = Column(Integer)
    resolved = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
