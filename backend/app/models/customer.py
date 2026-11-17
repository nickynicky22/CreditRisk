import uuid
from datetime import date

from sqlalchemy import (
    Boolean, CheckConstraint, Column, Computed, Date, DateTime, ForeignKey,
    ForeignKeyConstraint, Index, Integer, Numeric, String, Text, UniqueConstraint,
    func, text,
)
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class Customer(Base):
    __tablename__ = "customers"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_number = Column(String(20), unique=True, nullable=False)
    client_type = Column(String(20), nullable=False)
    segment = Column(String(20), nullable=False)

    first_name = Column(String(100))
    last_name = Column(String(100))
    date_of_birth = Column(Date)
    gender = Column(String(10))
    nationality = Column(String(100))
    # LOT 2B — titre de séjour : la validité doit couvrir la durée du prêt.
    residence_permit_expiry_date = Column(Date)
    country_of_birth = Column(String(100))
    place_of_birth = Column(String(150))

    # LOT 2C — personnes liées : un dossier lié n'est consultable que par les
    # fonctions de contrôle, jamais par le chargé de clientèle qui l'a saisi.
    is_related_party = Column(Boolean, nullable=False, default=False)
    related_party_group = Column(String(80))

    company_name = Column(String(255))
    rccm_number = Column(String(50))

    # LOT 2D Section B — connaissance client with status fields from import
    client_knowledge_status = Column(String(30), nullable=False, default="a_complement")  # conformes, a_complement, bloquant
    client_knowledge_date = Column(Date, nullable=True)
    client_knowledge_reference = Column(String(100))
    rccm_number_normalized = Column(
        String(80),
        Computed("upper(regexp_replace(coalesce(rccm_number, ''), '[^A-Za-z0-9]', '', 'g'))", persisted=True),
    )
    tax_id_dgi = Column(String(50))
    tax_id_dgi_normalized = Column(
        String(80),
        Computed("upper(regexp_replace(coalesce(tax_id_dgi, ''), '[^A-Za-z0-9]', '', 'g'))", persisted=True),
    )
    incorporation_date = Column(Date)
    legal_form = Column(String(100))
    business_sector = Column(String(150))
    business_subsector = Column(String(150))
    main_activity = Column(Text)
    secondary_activities = Column(Text)
    headquarters_location = Column(String(255))
    employee_count = Column(Integer)
    company_seniority_months = Column(Integer)

    phone_primary = Column(String(30))
    phone_secondary = Column(String(30))
    email = Column(String(255))

    branch = Column(String(150))
    relationship_manager = Column(String(150))
    acquisition_channel = Column(String(50))
    customer_status = Column(String(20), nullable=False, default="nouveau")
    relationship_start_date = Column(Date)
    compliance_status = Column(String(20), nullable=False, default="en_attente")

    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    # LOT 1.A — agence de la fiche, figée à la création (même règle que le dossier).
    agency = Column(String(120), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        Index("ix_customers_agency_created", "agency", "created_at"),
        Index("ix_customers_created_at_id", "created_at", "id"),
        Index("ix_customers_type_segment", "client_type", "segment"),
        CheckConstraint(
            "client_type IN ('personne_physique', 'personne_morale')",
            name="ck_customers_client_type",
        ),
        CheckConstraint(
            "(client_type = 'personne_physique' AND segment = 'particulier') "
            "OR (client_type = 'personne_morale' AND segment IN ('pme', 'entreprise'))",
            name="ck_customers_segment_type",
        ),
    )


class CustomerAddress(Base):
    __tablename__ = "customer_addresses"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    address_type = Column(String(20), nullable=False, default="domicile")
    country = Column(String(100), nullable=False, default="Côte d'Ivoire")
    city = Column(String(100), nullable=False)
    commune = Column(String(100))
    address_line = Column(Text, nullable=False)
    is_current = Column(Boolean, nullable=False, default=True)
    valid_since = Column(Date)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CustomerIdentification(Base):
    __tablename__ = "customer_identification"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    document_type = Column(String(30), nullable=False)
    document_number = Column(String(80), nullable=False)
    # LOT 2.D — clé d'identité normalisée (majuscules, sans espace ni ponctuation) :
    # « CI-ABJ-2020-B-123 » et « ci abj 2020 b 123 » désignent la même pièce.
    document_number_normalized = Column(
        String(80),
        Computed("upper(regexp_replace(document_number, '[^A-Za-z0-9]', '', 'g'))", persisted=True),
    )
    issue_date = Column(Date)
    expiry_date = Column(Date)
    issuing_authority = Column(String(150))
    issuing_country = Column(String(100))
    verified = Column(Boolean, nullable=False, default=False)
    verification_method = Column(String(50))
    verification_date = Column(Date)
    verification_result = Column(String(30))
    is_expired = Column(Boolean, nullable=False, default=False)
    has_document_inconsistency = Column(Boolean, nullable=False, default=False)
    duplicate_identity_detected = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("document_type", "document_number_normalized", name="uq_identification_document"),
    )


class BusinessStakeholder(Base):
    """LOT 3A — représentant légal ou bénéficiaire effectif d'une entreprise.

    Une même personne peut cumuler les deux rôles (deux booléens). La part
    détenue est nullable : une part inconnue est signalée par la complétude,
    jamais remplacée par 0.
    """
    __tablename__ = "business_stakeholders"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    stakeholder_type = Column(String(30), nullable=False, default="dirigeant")
    full_name = Column(String(255), nullable=False)
    id_document_type = Column(String(30), nullable=False, default="cni")
    id_document_number = Column(String(80))
    id_document_number_normalized = Column(
        String(80),
        Computed("upper(regexp_replace(coalesce(id_document_number, ''), '[^A-Za-z0-9]', '', 'g'))", persisted=True),
    )
    role_title = Column(String(100), nullable=False, default="Gérant")
    is_legal_representative = Column(Boolean, nullable=False, default=False)
    is_beneficial_owner = Column(Boolean, nullable=False, default=False)
    ownership_percent = Column(Numeric(5, 2), nullable=True)
    is_pep = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint(
            "ownership_percent IS NULL OR ownership_percent BETWEEN 0 AND 100",
            name="ck_stakeholder_ownership",
        ),
        CheckConstraint(
            "is_legal_representative OR is_beneficial_owner OR stakeholder_type = 'actionnaire'",
            name="ck_stakeholder_role",
        ),
        CheckConstraint(
            "stakeholder_type IN ('dirigeant', 'representant_legal', 'actionnaire', 'beneficiaire_effectif', 'autre')",
            name="ck_stakeholder_type",
        ),
        Index(
            "uq_stakeholder_document",
            "customer_id", "id_document_type", "id_document_number_normalized",
            unique=True,
            postgresql_where=text("id_document_number_normalized <> ''"),
        ),
    )


class DocumentAttachment(Base):
    __tablename__ = "document_attachments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    loan_application_id = Column(UUID(as_uuid=True), nullable=True)
    document_type = Column(String(50), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="recu")
    verification_notes = Column(Text)
    expiry_date = Column(Date)
    verified_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    uploaded_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["loan_application_id", "customer_id"],
            ["loan_applications.id", "loan_applications.customer_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "status IN ('recu', 'verifie', 'rejete', 'expire')",
            name="ck_document_attachments_status",
        ),
        CheckConstraint(
            "status <> 'verifie' OR (verified_by IS NOT NULL AND verified_at IS NOT NULL)",
            name="ck_document_verified",
        ),
        CheckConstraint(
            "status <> 'rejete' OR verification_notes IS NOT NULL",
            name="ck_document_rejected",
        ),
    )

    @property
    def is_expired(self) -> bool:
        """Expiration constatée à la lecture : la date fait foi, pas un statut figé."""
        return bool(self.expiry_date and self.expiry_date < date.today())
