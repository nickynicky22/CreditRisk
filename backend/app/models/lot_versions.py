"""LOT 2C — versionnement persistant des règles et dérogations.

Une version de règle n'est jamais modifiée : elle est créée « en_attente »,
puis approuvée par un second rôle. Seule une version approuvée peut être
appliquée au référentiel opérationnel.
"""
import uuid

from sqlalchemy import (
    Boolean, Column, Date, DateTime, ForeignKey, Numeric, String, Text,
    UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.database import Base


class RuleVersion(Base):
    __tablename__ = "rule_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    rule_code = Column(String(50), nullable=False, index=True)
    version = Column(String(20), nullable=False)
    # LOT 2C — chaînage explicite : version précédente de la même règle.
    parent_version = Column(String(20))
    label = Column(String(255))
    threshold_value = Column(String(100), nullable=False)
    comparison_operator = Column(String(10), nullable=False, default="<=")
    is_blocking = Column(Boolean, nullable=False, default=True)
    payload = Column(JSONB)
    status = Column(String(20), nullable=False, default="en_attente")
    author = Column(String(150), nullable=False)
    author_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approver = Column(String(150))
    approver_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    effective_date = Column(Date, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    approved_at = Column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint(
            "rule_code", "version", name="uq_rule_versions_code_version",
        ),
    )


class Derogation(Base):
    __tablename__ = "derogations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    rule_code = Column(String(50), nullable=False)
    reason = Column(Text, nullable=False)
    dti_before_percent = Column(Numeric(6, 2), nullable=False)
    dti_after_percent = Column(Numeric(6, 2), nullable=False)
    cap_percent = Column(Numeric(6, 2), nullable=False, default=10)
    status = Column(String(20), nullable=False, default="en_attente")
    requested_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    requested_by_role = Column(String(40))
    requested_at = Column(DateTime(timezone=True), server_default=func.now())
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    decision_reason = Column(Text)
