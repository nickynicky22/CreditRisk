import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Date, Numeric, Integer, SmallInteger, ForeignKey, func, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class Loan(Base):
    __tablename__ = "loans"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    loan_type_id = Column(SmallInteger, ForeignKey("loan_types.id"), nullable=False)
    loan_application_id = Column(UUID(as_uuid=True))
    product_name = Column(String(150))
    initial_amount_fcfa = Column(Numeric(14, 2), nullable=False)
    disbursed_amount_fcfa = Column(Numeric(14, 2))
    duration_months = Column(SmallInteger, nullable=False)
    rate_percent = Column(Numeric(5, 2), nullable=False)
    installment_amount_fcfa = Column(Numeric(14, 2), nullable=False)
    grant_date = Column(Date, nullable=False)
    first_due_date = Column(Date)
    last_due_date = Column(Date)
    closure_date = Column(Date)
    remaining_balance_fcfa = Column(Numeric(14, 2), nullable=False)
    status = Column(String(20), nullable=False, default="actif")

    installments_total = Column(Integer)
    installments_paid = Column(Integer, nullable=False, default=0)
    installments_remaining = Column(Integer)
    installments_late = Column(Integer, nullable=False, default=0)
    late_amount_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    days_late_current = Column(Integer, nullable=False, default=0)
    days_late_max = Column(Integer, nullable=False, default=0)
    days_late_avg = Column(Numeric(6, 2), nullable=False, default=0)

    restructured = Column(Boolean, nullable=False, default=False)
    rescheduled = Column(Boolean, nullable=False, default=False)
    moratorium_granted = Column(Boolean, nullable=False, default=False)
    defaulted = Column(Boolean, nullable=False, default=False)
    in_collections = Column(Boolean, nullable=False, default=False)
    loss_recorded_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    written_off = Column(Boolean, nullable=False, default=False)
    fully_repaid = Column(Boolean, nullable=False, default=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_loans_customer_id", "customer_id"),
        UniqueConstraint("id", "customer_id", name="uq_loan_customer"),
    )


class LoanInstallment(Base):
    __tablename__ = "loan_installments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_id = Column(UUID(as_uuid=True), ForeignKey("loans.id", ondelete="CASCADE"), nullable=False)
    installment_number = Column(Integer, nullable=False)
    due_date = Column(Date, nullable=False)
    amount_due_fcfa = Column(Numeric(14, 2), nullable=False)
    amount_paid_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    paid_date = Column(Date)
    status = Column(String(20), nullable=False, default="a_echoir")
    days_late = Column(Integer, nullable=False, default=0)


class LoanPayment(Base):
    __tablename__ = "loan_payments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_id = Column(UUID(as_uuid=True), ForeignKey("loans.id", ondelete="CASCADE"), nullable=False)
    installment_id = Column(UUID(as_uuid=True), ForeignKey("loan_installments.id"))
    payment_date = Column(Date, nullable=False)
    amount_fcfa = Column(Numeric(14, 2), nullable=False)
    payment_method = Column(String(30))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LoanDelinquency(Base):
    __tablename__ = "loan_delinquencies"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_id = Column(UUID(as_uuid=True), ForeignKey("loans.id", ondelete="CASCADE"), nullable=False)
    delinquency_date = Column(Date, nullable=False)
    days_late = Column(Integer, nullable=False)
    amount_overdue_fcfa = Column(Numeric(14, 2), nullable=False)
    resolved = Column(Boolean, nullable=False, default=False)
    resolved_date = Column(Date)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LoanRestructuring(Base):
    __tablename__ = "loan_restructuring"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_id = Column(UUID(as_uuid=True), ForeignKey("loans.id", ondelete="CASCADE"), nullable=False)
    restructuring_date = Column(Date, nullable=False)
    restructuring_type = Column(String(20), nullable=False)
    old_terms_summary = Column(String)
    new_terms_summary = Column(String)
    reason = Column(String)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
