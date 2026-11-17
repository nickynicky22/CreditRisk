import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Date, Numeric, Integer, ForeignKey, Text, func, Index
from sqlalchemy.dialects.postgresql import UUID, INET

from app.database import Base


class AlternativeDataUtilityPayment(Base):
    __tablename__ = "alternative_data_utility_payments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    utility_type = Column(String(30), nullable=False)
    provider_name = Column(String(150))
    contract_seniority_months = Column(Integer)
    payment_frequency = Column(String(20))
    on_time_payment_rate = Column(Numeric(5, 2))
    late_payments_count = Column(Integer, nullable=False, default=0)
    data_source = Column(String(50), nullable=False, default="bic_facturier")
    consent_obtained = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class FraudAlert(Base):
    __tablename__ = "fraud_alerts"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    loan_application_id = Column(UUID(as_uuid=True))
    alert_type = Column(String(40), nullable=False)
    severity = Column(String(20), nullable=False, default="moyenne")
    description = Column(Text)
    device_fingerprint = Column(String(255))
    ip_address = Column(INET)
    fraud_score_impact = Column(Numeric(5, 2))
    status = Column(String(20), nullable=False, default="ouverte")
    resolved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    resolved_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (Index("ix_fraud_alerts_status", "status"),)


class KycCheck(Base):
    __tablename__ = "kyc_checks"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    check_type = Column(String(30), nullable=False)
    status = Column(String(20), nullable=False, default="en_attente")
    profile_transaction_consistency = Column(Boolean)
    notes = Column(Text)
    checked_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    checked_at = Column(DateTime(timezone=True))
    is_pep = Column(Boolean, nullable=False, default=False)
    sanctions_list_matched = Column(String(150))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AmlAlert(Base):
    __tablename__ = "aml_alerts"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    alert_type = Column(String(30), nullable=False)
    is_pep = Column(Boolean, nullable=False, default=False)
    sanctions_list_matched = Column(String(150))
    status = Column(String(20), nullable=False, default="ouverte")
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    reviewed_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())