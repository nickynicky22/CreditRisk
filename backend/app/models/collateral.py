import uuid

from sqlalchemy import (
    Boolean, CheckConstraint, Column, Computed, Date, DateTime, ForeignKey,
    ForeignKeyConstraint, Integer, Numeric, SmallInteger, String, UniqueConstraint, func,
)
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base

# LOT 3A — les 13 agrégats SYSCOHADA exigés par exercice. Une valeur absente
# reste NULL : elle est signalée, jamais remplacée.
REQUIRED_FINANCIAL_FIELDS: tuple[str, ...] = (
    "revenue_fcfa",
    "ebitda_fcfa",
    "ebit_fcfa",
    "depreciation_amortization_fcfa",
    "financial_charges_fcfa",
    "net_income_fcfa",
    "equity_fcfa",
    "total_assets_fcfa",
    "financial_debt_fcfa",
    "cash_fcfa",
    "inventory_fcfa",
    "accounts_receivable_fcfa",
    "supplier_debt_fcfa",
)

FINANCIAL_COMPLETENESS_SQL = (
    " AND ".join(f"{field} IS NOT NULL" for field in REQUIRED_FINANCIAL_FIELDS)
    + " AND certification_status IS NOT NULL AND certification_status <> ''"
    + " AND data_source IS NOT NULL AND data_source <> ''"
)


class Collateral(Base):
    __tablename__ = "collateral"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # LOT 3A — une garantie peut être portée par la fiche entreprise avant tout
    # dossier de prêt. Le rattachement à un dossier reste possible et contrôlé.
    loan_application_id = Column(UUID(as_uuid=True), nullable=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    collateral_type = Column(String(30), nullable=False)
    owner_type = Column(String(20))
    declared_value_fcfa = Column(Numeric(14, 2))
    appraised_value_fcfa = Column(Numeric(14, 2))
    estimated_value_fcfa = Column(Numeric(16, 2))
    liquidation_value_fcfa = Column(Numeric(14, 2))
    valuation_date = Column(Date)
    # Colonne historique presente en base ; conservee pour que la chaine
    # Alembic et les modeles decrivent le meme schema.
    expiry_date = Column(Date)
    # LOT 2D -- Garanties spécifiques
    salary_direct_debit = Column(Boolean, nullable=False, default=False)
    mandatory_insurance_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    joint_guarantee_fcfa = Column(Numeric(14, 2), nullable=True)
    guarantee_beyond_10m_fcfa = Column(Boolean, nullable=False, default=False)
    lien_rank = Column(SmallInteger)
    # Aucune valeur par défaut : la quotité retenue est une décision de la banque,
    # elle doit être saisie et tracée.
    retention_rate_percent = Column(Numeric(5, 2))
    liquidity_level = Column(String(20))
    location = Column(String(255))
    asset_condition = Column(String(50))
    ltv_ratio = Column(Numeric(6, 4))
    loan_to_collateral_ratio = Column(Numeric(6, 4))
    coverage_ratio = Column(Numeric(6, 4))
    haircut_percent = Column(Numeric(5, 2))
    net_realizable_value_fcfa = Column(Numeric(14, 2))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["loan_application_id", "customer_id"],
            ["loan_applications.id", "loan_applications.customer_id"],
            ondelete="CASCADE",
        ),
        CheckConstraint(
            "retention_rate_percent IS NULL OR retention_rate_percent BETWEEN 0 AND 100",
            name="ck_collateral_retention_rate",
        ),
        CheckConstraint(
            "lien_rank IS NULL OR lien_rank >= 1",
            name="ck_collateral_lien_rank",
        ),
    )


class Guarantor(Base):
    __tablename__ = "guarantors"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    linked_customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"))
    full_name = Column(String(255), nullable=False)
    national_id_number = Column(String(80))
    monthly_income_fcfa = Column(Numeric(14, 2))
    employment_status = Column(String(30))
    employment_seniority_months = Column(Integer)
    monthly_charges_fcfa = Column(Numeric(14, 2))
    debt_level_fcfa = Column(Numeric(14, 2))
    own_credit_score = Column(Integer)
    repayment_capacity_fcfa = Column(Numeric(14, 2))
    declared_patrimony_fcfa = Column(Numeric(14, 2))
    existing_guarantees_given_count = Column(Integer, nullable=False, default=0)
    relationship_to_borrower = Column(String(100))
    legal_guarantee_quality = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["loan_application_id", "customer_id"],
            ["loan_applications.id", "loan_applications.customer_id"],
            ondelete="CASCADE",
        ),
    )


class CoBorrower(Base):
    __tablename__ = "co_borrowers"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    loan_application_id = Column(UUID(as_uuid=True), nullable=False)
    customer_id = Column(UUID(as_uuid=True), nullable=False)
    linked_customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"))
    full_name = Column(String(255), nullable=False)
    national_id_number = Column(String(80))
    monthly_income_fcfa = Column(Numeric(14, 2))
    employment_status = Column(String(30))
    employment_seniority_months = Column(Integer)
    monthly_charges_fcfa = Column(Numeric(14, 2))
    debt_level_fcfa = Column(Numeric(14, 2))
    own_credit_score = Column(Integer)
    repayment_capacity_fcfa = Column(Numeric(14, 2))
    declared_patrimony_fcfa = Column(Numeric(14, 2))
    existing_guarantees_given_count = Column(Integer, nullable=False, default=0)
    relationship_to_borrower = Column(String(100))
    income_pooled_for_affordability = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        ForeignKeyConstraint(
            ["loan_application_id", "customer_id"],
            ["loan_applications.id", "loan_applications.customer_id"],
            ondelete="CASCADE",
        ),
    )


class BusinessFinancials(Base):
    """LOT 3A — états financiers annuels d'une personne morale.

    Les 13 agrégats sont nullables en base : la complétude est portée par
    `is_complete` et contrôlée à l'écriture. Aucun ratio n'est calculé ici.
    """
    __tablename__ = "business_financials"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    fiscal_year = Column(SmallInteger, nullable=False)
    closing_date = Column(Date)

    revenue_fcfa = Column(Numeric(16, 2))
    ebitda_fcfa = Column(Numeric(16, 2))
    ebit_fcfa = Column(Numeric(16, 2))
    depreciation_amortization_fcfa = Column(Numeric(16, 2))
    financial_charges_fcfa = Column(Numeric(16, 2))
    net_income_fcfa = Column(Numeric(16, 2))
    equity_fcfa = Column(Numeric(16, 2))
    total_assets_fcfa = Column(Numeric(16, 2))
    financial_debt_fcfa = Column(Numeric(16, 2))
    cash_fcfa = Column(Numeric(16, 2))
    inventory_fcfa = Column(Numeric(16, 2))
    accounts_receivable_fcfa = Column(Numeric(16, 2))
    supplier_debt_fcfa = Column(Numeric(16, 2))

    # Colonnes historiques de ratios : conservées pour ne pas casser l'existant,
    # volontairement inertes dans ce lot (aucun calcul, aucune exposition en écriture).
    revenue_growth_percent = Column(Numeric(6, 2))
    revenue_seasonality_score = Column(Numeric(5, 2))
    revenue_volatility_score = Column(Numeric(5, 2))
    gross_margin_fcfa = Column(Numeric(16, 2))
    net_margin_percent = Column(Numeric(6, 2))
    client_concentration_percent = Column(Numeric(6, 2))
    supplier_concentration_percent = Column(Numeric(6, 2))
    fixed_assets_fcfa = Column(Numeric(16, 2))
    operating_cash_flow_fcfa = Column(Numeric(16, 2))
    investing_cash_flow_fcfa = Column(Numeric(16, 2))
    financing_cash_flow_fcfa = Column(Numeric(16, 2))
    free_cash_flow_fcfa = Column(Numeric(16, 2))
    current_ratio = Column(Numeric(6, 4))
    quick_ratio = Column(Numeric(6, 4))
    debt_to_equity = Column(Numeric(6, 4))
    debt_to_ebitda = Column(Numeric(6, 4))
    interest_coverage_ratio = Column(Numeric(6, 4))
    dscr = Column(Numeric(6, 4))
    roa_percent = Column(Numeric(6, 2))
    roe_percent = Column(Numeric(6, 2))
    inventory_turnover_days = Column(Numeric(6, 2))
    dso_days = Column(Numeric(6, 2))
    dpo_days = Column(Numeric(6, 2))

    certification_status = Column(String(40))
    data_source = Column(String(60))
    source_document = Column(String(150))
    is_complete = Column(Boolean, Computed(FINANCIAL_COMPLETENESS_SQL, persisted=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("customer_id", "fiscal_year", name="uq_business_financials_customer_year"),
        CheckConstraint("fiscal_year BETWEEN 1900 AND 2100", name="ck_business_financials_year"),
        CheckConstraint(
            "certification_status IS NULL OR certification_status IN "
            "('certifie_sans_reserve', 'certifie_avec_reserves', 'non_certifie', 'en_cours')",
            name="ck_business_financials_certification",
        ),
        CheckConstraint(
            "(revenue_fcfa IS NULL OR revenue_fcfa >= 0) "
            "AND (depreciation_amortization_fcfa IS NULL OR depreciation_amortization_fcfa >= 0) "
            "AND (financial_charges_fcfa IS NULL OR financial_charges_fcfa >= 0) "
            "AND (total_assets_fcfa IS NULL OR total_assets_fcfa >= 0) "
            "AND (financial_debt_fcfa IS NULL OR financial_debt_fcfa >= 0) "
            "AND (cash_fcfa IS NULL OR cash_fcfa >= 0) "
            "AND (inventory_fcfa IS NULL OR inventory_fcfa >= 0) "
            "AND (accounts_receivable_fcfa IS NULL OR accounts_receivable_fcfa >= 0) "
            "AND (supplier_debt_fcfa IS NULL OR supplier_debt_fcfa >= 0)",
            name="ck_business_financials_positive",
        ),
    )


class CompanyTopClient(Base):
    __tablename__ = "company_top_clients"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    fiscal_year = Column(SmallInteger, nullable=False)
    client_rank = Column(SmallInteger, nullable=False)
    client_name = Column(String(200), nullable=False)
    revenue_share_percent = Column(Numeric(5, 2), nullable=False)
    sales_volume_fcfa = Column(Numeric(16, 2))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("customer_id", "fiscal_year", "client_rank", name="uq_company_top_client_rank"),
        CheckConstraint("client_rank IN (1, 2, 3)", name="ck_top_client_rank"),
        CheckConstraint("revenue_share_percent BETWEEN 0 AND 100", name="ck_top_client_share"),
    )


class CompanyCommitment(Base):
    __tablename__ = "company_commitments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    loan_application_id = Column(UUID(as_uuid=True), ForeignKey("loan_applications.id", ondelete="SET NULL"), nullable=True)
    creditor_name = Column(String(200), nullable=False)
    commitment_type = Column(String(40), nullable=False)
    outstanding_balance_fcfa = Column(Numeric(16, 2), nullable=False)
    installment_amount_fcfa = Column(Numeric(16, 2), nullable=False)
    next_due_date = Column(Date)
    maturity_date = Column(Date)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        CheckConstraint("outstanding_balance_fcfa >= 0", name="ck_commitment_outstanding"),
        CheckConstraint("installment_amount_fcfa >= 0", name="ck_commitment_installment"),
        CheckConstraint(
            "next_due_date IS NULL OR maturity_date IS NULL OR next_due_date <= maturity_date",
            name="ck_commitment_dates",
        ),
    )
