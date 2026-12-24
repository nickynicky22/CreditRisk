"""
Harness de tests CreditRisk.

Les tests tournent contre le PostgreSQL local, mais dans un schema isolé
« creditrisk_test » (et non dans le schema public) pour ne jamais toucher aux
donnees de developpement. Les tables de reference (decision_rules,
regulatory_usury_rates, loan_types, credit_rating_scale) sont copies depuis
le schema public, qui est la source de verite du reference.

Execution :  cd backend && venv/Scripts/python.exe -m pytest -q
"""

import os
import pathlib
import sys
import unicodedata

import pytest
from decimal import Decimal

# Les tests s'executent hors production : la documentation OpenAPI doit rester fermee
# (P0-2). Ces variables prement sur le fichier .env (priorite des variables d'environnement).
os.environ["APP_ENV"] = "test"
os.environ["API_DOCS_ENABLED"] = "false"
# LOT C — les tests ne dépendent pas de l'environnement du shell. Une variable

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app.config import settings  # noqa: E402
from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.auth.security import hash_password  # noqa: E402
from app.models import User  # noqa: E402

TEST_SCHEMA = "creditrisk_test"
PASSWORD = "TestPassword123!"
REFERENCE_TABLES = [
    "decision_rules",
    "regulatory_usury_rates",
    "loan_types",
    "credit_rating_scale",
]

# LOT 3C — jeu de regles provisoires identique a la migration 0007. Les tests
# n'utilisent pas la base `public` : la table est creee par create_all puis
#amorcee ici, sans jamais dependre d'une migration deja appliquee.
DELEGATION_SEEDS = (
    # LOT 2C — Délégations particuliers
    ("charged_clientelle", "0", "3000000"),
    ("directeur_agence", "0", "15000000"),
    ("direction_regionale", "0", "40000000"),
    ("comite_credit", "0", None),
    # LOT 3C — Délégations entreprises (existants)
    ("supervisor", "0", "20000000"),
    ("pme_director", "0", "150000000"),
    ("credit_committee", "0", None),
)

# Mapping des codes de regle JSON vers les colonnes de la table decision_rules
RULE_CODE_TO_CATEGORY = {
    "AGE_MIN": "age",
    "AGE_MAX": "age",
    "SALAIRE_DOMICILE_3MOIS": "employment_stability",
    "ANCIENNETE_CDI_12MOIS": "employment_stability",
    "ANCIENNETE_FONCTIONNAIRE_6MOIS": "employment_stability",
    "CDD_COVERAGE_PRET": "contract_duration",
    "RESIDENT_IVOIRIEN": "residence",
    "TITRE_SEJOUR_VALIDITE": "residence",
    "DEFAUT_PAIEMENT_90J": "incident_paiement",
    "RETARD_<30_JOURS_UNE_Fois_SANS_12MOIS": "incident_paiement",
    "MEMoire_24MOIS_INCIDENT_REGULARISE": "incident_paiement",
    "ENGAGEMENT_MAX_3": "engagements_count",
    "ENGAGEMENTS_ETABLISSEMENTS_AUTORES": "engagements_count",
    "PRODUIT_CONSOMMATION": "product",
    "PRODUIT_AUTOMOBILE": "product",
    "PRODUIT_AVANCE_SALAIRE": "product",
    "PRODUIT_DECOUVERTE": "product",
    "DIFFERE_PRETORATO_1": "first_echeance",
}

RULE_CODE_TO_SEGMENT = {
    "AGE_MIN": "personne_physique",
    "AGE_MAX": "personne_physique",
    "SALAIRE_DOMICILE_3MOIS": "personne_physique",
    "ANCIENNETE_CDI_12MOIS": "personne_physique",
    "ANCIENNETE_FONCTIONNAIRE_6MOIS": "personne_physique",
    "CDD_COVERAGE_PRET": "personne_physique",
    "RESIDENT_IVOIRIEN": "personne_physique",
    # decision_rules.segment est un varchar(20) : « personne_physique_etranger »
    # ne tient pas dans la colonne, on rattache la règle au segment général.
    "TITRE_SEJOUR_VALIDITE": "personne_physique",
    "DEFAUT_PAIEMENT_90J": "personne_physique",
    "RETARD_<30_JOURS_UNE_Fois_SANS_12MOIS": "personne_physique",
    "MEMoire_24MOIS_INCIDENT_REGULARISE": "personne_physique",
    "ENGAGEMENT_MAX_3": "personne_physique",
    "ENGAGEMENTS_ETABLISSEMENTS_AUTORES": "personne_physique",
    "PRODUIT_CONSOMMATION": "personne_physique",
    "PRODUIT_AUTOMOBILE": "personne_physique",
    "PRODUIT_AVANCE_SALAIRE": "personne_physique",
    "PRODUIT_DECOUVERTE": "personne_physique",
    "DIFFERE_PRETORATO_1": "personne_physique",
}

RULE_CODE_TO_THRESHOLD = {
    "AGE_MIN": "21",
    "AGE_MAX": "62",
    "SALAIRE_DOMICILE_3MOIS": "3",
    "ANCIENNETE_CDI_12MOIS": "12",
    "ANCIENNETE_FONCTIONNAIRE_6MOIS": "6",
    "CDD_COVERAGE_PRET": "1",
    "RESIDENT_IVOIRIEN": "ci",
    "TITRE_SEJOUR_VALIDITE": "12",
    "DEFAUT_PAIEMENT_90J": "90",
    "RETARD_<30_JOURS_UNE_Fois_SANS_12MOIS": "30",
    "MEMoire_24MOIS_INCIDENT_REGULARISE": "24",
    "ENGAGEMENT_MAX_3": "3",
    "ENGAGEMENTS_ETABLISSEMENTS_AUTORES": "0",
    "PRODUIT_CONSOMMATION": "consommation",
    "PRODUIT_AUTOMOBILE": "automobile",
    "PRODUIT_AVANCE_SALAIRE": "avance_salaire",
    "PRODUIT_DECOUVERTE": "decouverte",
    "DIFFERE_PRETORATO_1": "365",
}


def _admin_engine():
    return create_engine(settings.database_url, isolation_level="AUTOCOMMIT")


def _test_engine():
    # connect_args options : chaque connexion ouvre la session avec le search_path
    # du schema de test, y compris celles ouvertes par l'application.
    return create_engine(
        settings.database_url,
        connect_args={"options": f"-csearch_path={TEST_SCHEMA}"},
    )


@pytest.fixture(scope="session")
def test_engine():
    admin = _admin_engine()
    with admin.connect() as conn:
        conn.execute(text(f"DROP SCHEMA IF EXISTS {TEST_SCHEMA} CASCADE"))
        conn.execute(text(f"CREATE SCHEMA {TEST_SCHEMA}"))
    admin.dispose()

    engine = _test_engine()
    Base.metadata.create_all(engine)

    # LOT 2.E — gardes-fous PostgreSQL (déclencheur de statut). En production, ils
    # sont installés par scripts/migrations/0002_lot2_teg_identite_etats.sql.
    from app.services.integrity import ensure_integrity_guards

    ensure_integrity_guards(engine)

    with engine.begin() as conn:
        # LOT 5B — séquence de chaînage d'audit dans le schéma de test.
        conn.execute(text(f"CREATE SEQUENCE IF NOT EXISTS {TEST_SCHEMA}.audit_logs_chain_seq"))

        for table in REFERENCE_TABLES:
            if table == "decision_rules":
                # Peuplement via référentiel versionné ci-dessous (schémas public/test peuvent diverger).
                # Les règles de politique de crédit (AGE_MIN, DTI_MAX, PD_MAX, TAEG_USURY…)
                # ne figurent pas dans le référentiel JSON : elles viennent de la base de
                # référence, sinon le moteur de décision n'évalue aucune règle.
                conn.execute(
                    text(
                        "INSERT INTO decision_rules (rule_code, rule_label, rule_category, segment, "
                        "threshold_value, comparison_operator, is_blocking, is_active, version, "
                        "date_effet, auteur, is_modifiable, created_at) "
                        "SELECT rule_code, rule_label, rule_category, segment, threshold_value, "
                        "comparison_operator, is_blocking, is_active, '1.0', CURRENT_DATE, "
                        "'test-harness', FALSE, NOW() FROM public.decision_rules "
                        "ON CONFLICT (rule_code) DO NOTHING"
                    )
                )
                continue
            try:
                conn.execute(text(f"INSERT INTO {table} SELECT * FROM public.{table} ON CONFLICT DO NOTHING"))
            except Exception:
                try:
                    conn.execute(text(f"INSERT INTO {table} SELECT * FROM public.{table}"))
                except Exception:
                    pass
        # LOT 2B — peupler la table decision_rules depuis le référentiel versionné
        try:
            from app.services.business_referential import load_referential
            referentiel = load_referential()
        except Exception:
            referentiel = None
        if referentiel is not None:
            for rule in getattr(referentiel, "rules", []) or []:
                # Ne insérer que les règles personne_physique (et celles sans segment ou segment pp)
                if rule.segment and rule.segment.startswith("personne_physique"):
                    # Le code du référentiel peut porter des accents que la table
                    # de correspondance n'a pas : on compare sans accents.
                    normalized = "".join(
                        c for c in unicodedata.normalize("NFD", rule.code)
                        if not unicodedata.combining(c)
                    )
                    category = (
                        RULE_CODE_TO_CATEGORY.get(rule.code)
                        or RULE_CODE_TO_CATEGORY.get(normalized)
                        or "autre"
                    )
                    seuil = rule.threshold
                    segment = RULE_CODE_TO_SEGMENT.get(rule.code)
                    is_blocking = rule.blocking
                    try:
                        seuil_val = None if seuil is None else float(seuil) if isinstance(seuil, Decimal) else float(Decimal(str(seuil)))
                    except Exception:
                        seuil_val = None
                    try:
                        conn.execute(
                            text(
                                "INSERT INTO decision_rules (rule_code, rule_label, rule_category, segment, threshold_value, comparison_operator, is_blocking, is_active, version, date_effet, auteur, is_modifiable, created_at) "
                                "VALUES (:code, :label, :category, :segment, :seuil, :operator, :is_blocking, TRUE, '1.0', CURRENT_DATE, 'test-harness', FALSE, NOW()) "
                                "ON CONFLICT (rule_code) DO UPDATE SET "
                                "rule_label = EXCLUDED.rule_label, rule_category = EXCLUDED.rule_category, "
                                "segment = EXCLUDED.segment, threshold_value = EXCLUDED.threshold_value, "
                                "comparison_operator = EXCLUDED.comparison_operator, is_blocking = EXCLUDED.is_blocking, "
                                "is_active = TRUE, created_at = NOW()"
                            ),
                            {
                                "code": rule.code,
                                "label": rule.label,
                                "category": category,
                                "segment": segment,
                                "seuil": seuil_val,
                                "operator": rule.operator,
                                "is_blocking": is_blocking,
                            },
                        )
                    except Exception:
                        pass
        # LOT 2.E — grace-fous de validation de statut
        for role, minimum, maximum in DELEGATION_SEEDS:
            conn.execute(
                text(
                    "INSERT INTO delegation_rules "
                    "(id, client_type, role, min_amount_fcfa, max_amount_fcfa, "
                    " requires_double_validation, effective_from, is_active, approval_reference) "
                    "VALUES (gen_random_uuid(), 'personne_morale', :role, :minimum, :maximum, "
                    " TRUE, DATE '2026-11-04', TRUE, 'Test LOT 3C') "
                    "ON CONFLICT (client_type, role, effective_from) DO NOTHING"
                ),
                {"role": role, "minimum": minimum, "maximum": maximum},
            )

    # Le startup de l'application synchronise la base réelle ; le schéma isolé
    # doit recevoir la même source unique avant les tests HTTP.
    from app.services.rule_registry import sync_decision_rules

    with sessionmaker(bind=engine)() as db:
        sync_decision_rules(db)

    yield engine

    Base.metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(scope="session")
def test_session_factory(test_engine):
    return sessionmaker(bind=test_engine, autocommit=False, autoflush=False)


@pytest.fixture()
def db_session(test_session_factory):
    """Session ORM sur le schéma de test, pour les tests d'intégration."""
    db = test_session_factory()
    try:
        yield db
    finally:
        db.rollback()
        db.close()


@pytest.fixture(scope="session")
def client(test_engine, test_session_factory):
    def _get_db():
        db = test_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    from fastapi.testclient import TestClient

    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(scope="session")
def accounts(test_session_factory):
    """Un compte par rôle, créés directement en base (pas de bootstrap admin)."""
    users = {
        # clé de test  : (email, nom affiché, rôle applicatif, agence)
        "admin": ("admin@test.local", "Administrateur Test", "admin", None),
        "analyst_a": ("analyst.a@test.local", "Analyste A", "analyst", "AG-A"),
        "analyst_b": ("analyst.b@test.local", "Analyste B", "analyst", "AG-B"),
        "supervisor_a": ("supervisor.a@test.local", "Superviseur A", "supervisor", "AG-A"),
        "supervisor_b": ("supervisor.b@test.local", "Superviseur B", "supervisor", "AG-B"),
        "back_office_a": ("backoffice.a@test.local", "Back-office A", "back_office", "AG-A"),
        "back_office_b": ("backoffice.b@test.local", "Back-office B", "back_office", "AG-B"),
        "committee": ("committee@test.local", "Comité Test", "credit_committee", None),
        "committee_2": ("committee.2@test.local", "Comité Test 2", "credit_committee", None),
        "pme_director": ("pme.director@test.local", "Directeur PME", "pme_director", None),
        "pme_director_2": ("pme.director.2@test.local", "Directeur PME 2", "pme_director", None),
        "auditor": ("auditor@test.local", "Auditeur Test", "auditor", None),
        "locked": ("locked@test.local", "Compte Verrouillé", "analyst", "AG-A"),
    }
    password_hash = hash_password(PASSWORD)
    from datetime import date
    with test_session_factory() as db:
        for _key, (address, name, role, agency) in users.items():
            if not db.query(User).filter_by(email=address).first():
                db.add(User(
                    email=address,
                    password_hash=password_hash,
                    full_name=name,
                    role=role,
                    agency=agency,
                    date_effet=date.today(),
                    auteur="test-harness",
                    version="1.0",
                    is_modifiable=False,
                    is_active=True,
                    mfa_enabled=False,
                ))
        db.commit()
    return {"password": PASSWORD, **{k: v[0] for k, v in users.items()}}


def totp_secret_for(client, email: str) -> str | None:
    """Lit le secret TOTP d'un compte dans la base de test (harnais de test
    uniquement : l'API ne réémet jamais un secret déjà actif)."""
    from app.database import get_db
    from app.models import User

    override = client.app.dependency_overrides.get(get_db)
    assert override is not None, "base de test non branchée"
    generator = override()
    db = next(generator)
    try:
        row = db.query(User).filter(User.email == email).first()
        return row.totp_secret if row else None
    finally:
        try:
            next(generator)
        except StopIteration:
            pass


def login(client, email: str, password: str | None = None):
    """Connecte le client de test.

    LOT 1 : le jeton est déposé dans un cookie HttpOnly. LOT 5B : les rôles
    privilégiés exigent une double authentification ; le helper l'accomplit de
    manière transparente (enrôlement + confirmation TOTP) pour préserver les tests
    existants tout en respectant l'exigence MFA.
    """
    response = client.post(
        "/auth/login",
        data={"username": email, "password": password or PASSWORD},
    )
    assert response.status_code == 200, response.text
    body = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}

    from app.config import settings

    if body.get("mfa_required") and body.get("mfa_challenge"):
        import pyotp

        challenge = body["mfa_challenge"]
        enroll = client.post("/auth/mfa/enroll", json={"challenge": challenge})
        if enroll.status_code == 409:
            # Compte déjà enrôlé : le secret n'est jamais réémis par l'API, le
            # harnais le lit dans la base de test.
            secret = totp_secret_for(client, email)
            assert secret, f"Compte {email} sans secret TOTP en base"
            code = pyotp.TOTP(secret).now()
            confirm = client.post("/auth/mfa/verify", json={"challenge": challenge, "code": code})
        else:
            assert enroll.status_code == 200, enroll.text
            secret = enroll.json()["secret"]
            code = pyotp.TOTP(secret).now()
            confirm = client.post("/auth/mfa/confirm", json={"challenge": challenge, "code": code})
            if confirm.status_code == 409 or confirm.status_code == 401:
                # déjà enrôlé/conflict : tenter vérification
                code = pyotp.TOTP(secret).now()
                confirm = client.post("/auth/mfa/verify", json={"challenge": challenge, "code": code})
        assert confirm.status_code == 200, confirm.text

    token = client.cookies.get(settings.session_cookie_name)
    assert token, f"Aucun cookie de session posé par /auth/login (body={body})"
    return {"Authorization": f"Bearer {token}"}


def person_payload(suffix: str, document_number: str | None = None,
                   first_name: str = "Awa", last_name: str = "Koné",
                   birth: str = "1990-04-12") -> dict:
    return {
        "client_type": "personne_physique",
        "segment": "particulier",
        "first_name": first_name,
        "last_name": last_name,
        "date_of_birth": birth,
        "gender": "F",
        "nationality": "Ivoirienne",
        "phone_primary": f"+225070000{suffix}",
        "email": f"client{suffix}@test.local",
        "addresses": [
            {
                "address_type": "domicile",
                "city": "Abidjan",
                "commune": "Cocody",
                "address_line": f"Rue {suffix}, Cocody",
                "is_current": True,
            }
        ],
        "identification": [
            {
                "document_type": "cni",
                "document_number": document_number or f"CNI-TEST-{suffix}",
                "expiry_date": "2030-01-01",
            }
        ],
        "household": {
            "marital_status": "celibataire",
            "children_count": 0,
            "dependents_count": 0,
            "household_size": 1,
            "household_charges_fcfa": 0,
        },
        "employment": {
            "employment_status": "salarie_prive",
            "employer_name": "Société Test",
            "contract_type": "CDI",
            "total_seniority_months": 48,
            "current_employer_seniority_months": 48,
            "salary_domiciled_months": 12,
        },
        "income": {"monthly_income_fcfa": "750000"},
        "expenses": {
            "rent_fcfa": "120000",
            "food_fcfa": "100000",
            "transport_fcfa": "50000",
        },
        "liabilities": [],
        "assets": [],
    }


def loan_payload(customer_id: str, amount: str = "2000000", duration: int = 24,
                 rate: str = "12.0", loan_type_id: int = 1, **extra) -> dict:
    payload = {
        "customer_id": customer_id,
        "loan_type_id": loan_type_id,
        "requested_amount_fcfa": amount,
        "duration_months": duration,
        "proposed_rate_percent": rate,
        "loan_purpose": "consommation_courante",
        "collateral": [],
    }
    payload.update(extra)
    return payload