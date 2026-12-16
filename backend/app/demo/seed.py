"""Données fictives du mode démonstration.

Tout est fictif : noms, téléphones, emails en ``.invalid``, pièces d'identité
« DEMO-… ». Les clients et dossiers sont créés par les services métier réels
(``create_customer``, ``create_loan_application``) pour que les calculs, statuts
et journaux soient cohérents, mais dans le schéma isolé de la session.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from sqlalchemy.orm import sessionmaker

from app.demo.service import (
    DEMO_USER_AGENCY,
    DEMO_USER_EMAIL,
    DEMO_USER_ID,
    DEMO_USER_NAME,
    DEMO_USER_ROLE,
)
from app.models import InternalNotification, LoanApplication, User

_SEED_REQUEST_ID = "demo-seed"


def _seed_request():
    return SimpleNamespace(state=SimpleNamespace(request_id=_SEED_REQUEST_ID))


def _person_payload(
    *,
    first_name: str,
    last_name: str,
    date_of_birth: str,
    gender: str,
    document_number: str,
    phone: str,
    email: str,
    city: str,
    commune: str,
    address_line: str,
    profession: str,
    employer_name: str,
    employment_status: str,
    seniority_months: int,
    monthly_income: str,
    expenses: dict,
    employer_type: str = "prive",
    marital_status: str = "marie",
    children_count: int = 0,
    dependents_count: int = 0,
    household_size: int = 2,
    liabilities: list | None = None,
    assets: list | None = None,
) -> dict:
    return {
        "client_type": "personne_physique",
        "segment": "particulier",
        "first_name": first_name,
        "last_name": last_name,
        "date_of_birth": date_of_birth,
        "gender": gender,
        "nationality": "Ivoirienne",
        "phone_primary": phone,
        "email": email,
        "addresses": [
            {
                "address_type": "domicile",
                "country": "Côte d'Ivoire",
                "city": city,
                "commune": commune,
                "address_line": address_line,
                "is_current": True,
            }
        ],
        "identification": [
            {
                "document_type": "cni",
                "document_number": document_number,
                "issue_date": "2022-02-01",
                "expiry_date": "2032-02-01",
                "issuing_authority": "Préfecture d'Abidjan",
                "issuing_country": "Côte d'Ivoire",
            }
        ],
        "household": {
            "marital_status": marital_status,
            "children_count": children_count,
            "dependents_count": dependents_count,
            "household_size": household_size,
            "household_charges_fcfa": "0",
            "alimony_paid_fcfa": "0",
            "alimony_received_fcfa": "0",
            "financially_dependent_persons_count": dependents_count,
        },
        "employment": {
            "profession": profession,
            "business_sector": "Services",
            "employment_status": employment_status,
            "employer_name": employer_name,
            "employer_type": employer_type,
            "contract_type": "CDI",
            "total_seniority_months": seniority_months,
            "current_employer_seniority_months": seniority_months,
            "employers_count_last_years": 1,
            "recent_job_change": False,
            "employment_interruption": False,
            "single_income_dependency": False,
            "single_employer_dependency": False,
        },
        "income": {"monthly_income_fcfa": monthly_income},
        "expenses": {
            "rent_fcfa": expenses.get("rent", "0"),
            "food_fcfa": expenses.get("food", "0"),
            "transport_fcfa": expenses.get("transport", "0"),
            "electricity_water_fcfa": expenses.get("utilities", "0"),
            "telecom_internet_fcfa": expenses.get("telecom", "0"),
            "education_fcfa": expenses.get("education", "0"),
            "health_fcfa": expenses.get("health", "0"),
            "insurance_fcfa": expenses.get("insurance", "0"),
            "professional_charges_fcfa": expenses.get("professional", "0"),
            "other_regular_charges_fcfa": expenses.get("other", "0"),
        },
        "liabilities": liabilities or [],
        "assets": assets or [],
        "stakeholders": [],
        "financials": [],
        "top_clients": [],
        "commitments": [],
        "documents": [],
    }


def _financial_year(year: int, values: dict) -> dict:
    return {
        "fiscal_year": year,
        "closing_date": f"{year}-12-31",
        **{key: str(value) for key, value in values.items()},
        "certification_status": "certifie_sans_reserve",
        "data_source": "liasse_fiscale_syscohada",
        "source_document": f"Liasse SYSCOHADA {year} (fictive)",
    }


def _company_one_payload() -> dict:
    """PME de négoce avec trois exercices complets et un dossier finançable."""
    return {
        "client_type": "personne_morale",
        "segment": "pme",
        "company_name": "Ivoire Négoce Conseil SARL (démo)",
        "rccm_number": "CI-ABJ-DEMO-B-2025-001",
        "tax_id_dgi": "DEMO-0001-A",
        "incorporation_date": "2016-04-20",
        "legal_form": "SARL",
        "business_sector": "Commerce et Distribution",
        "employee_count": 24,
        "company_seniority_months": 116,
        "phone_primary": "+225 07 00 00 10 01",
        "email": "contact@ivoire-negocedemo.invalid",
        "addresses": [
            {
                "address_type": "siege_social",
                "country": "Côte d'Ivoire",
                "city": "Abidjan",
                "commune": "Plateau",
                "address_line": "Avenue Chardy, Immeuble Démo, 4e étage",
                "is_current": True,
            }
        ],
        "stakeholders": [
            {
                "full_name": "Kouadio N'Dri Marc (démo)",
                "id_document_type": "cni",
                "id_document_number": "DEMO-CI-10203040",
                "role_title": "Gérant",
                "is_legal_representative": True,
                "is_beneficial_owner": True,
                "ownership_percent": "60.00",
                "is_pep": False,
            },
            {
                "full_name": "Aïcha Bamba (démo)",
                "id_document_type": "cni",
                "id_document_number": "DEMO-CI-10203041",
                "role_title": "Associée",
                "is_legal_representative": False,
                "is_beneficial_owner": True,
                "ownership_percent": "40.00",
                "is_pep": False,
            },
        ],
        "financials": [
            _financial_year(
                2023,
                {
                    "revenue_fcfa": 220_000_000,
                    "ebitda_fcfa": 38_000_000,
                    "ebit_fcfa": 28_000_000,
                    "depreciation_amortization_fcfa": 10_000_000,
                    "financial_charges_fcfa": 6_000_000,
                    "net_income_fcfa": 16_000_000,
                    "equity_fcfa": 65_000_000,
                    "total_assets_fcfa": 170_000_000,
                    "financial_debt_fcfa": 45_000_000,
                    "cash_fcfa": 20_000_000,
                    "inventory_fcfa": 28_000_000,
                    "accounts_receivable_fcfa": 40_000_000,
                    "supplier_debt_fcfa": 32_000_000,
                },
            ),
            _financial_year(
                2024,
                {
                    "revenue_fcfa": 240_000_000,
                    "ebitda_fcfa": 42_000_000,
                    "ebit_fcfa": 32_000_000,
                    "depreciation_amortization_fcfa": 10_000_000,
                    "financial_charges_fcfa": 5_500_000,
                    "net_income_fcfa": 19_000_000,
                    "equity_fcfa": 72_000_000,
                    "total_assets_fcfa": 180_000_000,
                    "financial_debt_fcfa": 42_000_000,
                    "cash_fcfa": 22_000_000,
                    "inventory_fcfa": 30_000_000,
                    "accounts_receivable_fcfa": 42_000_000,
                    "supplier_debt_fcfa": 33_000_000,
                },
            ),
            _financial_year(
                2025,
                {
                    "revenue_fcfa": 260_000_000,
                    "ebitda_fcfa": 47_000_000,
                    "ebit_fcfa": 36_000_000,
                    "depreciation_amortization_fcfa": 11_000_000,
                    "financial_charges_fcfa": 5_000_000,
                    "net_income_fcfa": 22_000_000,
                    "equity_fcfa": 80_000_000,
                    "total_assets_fcfa": 195_000_000,
                    "financial_debt_fcfa": 40_000_000,
                    "cash_fcfa": 25_000_000,
                    "inventory_fcfa": 32_000_000,
                    "accounts_receivable_fcfa": 45_000_000,
                    "supplier_debt_fcfa": 35_000_000,
                },
            ),
        ],
        "top_clients": [
            {
                "fiscal_year": 2025,
                "client_rank": 1,
                "client_name": "Distributeurs Associés Démo",
                "revenue_share_percent": "22.00",
                "sales_volume_fcfa": "57200000",
            },
            {
                "fiscal_year": 2025,
                "client_rank": 2,
                "client_name": "Centrales d'Achats Démo",
                "revenue_share_percent": "14.00",
                "sales_volume_fcfa": "36400000",
            },
            {
                "fiscal_year": 2025,
                "client_rank": 3,
                "client_name": "Supérettes Démo",
                "revenue_share_percent": "9.00",
                "sales_volume_fcfa": "23400000",
            },
        ],
        "commitments": [
            {
                "creditor_name": "Banque Partenaire Démo",
                "commitment_type": "credit_moyen_terme",
                "outstanding_balance_fcfa": "15000000",
                "installment_amount_fcfa": "750000",
                "next_due_date": "2027-01-31",
                "maturity_date": "2028-12-31",
            }
        ],
        "documents": [],
    }


def _company_two_payload() -> dict:
    """PME sans états financiers : crée un dossier « incomplet » à compléter."""
    return {
        "client_type": "personne_morale",
        "segment": "pme",
        "company_name": "Atelier Kossi & Fils SARL (démo)",
        "rccm_number": "CI-ABJ-DEMO-B-2025-002",
        "tax_id_dgi": "DEMO-0002-B",
        "incorporation_date": "2021-09-10",
        "legal_form": "SARL",
        "business_sector": "Industrie et Transformation",
        "employee_count": 11,
        "company_seniority_months": 63,
        "phone_primary": "+225 07 00 00 10 02",
        "email": "contact@atelier-kossidemo.invalid",
        "addresses": [
            {
                "address_type": "siege_social",
                "country": "Côte d'Ivoire",
                "city": "Abidjan",
                "commune": "Yopougon",
                "address_line": "Zone industrielle Démo, rue des Artisans",
                "is_current": True,
            }
        ],
        "stakeholders": [
            {
                "full_name": "Kossi Yao (démo)",
                "id_document_type": "cni",
                "id_document_number": "DEMO-CI-10203042",
                "role_title": "Gérant",
                "is_legal_representative": True,
                "is_beneficial_owner": True,
                "ownership_percent": "100.00",
                "is_pep": False,
            }
        ],
        "financials": [],
        "top_clients": [],
        "commitments": [],
        "documents": [],
    }


def _loan_payload(
    customer_id: str,
    *,
    loan_type_id: int,
    amount: str,
    duration_months: int,
    rate: str,
    loan_purpose: str,
    fees: str = "0",
    insurance: str = "0",
    commission: str = "0",
    other_fees: str = "0",
    collateral: list | None = None,
) -> dict:
    return {
        "customer_id": customer_id,
        "loan_type_id": loan_type_id,
        "requested_amount_fcfa": amount,
        "duration_months": duration_months,
        "proposed_rate_percent": rate,
        "fees_fcfa": fees,
        "insurance_fcfa": insurance,
        "commission_fcfa": commission,
        "other_fees_fcfa": other_fees,
        "loan_purpose": loan_purpose,
        "collateral": collateral or [],
    }


def seed_demo_data(demo_engine) -> None:
    """Peuple un schéma de démonstration neuf avec des données fictives cohérentes."""
    # Import tardif : évite un cycle au chargement des routeurs.
    from app.routers.customers import create_customer
    from app.routers.loans import create_loan_application
    from app.schemas.application import LoanApplicationCreate
    from app.schemas.customer import CustomerCreate

    factory = sessionmaker(bind=demo_engine, autocommit=False, autoflush=False)
    db = factory()
    request = _seed_request()
    try:
        demo_user = User(
            id=DEMO_USER_ID,
            email=DEMO_USER_EMAIL,
            # Compte de démonstration non connectable : aucun mot de passe utilisable.
            password_hash="!demo-account-disabled!",
            full_name=DEMO_USER_NAME,
            role=DEMO_USER_ROLE,
            agency=DEMO_USER_AGENCY,
            is_active=True,
            mfa_enabled=False,
            auteur="demo-seed",
            version="1.0",
            is_modifiable=False,
        )
        db.add(demo_user)
        db.commit()

        # --- Particuliers -------------------------------------------------
        individuals = [
            (
                _person_payload(
                    first_name="Awa",
                    last_name="Koné (démo)",
                    date_of_birth="1991-04-12",
                    gender="F",
                    document_number="DEMO-CI-0001001",
                    phone="+225 07 00 00 20 01",
                    email="awa.kone@demo.invalid",
                    city="Abidjan",
                    commune="Cocody",
                    address_line="Rue des Jardins, résidence Démo, bâtiment A",
                    profession="Chargée de clientèle",
                    employer_name="Société Ivoirienne de Services (démo)",
                    employment_status="salarie_prive",
                    seniority_months=54,
                    monthly_income="750000",
                    expenses={
                        "rent": "150000",
                        "food": "100000",
                        "transport": "50000",
                        "utilities": "30000",
                        "telecom": "20000",
                    },
                    liabilities=[
                        {
                            "liability_type": "microcredit",
                            "creditor_institution": "Microcrédit Démo",
                            "monthly_payment_fcfa": "25000",
                            "remaining_balance_fcfa": "120000",
                        }
                    ],
                    assets=[
                        {
                            "asset_type": "epargne",
                            "description": "Épargne projet (démo)",
                            "estimated_value_fcfa": "500000",
                            "associated_debt_fcfa": "0",
                        }
                    ],
                ),
                _loan_payload(
                    "CUSTOMER_ID",
                    loan_type_id=1,
                    amount="3000000",
                    duration_months=24,
                    rate="7.00",
                    loan_purpose="consommation_courante",
                    fees="30000",
                    insurance="20000",
                ),
            ),
            (
                _person_payload(
                    first_name="Yao",
                    last_name="N'Guessan (démo)",
                    date_of_birth="1985-11-03",
                    gender="M",
                    document_number="DEMO-CI-0001002",
                    phone="+225 07 00 00 20 02",
                    email="yao.nguessan@demo.invalid",
                    city="Yamoussoukro",
                    commune="Habitat",
                    address_line="Quartier Habitat, rue de la Paix (démo)",
                    profession="Infirmier",
                    employer_name="Centre hospitalier public (démo)",
                    employment_status="fonctionnaire",
                    employer_type="public",
                    seniority_months=96,
                    monthly_income="650000",
                    expenses={
                        "rent": "90000",
                        "food": "90000",
                        "transport": "40000",
                        "utilities": "25000",
                        "telecom": "15000",
                        "education": "30000",
                    },
                    children_count=2,
                    household_size=4,
                ),
                _loan_payload(
                    "CUSTOMER_ID",
                    loan_type_id=2,
                    amount="4500000",
                    duration_months=36,
                    rate="7.50",
                    loan_purpose="automobile",
                    fees="75000",
                    insurance="50000",
                ),
            ),
            (
                _person_payload(
                    first_name="Mariam",
                    last_name="Traoré (démo)",
                    date_of_birth="1988-07-25",
                    gender="F",
                    document_number="DEMO-CI-0001003",
                    phone="+225 07 00 00 20 03",
                    email="mariam.traore@demo.invalid",
                    city="Bouaké",
                    commune="Air France",
                    address_line="Quartier Air France, avenue Démo",
                    profession="Enseignante",
                    employer_name="Lycée public (démo)",
                    employment_status="fonctionnaire",
                    employer_type="public",
                    seniority_months=84,
                    monthly_income="900000",
                    expenses={
                        "rent": "140000",
                        "food": "120000",
                        "transport": "45000",
                        "utilities": "35000",
                        "telecom": "20000",
                        "education": "60000",
                    },
                    marital_status="divorce",
                    children_count=1,
                    household_size=3,
                ),
                _loan_payload(
                    "CUSTOMER_ID",
                    loan_type_id=1,
                    amount="5000000",
                    duration_months=36,
                    rate="8.50",
                    loan_purpose="consommation_courante",
                    fees="75000",
                    insurance="60000",
                ),
            ),
            (
                _person_payload(
                    first_name="Jean-Marc",
                    last_name="Koffi (démo)",
                    date_of_birth="1980-01-19",
                    gender="M",
                    document_number="DEMO-CI-0001004",
                    phone="+225 07 00 00 20 04",
                    email="jeanmarc.koffi@demo.invalid",
                    city="Abidjan",
                    commune="Marcory",
                    address_line="Boulevard Démo, immeuble Les Palmiers",
                    profession="Directeur commercial",
                    employer_name="Groupe Agro Démo",
                    employment_status="salarie_prive",
                    seniority_months=120,
                    monthly_income="1500000",
                    expenses={
                        "rent": "250000",
                        "food": "150000",
                        "transport": "75000",
                        "utilities": "50000",
                        "telecom": "25000",
                        "insurance": "40000",
                        "other": "40000",
                    },
                    children_count=2,
                    household_size=4,
                    assets=[
                        {
                            "asset_type": "vehicule",
                            "description": "Véhicule de famille (démo)",
                            "estimated_value_fcfa": "6000000",
                            "associated_debt_fcfa": "0",
                        }
                    ],
                ),
                None,  # dossier « brouillon » créé directement plus bas
            ),
        ]

        created_customers = []
        for customer_data, loan_data in individuals:
            customer = create_customer(
                CustomerCreate.model_validate(customer_data), request, db, demo_user
            )
            created_customers.append(customer)
            if loan_data is not None:
                payload = dict(loan_data)
                payload["customer_id"] = customer.id
                create_loan_application(
                    LoanApplicationCreate.model_validate(payload), request, db, demo_user
                )

        # Dossier « brouillon » pour montrer une demande non encore soumise.
        draft_customer = created_customers[3]
        draft = LoanApplication(
            customer_id=draft_customer.id,
            loan_type_id=3,
            requested_amount_fcfa=Decimal("15000000"),
            duration_months=120,
            proposed_rate_percent=Decimal("7.50"),
            fees_fcfa=Decimal("150000"),
            insurance_fcfa=Decimal("150000"),
            commission_fcfa=Decimal("0"),
            other_fees_fcfa=Decimal("0"),
            loan_purpose="logement",
            application_channel="agence",
            processing_branch=DEMO_USER_AGENCY,
            status="brouillon",
            submitted_by=DEMO_USER_ID,
            agency=DEMO_USER_AGENCY,
        )
        db.add(draft)
        db.commit()

        # --- Personnes morales --------------------------------------------
        company_one = create_customer(
            CustomerCreate.model_validate(_company_one_payload()), request, db, demo_user
        )
        create_loan_application(
            LoanApplicationCreate.model_validate(
                _loan_payload(
                    str(company_one.id),
                    loan_type_id=8,
                    amount="25000000",
                    duration_months=48,
                    rate="8.50",
                    loan_purpose="achat_equipement",
                    fees="150000",
                    insurance="112500",
                    commission="30000",
                    collateral=[
                        {
                            "collateral_type": "nantissement_materiel",
                            "owner_type": "proprietaire",
                            "estimated_value_fcfa": "40000000",
                            "valuation_date": "2026-11-15",
                            "retention_rate_percent": "50.00",
                            "lien_rank": 1,
                            "liquidity_level": "moyen",
                            "location": "Entrepôt Démo, Yopougon",
                        }
                    ],
                )
            ),
            request,
            db,
            demo_user,
        )

        company_two = create_customer(
            CustomerCreate.model_validate(_company_two_payload()), request, db, demo_user
        )
        create_loan_application(
            LoanApplicationCreate.model_validate(
                _loan_payload(
                    str(company_two.id),
                    loan_type_id=9,
                    amount="8000000",
                    duration_months=24,
                    rate="9.00",
                    loan_purpose="fonds_de_roulement",
                    fees="40000",
                    insurance="30000",
                )
            ),
            request,
            db,
            demo_user,
        )

        # Notification d'accueil pour rendre la page Notifications vivante.
        db.add(
            InternalNotification(
                user_id=DEMO_USER_ID,
                notification_type="bienvenue_demo",
                title="Bienvenue dans la démonstration",
                message=(
                    "Cette session contient uniquement des données fictives. "
                    "Vous pouvez créer des clients et des demandes, puis réinitialiser la démo à tout moment."
                ),
                link="/",
            )
        )
        db.commit()
    finally:
        db.close()
