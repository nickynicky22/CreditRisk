"""LOT 5 — Alembic : montée et descente sur une base qui contient des données.

Le test rejoue les migrations dans un schéma PostgreSQL jetable (search_path),
jamais dans « public » : la base de développement n'est pas touchée et le test
peut tourner en CI comme sur un poste.

Séquence vérifiée :
  1. montée complète sur un schéma vide ;
  2. insertion de données métier (client, dossier, piste d'audit, tentatives de
     connexion) ;
  3. descente d'une révision : les index de la révision disparaissent, les
     données restent intactes ;
  4. remontée : les index reviennent, les données sont toujours là ;
  5. descente complète (« base ») : les tables disparaissent ;
  6. remontée complète : le schéma est reconstruit.
"""
from __future__ import annotations

import pathlib
import uuid

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import settings

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
ALEMBIC_DIR = BACKEND_DIR / "alembic"

HEAD = "0004_schema_alignment"
PREVIOUS = "0002_lot5_indexes"

INDEXES_0003 = {
    "ix_loan_applications_submitted_at_id",
    "ix_customers_created_at_id",
    "ix_users_created_at",
}
INDEXES_0002 = {
    "ix_loan_applications_customer_id",
    "ix_loan_applications_status_submitted",
    "ix_loan_applications_agency_submitted",
    "ix_customers_agency_created",
    "ix_customers_type_segment",
    "ix_credit_scores_application",
    "ix_status_transitions_app_occurred",
    "ix_audit_logs_performed_at",
    "ix_audit_logs_record",
    "ix_fraud_alerts_status",
    "ix_login_attempts_email_attempted",
    "ix_loans_customer_id",
}

USER_ID = "11111111-1111-1111-1111-111111111111"
CUSTOMER_IDS = (
    "22222222-2222-2222-2222-222222222221",
    "22222222-2222-2222-2222-222222222222",
)

# Une instruction par entrée : psycopg2 refuse plusieurs commandes dans un
# execute() paramétré (elles seraient préparées ensemble).
DATA_STATEMENTS = (
    (
        """
        INSERT INTO users (id, email, password_hash, full_name, role, is_active)
        VALUES (:user_id, 'migration@test.local', 'x', 'Compte Migration', 'admin', TRUE)
        """,
        {"user_id": USER_ID},
    ),
    (
        """
        INSERT INTO loan_types (id, code, label_fr, segment, min_rate_percent,
                                max_rate_percent, max_duration_months)
        VALUES (1, 'MIGR', 'Prêt de test migration', 'particulier', 1.0, 20.0, 60)
        """,
        {},
    ),
    (
        """
        INSERT INTO customers (id, customer_number, client_type, segment,
                               customer_status, compliance_status, created_by, agency, created_at)
        VALUES (:customer_1, 'CR-MIGR-000001', 'personne_physique', 'particulier',
                'nouveau', 'en_attente', :user_id, 'AG-MIGR', now() - interval '2 days'),
               (:customer_2, 'CR-MIGR-000002', 'personne_physique', 'particulier',
                'nouveau', 'en_attente', :user_id, 'AG-MIGR', now() - interval '1 day')
        """,
        {"user_id": USER_ID, "customer_1": CUSTOMER_IDS[0], "customer_2": CUSTOMER_IDS[1]},
    ),
    (
        """
        INSERT INTO loan_applications (
            id, customer_id, loan_type_id, requested_amount_fcfa, currency,
            duration_months, proposed_rate_percent, fees_fcfa, insurance_fcfa,
            commission_fcfa, other_fees_fcfa, repayment_frequency, grace_period_months,
            personal_contribution_fcfa, loan_purpose, application_channel, status,
            usury_rate_checked, submitted_by, agency, submitted_at
        )
        SELECT gen_random_uuid(), CAST(:customer_1 AS uuid), 1, 2000000, 'XOF', 24,
               12.0, 0, 0, 0, 0, 'mensuelle', 0, 0, 'consommation_courante',
               'agence', 'en_revue', TRUE, CAST(:user_id AS uuid), 'AG-MIGR',
               now() - interval '3 hours'
        UNION ALL
        SELECT gen_random_uuid(), CAST(:customer_2 AS uuid), 1, 3500000, 'XOF', 36,
               11.0, 0, 0, 0, 0, 'mensuelle', 0, 0, 'consommation_courante',
               'agence', 'en_revue', TRUE, CAST(:user_id AS uuid), 'AG-MIGR',
               now() - interval '2 hours'
        """,
        {"user_id": USER_ID, "customer_1": CUSTOMER_IDS[0], "customer_2": CUSTOMER_IDS[1]},
    ),
    (
        """
        INSERT INTO audit_logs (table_name, record_id, action)
        VALUES ('customers', :customer_1, 'INSERT'),
               ('customers', :customer_2, 'INSERT'),
               ('loan_applications', :customer_1, 'DECISION')
        """,
        {"customer_1": CUSTOMER_IDS[0], "customer_2": CUSTOMER_IDS[1]},
    ),
    (
        """
        INSERT INTO login_attempts (email, success)
        VALUES ('migration@test.local', FALSE), ('migration@test.local', TRUE)
        """,
        {},
    ),
)

COUNTED_TABLES = ("customers", "loan_applications", "audit_logs", "login_attempts")
EXPECTED_COUNTS = {
    "customers": 2,
    "loan_applications": 2,
    "audit_logs": 3,
    "login_attempts": 2,
}


def _schema_url(schema: str) -> str:
    """URL de la base avec un search_path limité au schéma jetable."""
    base = make_url(settings.database_url)
    query = dict(base.query)
    query["options"] = f"-csearch_path={schema}"
    return base.set(query=query).render_as_string(hide_password=False)


def _admin_engine():
    return create_engine(settings.database_url, isolation_level="AUTOCOMMIT")


def _alembic_config(url: str) -> Config:
    config = Config()
    config.set_main_option("script_location", str(ALEMBIC_DIR))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    return config


def _indexes(url: str, schema: str) -> set[str]:
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            return set(
                conn.execute(
                    text("SELECT indexname FROM pg_indexes WHERE schemaname = :schema"),
                    {"schema": schema},
                ).scalars()
            )
    finally:
        engine.dispose()


def _tables(url: str, schema: str) -> set[str]:
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            return set(
                conn.execute(
                    text(
                        "SELECT table_name FROM information_schema.tables "
                        "WHERE table_schema = :schema"
                    ),
                    {"schema": schema},
                ).scalars()
            )
    finally:
        engine.dispose()


def _counts(url: str) -> dict[str, int]:
    engine = create_engine(url)
    try:
        with engine.connect() as conn:
            return {
                table: conn.execute(text(f"SELECT count(*) FROM {table}")).scalar()
                for table in COUNTED_TABLES
            }
    finally:
        engine.dispose()


@pytest.fixture()
def migrated_schema(monkeypatch):
    """Schéma vide, migrations pilotées par alembic, nettoyage garanti."""
    schema = f"lot5_migr_{uuid.uuid4().hex[:8]}"
    admin = _admin_engine()
    with admin.connect() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    admin.dispose()

    url = _schema_url(schema)
    # env.py lit settings.database_url : le search_path est porté par l'URL.
    monkeypatch.setattr(settings, "database_url", url)

    yield {"schema": schema, "url": url, "config": _alembic_config(url)}

    admin = _admin_engine()
    with admin.connect() as conn:
        conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
    admin.dispose()


def test_montee_sur_schema_vide(migrated_schema):
    command.upgrade(migrated_schema["config"], "head")

    tables = _tables(migrated_schema["url"], migrated_schema["schema"])
    assert {"customers", "loan_applications", "audit_logs", "alembic_version"} <= tables

    indexes = _indexes(migrated_schema["url"], migrated_schema["schema"])
    assert INDEXES_0002 <= indexes
    assert INDEXES_0003 <= indexes


def test_descente_et_remontee_conservent_les_donnees(migrated_schema):
    url, schema, config = migrated_schema["url"], migrated_schema["schema"], migrated_schema["config"]
    command.upgrade(config, "head")

    engine = create_engine(url)
    try:
        with engine.begin() as conn:
            for statement, parameters in DATA_STATEMENTS:
                conn.execute(text(statement), parameters)
    finally:
        engine.dispose()
    assert _counts(url) == EXPECTED_COUNTS

    # Descente d'une révision : seuls les index de 0003 disparaissent.
    command.downgrade(config, PREVIOUS)
    indexes = _indexes(url, schema)
    assert not (INDEXES_0003 & indexes), "les index de 0003 survivent à la descente"
    assert INDEXES_0002 <= indexes, "la descente a emporté des index d'une révision antérieure"
    assert _counts(url) == EXPECTED_COUNTS, "la descente a modifié les données"

    # Remontée : les index reviennent, les données sont intactes.
    command.upgrade(config, "head")
    indexes = _indexes(url, schema)
    assert INDEXES_0003 <= indexes
    assert INDEXES_0002 <= indexes
    assert _counts(url) == EXPECTED_COUNTS


def test_descente_complete_puis_reconstruction(migrated_schema):
    url, schema, config = migrated_schema["url"], migrated_schema["schema"], migrated_schema["config"]
    command.upgrade(config, "head")

    command.downgrade(config, "base")
    tables = _tables(url, schema)
    assert "customers" not in tables, "la descente complète laisse des tables métier"
    assert "loan_applications" not in tables

    command.upgrade(config, "head")
    tables = _tables(url, schema)
    assert {"customers", "loan_applications", "credit_scores"} <= tables
    assert _counts(url) == {table: 0 for table in COUNTED_TABLES}
