from datetime import date
import uuid
from sqlalchemy import (
    Column, String, Boolean, DateTime, Date, ForeignKey, Numeric, SmallInteger,
    Integer, Index, func,
)
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class User(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="analyst")
    # LOT 1.A — rattachement d'agence. Un superviseur (ou le back-office) ne voit
    # que les dossiers de son agence. NULL = aucun périmètre : aucune visibilité.
    agency = Column(String(120), nullable=True, index=True)
    is_active = Column(Boolean, nullable=False, default=True)
    # LOT 5B — double authentification (TOTP) et SSO.
    totp_secret = Column(String(128), nullable=True)
    mfa_enabled = Column(Boolean, nullable=False, default=False)
    mfa_confirmed_at = Column(DateTime(timezone=True), nullable=True)
    sso_provider = Column(String(50), nullable=True)
    sso_subject = Column(String(255), nullable=True)
    password_changed_at = Column(DateTime(timezone=True), nullable=True)
    version = Column(String(20), nullable=False, default="1.0")
    date_effet = Column(Date, nullable=False, default=date.today)
    auteur = Column(String(100), nullable=False, default="system")
    approbateur = Column(String(100), nullable=True)
    parent_version = Column(String(20), nullable=True)
    is_modifiable = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (Index("ix_users_created_at", "created_at"),)


class RegulatoryUsuryRate(Base):
    __tablename__ = "regulatory_usury_rates"
    id = Column(Integer, primary_key=True)
    institution_category = Column(String(50), nullable=False)
    max_taeg_percent = Column(Numeric(5, 2), nullable=False)
    effective_from = Column(Date, nullable=False)
    effective_to = Column(Date, nullable=True)
    decision_reference = Column(String(200), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RegulatoryCapitalRatio(Base):
    __tablename__ = "regulatory_capital_ratios"
    id = Column(Integer, primary_key=True)
    reporting_date = Column(Date, nullable=False)
    solvency_ratio_percent = Column(Numeric(6, 2), nullable=False)
    tier1_ratio_percent = Column(Numeric(6, 2))
    leverage_ratio_percent = Column(Numeric(6, 2))
    liquidity_coverage_ratio_percent = Column(Numeric(6, 2))
    large_exposures_ratio_percent = Column(Numeric(6, 2))
    minimum_capital_required_fcfa = Column(Numeric(18, 2))
    actual_capital_fcfa = Column(Numeric(18, 2))
    is_compliant = Column(Boolean, nullable=False)
    notes = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class LoanType(Base):
    __tablename__ = "loan_types"
    id = Column(SmallInteger, primary_key=True)
    code = Column(String(30), unique=True, nullable=False)
    label_fr = Column(String(100), nullable=False)
    segment = Column(String(20), nullable=False)
    min_rate_percent = Column(Numeric(5, 2), nullable=False)
    max_rate_percent = Column(Numeric(5, 2), nullable=False)
    max_duration_months = Column(SmallInteger, nullable=False)


class CreditRatingScale(Base):
    __tablename__ = "credit_rating_scale"
    id = Column(Integer, primary_key=True)
    grade = Column(String(10), unique=True, nullable=False)
    min_pd = Column(Numeric(6, 4), nullable=False)
    max_pd = Column(Numeric(6, 4), nullable=False)
    label = Column(String(50), nullable=False)
    display_order = Column(SmallInteger, nullable=False)


class SectorRiskReference(Base):
    __tablename__ = "sector_risk_reference"
    id = Column(Integer, primary_key=True)
    sector = Column(String(150), nullable=False)
    subsector = Column(String(150))
    historical_default_rate = Column(Numeric(6, 4))
    volatility_score = Column(Numeric(5, 2))
    growth_trend = Column(String(20))
    seasonality = Column(Boolean, nullable=False, default=False)
    import_export_dependency = Column(Numeric(5, 2))
    commodity_exposure = Column(Boolean, nullable=False, default=False)
    competition_level = Column(String(20))
    regulatory_framework_notes = Column(String)
    climate_risk_level = Column(String(20))
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class GeographicRiskReference(Base):
    __tablename__ = "geographic_risk_reference"
    id = Column(Integer, primary_key=True)
    country = Column(String(100), nullable=False, default="Côte d'Ivoire")
    region = Column(String(100))
    district = Column(String(100))
    city = Column(String(100))
    economic_zone = Column(String(100))
    urban_rural = Column(String(10))
    historical_default_rate = Column(Numeric(6, 4))
    local_risk_notes = Column(String)
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class DecisionRule(Base):
    __tablename__ = "decision_rules"
    id = Column(Integer, primary_key=True)
    rule_code = Column(String(50), unique=True, nullable=False)
    # Version de règle réellement appliquée : permet de tracer la décision.
    rule_version_id = Column(UUID(as_uuid=True), ForeignKey("rule_versions.id"), nullable=True)
    rule_label = Column(String(200), nullable=False)
    rule_category = Column(String(30), nullable=False)
    segment = Column(String(20))
    threshold_value = Column(Numeric(14, 4))
    comparison_operator = Column(String(10))
    is_blocking = Column(Boolean, nullable=False, default=True)
    is_active = Column(Boolean, nullable=False, default=True)
    version = Column(String(20), nullable=False, default="1.0")
    date_effet = Column(Date, nullable=False, default=date.today)
    auteur = Column(String(100), nullable=False, default="system")
    approbateur = Column(String(100), nullable=True)
    parent_version = Column(String(20), nullable=True)
    is_modifiable = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
