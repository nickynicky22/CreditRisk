import uuid
from sqlalchemy import Column, String, Boolean, DateTime, Date, Numeric, Integer, ForeignKey, Text, FetchedValue, func
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class CustomerHousehold(Base):
    __tablename__ = "customer_household"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), unique=True, nullable=False)
    marital_status = Column(String(20), nullable=False)
    matrimonial_regime = Column(String(50))
    children_count = Column(Integer, nullable=False, default=0)
    dependents_count = Column(Integer, nullable=False, default=0)
    household_size = Column(Integer, nullable=False, default=1)
    spouse_employed = Column(Boolean)
    spouse_monthly_income_fcfa = Column(Numeric(14, 2))
    household_charges_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    alimony_paid_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    alimony_received_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    other_family_obligations = Column(Text)
    financially_dependent_persons_count = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class CustomerEmployment(Base):
    __tablename__ = "customer_employment"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), unique=True, nullable=False)
    profession = Column(String(150))
    professional_category = Column(String(100))
    business_sector = Column(String(150))
    business_subsector = Column(String(150))
    employment_status = Column(String(30), nullable=False)
    employer_name = Column(String(200))
    employer_type = Column(String(20))
    employer_sector = Column(String(150))
    contract_type = Column(String(20))
    # LOT 2B — convention employeur : seul champ permettant d'appliquer le
    # seuil de capacité de remboursement à 0,45 prévu par le référentiel.
    convention_employeur = Column(Boolean, nullable=False, default=False, server_default="false")
    hire_date = Column(Date)
    total_seniority_months = Column(Integer, nullable=False, default=0)
    current_employer_seniority_months = Column(Integer, nullable=False, default=0)
    responsibility_level = Column(String(50))
    employers_count_last_years = Column(Integer, nullable=False, default=0)
    recent_job_change = Column(Boolean, nullable=False, default=False)
    employment_interruption = Column(Boolean, nullable=False, default=False)
    salary_payment_frequency = Column(String(20))
    # LOT 2B — domiciliation du salaire (3 mois minimum) et terme du CDD.
    salary_domiciled_months = Column(Integer)
    contract_end_date = Column(Date)
    single_income_dependency = Column(Boolean, nullable=False, default=False)
    single_employer_dependency = Column(Boolean, nullable=False, default=False)
    employment_stability_score = Column(Numeric(5, 2))
    sector_risk_level = Column(String(20))
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class CustomerIncome(Base):
    __tablename__ = "customer_income"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), unique=True, nullable=False)
    gross_salary_fcfa = Column(Numeric(14, 2))
    net_salary_fcfa = Column(Numeric(14, 2))
    monthly_income_fcfa = Column(Numeric(14, 2), nullable=False)
    annual_income_fcfa = Column(Numeric(14, 2))
    income_avg_3m_fcfa = Column(Numeric(14, 2))
    income_avg_6m_fcfa = Column(Numeric(14, 2))
    income_avg_12m_fcfa = Column(Numeric(14, 2))
    income_median_fcfa = Column(Numeric(14, 2))
    income_min_fcfa = Column(Numeric(14, 2))
    income_max_fcfa = Column(Numeric(14, 2))
    bonuses_commissions_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    overtime_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    fixed_income_fcfa = Column(Numeric(14, 2))
    variable_income_fcfa = Column(Numeric(14, 2))
    income_growth_rate = Column(Numeric(6, 4))
    income_volatility_score = Column(Numeric(5, 2))
    secondary_activity_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    commercial_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    agricultural_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    rental_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    investment_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    pension_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    spouse_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    remittance_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    other_regular_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    other_irregular_income_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    declared_income_fcfa = Column(Numeric(14, 2))
    observed_account_inflow_fcfa = Column(Numeric(14, 2))
    income_gap_fcfa = Column(Numeric(14, 2), server_default=FetchedValue())  # GENERATED ALWAYS AS en base
    fiscal_income_fcfa = Column(Numeric(14, 2))
    account_inflow_frequency = Column(String(30))
    account_inflow_source = Column(String(150))
    income_regularity_score = Column(Numeric(5, 2))
    monthly_income_variation_percent = Column(Numeric(6, 2))
    income_interruptions_count = Column(Integer, nullable=False, default=0)
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class CustomerExpenses(Base):
    __tablename__ = "customer_expenses"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), unique=True, nullable=False)
    rent_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    food_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    transport_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    electricity_water_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    telecom_internet_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    education_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    health_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    insurance_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    professional_charges_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    other_regular_charges_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    updated_at = Column(DateTime(timezone=True), server_default=func.now())


class CustomerLiability(Base):
    __tablename__ = "customer_liabilities"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    liability_type = Column(String(30), nullable=False)
    creditor_institution = Column(String(200), nullable=False)
    monthly_payment_fcfa = Column(Numeric(14, 2), nullable=False)
    remaining_balance_fcfa = Column(Numeric(14, 2), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CustomerAsset(Base):
    __tablename__ = "customer_assets"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    asset_type = Column(String(30), nullable=False)
    description = Column(Text)
    declared_value_fcfa = Column(Numeric(14, 2))
    estimated_value_fcfa = Column(Numeric(14, 2))
    verified_value_fcfa = Column(Numeric(14, 2))
    liquidation_value_fcfa = Column(Numeric(14, 2))
    owner_type = Column(String(20))
    associated_debt_fcfa = Column(Numeric(14, 2), nullable=False, default=0)
    ownership_since_date = Column(Date)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
