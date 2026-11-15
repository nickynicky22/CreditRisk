import uuid

from sqlalchemy import (
    Boolean, CheckConstraint, Column, Date, DateTime, ForeignKey, Numeric,
    SmallInteger, String, Text, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class DelegationRule(Base):
    """LOT 3C — table des délégations de décision, par segment et par rôle.

    Aucun plafond n'est écrit dans le code : la règle applicable est lue ici.
    Une règle sans plafond (``max_amount_fcfa`` NULL) couvre les montants
    supérieurs à toutes les autres règles du même rôle.
    """

    __tablename__ = "delegation_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    client_type = Column(String(20), nullable=False, default="personne_morale")
    role = Column(String(40), nullable=False)
    min_amount_fcfa = Column(Numeric(16, 2), nullable=False, default=0)
    max_amount_fcfa = Column(Numeric(16, 2), nullable=True)
    requires_double_validation = Column(Boolean, nullable=False, default=True)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    approval_reference = Column(String(255))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "client_type IN ('personne_physique', 'personne_morale')",
            name="ck_delegation_client_type",
        ),
        CheckConstraint("min_amount_fcfa >= 0", name="ck_delegation_min_amount"),
        CheckConstraint(
            "max_amount_fcfa IS NULL OR max_amount_fcfa >= min_amount_fcfa",
            name="ck_delegation_amount_range",
        ),
        UniqueConstraint(
            "client_type", "role", "effective_from",
            name="uq_delegation_type_role_from",
        ),
    )


class ApplicationValidation(Base):
    """LOT 3C — validation d'un dossier d'entreprise, rang 1 puis rang 2.

    La double validation est portée par deux lignes distinctes, avec deux
    validateurs distincts. Elle ne remplace pas la décision : elle l'autorise.
    """

    __tablename__ = "application_validations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(
        UUID(as_uuid=True),
        ForeignKey("loan_applications.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    validator_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    validation_rank = Column(SmallInteger, nullable=False)
    decision = Column(String(30), nullable=False)
    justification = Column(Text, nullable=False)
    conditions = Column(Text)
    delegation_rule_id = Column(
        UUID(as_uuid=True), ForeignKey("delegation_rules.id", ondelete="SET NULL")
    )
    delegated_amount_fcfa = Column(Numeric(16, 2), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint(
            "loan_application_id", "validation_rank",
            name="uq_application_validation_rank",
        ),
        UniqueConstraint(
            "loan_application_id", "validator_id",
            name="uq_application_validation_validator",
        ),
        CheckConstraint(
            "validation_rank IN (1, 2)",
            name="ck_application_validation_rank",
        ),
        CheckConstraint(
            "decision IN ('approved', 'approved_with_conditions', 'declined')",
            name="ck_application_validation_decision",
        ),
        CheckConstraint(
            "delegated_amount_fcfa >= 0",
            name="ck_application_validation_amount",
        ),
    )
