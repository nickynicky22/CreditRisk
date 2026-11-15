import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Date, Numeric, Integer, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.database import Base


class CreditBureauReport(Base):
    __tablename__ = "credit_bureau_reports"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    report_date = Column(Date, nullable=False)
    bic_score = Column(Integer)
    active_credits_count = Column(Integer, nullable=False, default=0)
    closed_credits_count = Column(Integer, nullable=False, default=0)
    defaulted_credits_count = Column(Integer, nullable=False, default=0)
    total_outstanding_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    total_debt_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    total_monthly_payments_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    creditor_institutions_count = Column(Integer, nullable=False, default=0)
    arrears_count = Column(Integer, nullable=False, default=0)
    days_late_reported = Column(Integer, nullable=False, default=0)
    recent_applications_count_90d = Column(Integer, nullable=False, default=0)
    simultaneous_applications_flag = Column(Boolean, nullable=False, default=False)
    credit_limits_granted_fcfa = Column(Numeric(14, 2))
    credit_limits_utilized_fcfa = Column(Numeric(14, 2))
    history_depth_months = Column(Integer)
    utility_payment_data_included = Column(Boolean, nullable=False, default=False)
    consent_obtained = Column(Boolean, nullable=False, default=False)
    consent_date = Column(Date)
    consent_reference = Column(String(100))
    raw_report_data = Column(JSONB)
    requested_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CreditBureauAccount(Base):
    __tablename__ = "credit_bureau_accounts"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id = Column(UUID(as_uuid=True), ForeignKey("credit_bureau_reports.id", ondelete="CASCADE"), nullable=False)
    creditor_name = Column(String(200), nullable=False)
    account_type = Column(String(50))
    original_amount_fcfa = Column(Numeric(14, 2))
    outstanding_balance_fcfa = Column(Numeric(14, 2))
    monthly_payment_fcfa = Column(Numeric(14, 2))
    account_status = Column(String(20))
    days_late = Column(Integer, nullable=False, default=0)
    opened_date = Column(Date)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CreditBureauInquiry(Base):
    __tablename__ = "credit_bureau_inquiries"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    inquiry_date = Column(Date, nullable=False)
    inquiring_institution = Column(String(200))
    purpose = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
