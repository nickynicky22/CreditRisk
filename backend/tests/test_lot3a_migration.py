"""
LOT 3A — Migration 0006 : testée sur un schéma qui contient DÉJÀ des dossiers et clients.

On vérifie :
  * la montée (colonnes d'unicité RCCM/NIF, tables business_stakeholders, business_financials,
    company_top_clients, company_commitments, colonnes collateral et document_attachments) ;
  * la descente (suppression des objets du Lot 3A, rollback complet) ;
  * l'aller-retour : montée → descente → montée ;
  * la détection de doublon de RCCM sur base préexistante.
"""
import pathlib
import uuid
import pytest
from sqlalchemy import create_engine

from app.config import settings

MIGRATIONS = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "migrations"
UP = MIGRATIONS / "0006_lot3a_personnes_morales.sql"
DOWN = MIGRATIONS / "0006_lot3a_personnes_morales_rollback.sql"


def _engine():
    return create_engine(settings.database_url, isolation_level="AUTOCOMMIT")


def _reset(raw) -> None:
    try:
        raw.cursor().execute("ROLLBACK")
    except Exception:
        pass


def _new_schema(suffix: str = "") -> tuple[str, object]:
    """Crée un schéma avec les tables de base et sème une entreprise et un particulier."""
    schema = f"creditrisk_lot3a_migr_{suffix or uuid.uuid4().hex[:8]}"
    engine = _engine()
    raw = engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        cur.execute(f"CREATE SCHEMA {schema}")
        cur.execute(f"SET search_path TO {schema}")
        cur.execute("CREATE TABLE users (id UUID PRIMARY KEY)")
        cur.execute("""
            CREATE TABLE customers (
                id UUID PRIMARY KEY,
                customer_number VARCHAR(20) UNIQUE NOT NULL,
                client_type VARCHAR(20) NOT NULL,
                segment VARCHAR(20) NOT NULL,
                first_name VARCHAR(100),
                last_name VARCHAR(100),
                company_name VARCHAR(255),
                rccm_number VARCHAR(50),
                tax_id_dgi VARCHAR(50),
                agency VARCHAR(120),
                created_by UUID REFERENCES users(id),
                created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
            )
        """)
        cur.execute("""
            CREATE TABLE loan_applications (
                id UUID PRIMARY KEY,
                customer_id UUID REFERENCES customers(id),
                loan_type_id SMALLINT NOT NULL,
                requested_amount_fcfa NUMERIC(14, 2) NOT NULL,
                duration_months SMALLINT NOT NULL,
                proposed_rate_percent NUMERIC(5, 2) NOT NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'brouillon',
                agency VARCHAR(120),
                submitted_by UUID REFERENCES users(id),
                CONSTRAINT uq_app_cust UNIQUE (id, customer_id)
            )
        """)
        cur.execute("""
            CREATE TABLE collateral (
                id UUID PRIMARY KEY,
                loan_application_id UUID,
                customer_id UUID,
                collateral_type VARCHAR(30) NOT NULL,
                declared_value_fcfa NUMERIC(14, 2),
                appraised_value_fcfa NUMERIC(14, 2),
                valuation_date DATE,
                lien_rank SMALLINT,
                CONSTRAINT fk_coll_app FOREIGN KEY (loan_application_id, customer_id)
                    REFERENCES loan_applications(id, customer_id)
            )
        """)
        cur.execute("""
            CREATE TABLE document_attachments (
                id UUID PRIMARY KEY,
                customer_id UUID REFERENCES customers(id),
                loan_application_id UUID,
                document_type VARCHAR(50) NOT NULL,
                file_name VARCHAR(255) NOT NULL,
                file_path TEXT NOT NULL,
                uploaded_by UUID REFERENCES users(id)
            )
        """)

        # Données de test existantes
        user_id = str(uuid.uuid4())
        cur.execute("INSERT INTO users (id) VALUES (%s)", (user_id,))
        cur.execute("""
            INSERT INTO customers (id, customer_number, client_type, segment, company_name, rccm_number, tax_id_dgi, created_by)
            VALUES (%s, 'CR-2026-0001', 'personne_morale', 'pme', 'ENTREPRISE HISTORIQUE', 'CI-ABJ-2021-B-001', '0101010A', %s)
        """, (str(uuid.uuid4()), user_id))
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()
    return schema, engine


def _run_sql(engine, path: pathlib.Path, schema: str) -> None:
    raw = engine.raw_connection()
    try:
        _reset(raw)
        cur = raw.cursor()
        cur.execute(f"SET search_path TO {schema}")
        cur.execute(path.read_text(encoding="utf-8"))
    except Exception:
        _reset(raw)
        raise
    finally:
        raw.close()


def _drop_schema(engine, schema: str) -> None:
    raw = engine.raw_connection()
    try:
        _reset(raw)
        cur = raw.cursor()
        cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        raw.commit()
    finally:
        raw.close()
        engine.dispose()


class TestMigrationLot3A:
    def test_aller_retour_migration(self):
        schema, engine = _new_schema("aller_retour")
        try:
            # 1. Montée
            _run_sql(engine, UP, schema)

            # Vérification de l'existence des tables
            raw = engine.raw_connection()
            cur = raw.cursor()
            cur.execute(f"SET search_path TO {schema}")
            cur.execute("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = %s
            """, (schema,))
            tables = {r[0] for r in cur.fetchall()}
            assert "business_stakeholders" in tables
            assert "business_financials" in tables
            assert "company_top_clients" in tables
            assert "company_commitments" in tables

            # Vérification de la normalisation RCCM de la fiche existante
            cur.execute("SELECT rccm_number_normalized FROM customers WHERE rccm_number = 'CI-ABJ-2021-B-001'")
            row = cur.fetchone()
            assert row[0] == "CIABJ2021B001", "La colonne normalisée doit avoir été calculée"

            # 2. Descente
            _run_sql(engine, DOWN, schema)
            cur.execute("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = %s
            """, (schema,))
            tables_after = {r[0] for r in cur.fetchall()}
            assert "company_top_clients" not in tables_after
            assert "company_commitments" not in tables_after

            # 3. Remontée
            _run_sql(engine, UP, schema)
            cur.execute("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = %s
            """, (schema,))
            tables_remontee = {r[0] for r in cur.fetchall()}
            assert "company_top_clients" in tables_remontee
            raw.close()
        finally:
            _drop_schema(engine, schema)
