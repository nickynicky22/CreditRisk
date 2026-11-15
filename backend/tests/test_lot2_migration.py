"""
LOT 2 — Migration 0002 : testée sur un schéma qui contient DÉJÀ des dossiers.

Le schéma de travail est construit explicitement à l'état « après 0001, avant
0002 » : vocabulaire de statut précédent, colonnes de frais de 0001 déjà là,
aucune colonne ni table de 0002. Il est peuplé de trois dossiers existants.

Cette construction est volontaire : elle ne dépend plus de l'état de la base de
développement. Appliquer 0002 à `public` ne doit pas faire échouer ces tests.

On vérifie :
  * la montée (colonnes, traduction des statuts, garde-fous, unicité) ;
  * la descente (retour au vocabulaire précédent, suppression des seuls objets
    de 0002, données préservées) ;
  * l'aller-retour montée → descente → montée ;
  * le refus d'un doublon d'identité, sans modification partielle.
"""
import pathlib
import uuid

import pytest
from sqlalchemy import create_engine

from app.config import settings

MIGRATIONS = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "migrations"
UP = MIGRATIONS / "0002_lot2_teg_identite_etats.sql"
DOWN = MIGRATIONS / "0002_lot2_teg_identite_etats_rollback.sql"

OLD_STATUSES = (
    "submitted", "kyc_pending", "fraud_review", "bic_review", "under_review",
    "approved", "approved_with_conditions", "manual_review", "declined",
    "fraud_hold", "compliance_hold", "kyc_incomplete", "cancelled",
)


def _engine():
    return create_engine(settings.database_url, isolation_level="AUTOCOMMIT")


def _new_schema(suffix: str = "") -> tuple[str, object]:
    """Crée un schéma pré-0002 et y sème trois dossiers existants."""
    schema = f"creditrisk_lot2_migr_{suffix or uuid.uuid4().hex[:8]}"
    engine = _engine()
    raw = engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        cur.execute(f"CREATE SCHEMA {schema}")
        cur.execute(f"SET search_path TO {schema}")
        cur.execute("CREATE TABLE users (id UUID PRIMARY KEY)")
        cur.execute(
            f"""
            CREATE TABLE loan_applications (
                id UUID PRIMARY KEY,
                customer_id UUID NOT NULL,
                loan_type_id SMALLINT NOT NULL,
                requested_amount_fcfa NUMERIC(14, 2) NOT NULL,
                duration_months SMALLINT NOT NULL,
                proposed_rate_percent NUMERIC(5, 2) NOT NULL,
                proposed_taeg_percent NUMERIC(5, 2),
                fees_fcfa NUMERIC(14, 2) NOT NULL DEFAULT 0,
                insurance_fcfa NUMERIC(14, 2) NOT NULL DEFAULT 0,
                loan_purpose VARCHAR(40) NOT NULL,
                submitted_by UUID NOT NULL,
                status VARCHAR(30) NOT NULL,
                CONSTRAINT loan_applications_status_check CHECK (status IN
                    ({", ".join(f"'{s}'" for s in OLD_STATUSES)}))
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE customer_identification (
                id UUID PRIMARY KEY,
                customer_id UUID NOT NULL,
                document_type VARCHAR(30) NOT NULL,
                document_number VARCHAR(80) NOT NULL
            )
            """
        )
        for status in ("approved", "approved", "declined"):
            cur.execute(
                "INSERT INTO loan_applications (id, customer_id, loan_type_id, requested_amount_fcfa, "
                "duration_months, proposed_rate_percent, loan_purpose, submitted_by, status) "
                "VALUES (%s, %s, 1, 2000000, 24, 12, 'consommation_courante', %s, %s)",
                (str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4()), status),
            )
        raw.commit()
    except Exception:
        raw.rollback()
        raise
    finally:
        raw.close()
    return schema, engine


def _reset(raw) -> None:
    """Termine une éventuelle transaction explicite.

    Le moteur est en AUTOCOMMIT ; un script de migration ouvre lui-même BEGIN.
    Si l'une de ses instructions échoue, la connexion reste en transaction
    annulée et ``raw.rollback()`` (no-op en autocommit) ne la libère pas. Un
    ROLLBACK SQL explicite, si.
    """
    try:
        raw.cursor().execute("ROLLBACK")
    except Exception:
        pass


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


def _run_sql(engine, path: pathlib.Path, schema: str) -> None:
    """Exécute un script transactionnel dans le schéma isolé."""
    raw = engine.raw_connection()
    try:
        _reset(raw)
        cur = raw.cursor()
        cur.execute(f"SET search_path TO {schema}")
        cur.execute(path.read_text(encoding="utf-8"))
    except Exception:
        # La migration a ouvert une transaction (BEGIN) : sans ROLLBACK SQL, la
        # connexion rendue au pool resterait bloquée (raw.rollback() est un no-op
        # en AUTOCOMMIT).
        _reset(raw)
        raise
    finally:
        raw.close()


def _query(engine, schema: str, sql: str, params=None):
    raw = engine.raw_connection()
    try:
        _reset(raw)
        cur = raw.cursor()
        cur.execute(f"SET search_path TO {schema}")
        cur.execute(sql, params)
        return cur.fetchall()
    finally:
        raw.close()


def _columns(engine, schema: str, table: str) -> set[str]:
    return {row[0] for row in _query(
        engine, schema,
        "SELECT column_name FROM information_schema.columns WHERE table_schema = %s AND table_name = %s",
        (schema, table),
    )}


def _statuses(engine, schema: str) -> dict[str, int]:
    return {
        row[0]: row[1]
        for row in _query(engine, schema, "SELECT status, count(*) FROM loan_applications GROUP BY status")
    }


class TestMigrationAllerRetour:
    def test_montee_sur_des_dossiers_existants(self):
        schema, engine = _new_schema("up")
        try:
            before = _columns(engine, schema, "loan_applications")
            # Point de départ : 0001 est appliquée, 0002 ne l'est pas.
            assert {"fees_fcfa", "insurance_fcfa", "proposed_taeg_percent"} <= before
            assert "commission_fcfa" not in before and "other_fees_fcfa" not in before

            _run_sql(engine, UP, schema)

            after = _columns(engine, schema, "loan_applications")
            for colonne in ("fees_fcfa", "insurance_fcfa", "commission_fcfa",
                            "other_fees_fcfa", "proposed_taeg_percent"):
                assert colonne in after, f"Colonne {colonne} absente après migration"

            # Les trois dossiers existants sont traduits, aucun n'est perdu.
            assert _statuses(engine, schema) == {"approuve": 2, "refuse": 1}
            assert _query(engine, schema, "SELECT count(*), sum(requested_amount_fcfa) FROM loan_applications")[0] == (3, 6000000)

            tables = {row[0] for row in _query(
                engine, schema,
                "SELECT table_name FROM information_schema.tables WHERE table_schema = %s", (schema,),
            )}
            assert "application_status_transitions" in tables

            triggers = {row[0] for row in _query(
                engine, schema,
                "SELECT trigger_name FROM information_schema.triggers WHERE event_object_schema = %s", (schema,),
            )}
            assert "trg_application_status_guard" in triggers

            indexes = {row[0] for row in _query(
                engine, schema,
                "SELECT indexname FROM pg_indexes WHERE schemaname = %s", (schema,),
            )}
            assert "uq_identification_document" in indexes
        finally:
            _drop_schema(engine, schema)

    def test_descente_restaure_l_etat_et_conserve_les_donnees(self):
        schema, engine = _new_schema("down")
        try:
            _run_sql(engine, UP, schema)
            _run_sql(engine, DOWN, schema)

            after = _columns(engine, schema, "loan_applications")
            for colonne in ("commission_fcfa", "other_fees_fcfa"):
                assert colonne not in after, f"Colonne {colonne} non supprimée par la descente"
            # fees / insurance / taeg appartiennent à 0001 : la descente de 0002
            # ne doit pas les retirer.
            assert {"fees_fcfa", "insurance_fcfa", "proposed_taeg_percent"} <= after

            assert _statuses(engine, schema) == {"approved": 2, "declined": 1}

            tables = {row[0] for row in _query(
                engine, schema,
                "SELECT table_name FROM information_schema.tables WHERE table_schema = %s", (schema,),
            )}
            assert "application_status_transitions" not in tables

            triggers = {row[0] for row in _query(
                engine, schema,
                "SELECT trigger_name FROM information_schema.triggers WHERE event_object_schema = %s", (schema,),
            )}
            assert "trg_application_status_guard" not in triggers

            assert _query(engine, schema, "SELECT count(*), sum(requested_amount_fcfa) FROM loan_applications")[0] == (3, 6000000)
        finally:
            _drop_schema(engine, schema)

    def test_aller_retour_puis_nouvelle_montee(self):
        schema, engine = _new_schema("roundtrip")
        try:
            _run_sql(engine, UP, schema)
            _run_sql(engine, DOWN, schema)
            _run_sql(engine, UP, schema)

            assert _statuses(engine, schema) == {"approuve": 2, "refuse": 1}
            assert "commission_fcfa" in _columns(engine, schema, "loan_applications")
            triggers = {row[0] for row in _query(
                engine, schema,
                "SELECT trigger_name FROM information_schema.triggers WHERE event_object_schema = %s", (schema,),
            )}
            assert "trg_application_status_guard" in triggers
        finally:
            _drop_schema(engine, schema)


class TestMigrationRefusDesDoublons:
    def test_doublon_de_piece_bloque_la_migration_avant_toute_modification(self):
        schema, engine = _new_schema("dup")
        try:
            raw = engine.raw_connection()
            try:
                cur = raw.cursor()
                cur.execute(f"SET search_path TO {schema}")
                same = str(uuid.uuid4())
                for _ in range(2):
                    cur.execute(
                        "INSERT INTO customer_identification (id, customer_id, document_type, document_number) "
                        "VALUES (%s, %s, 'cni', 'CI-ABJ-2010-123456')",
                        (str(uuid.uuid4()), same),
                    )
                raw.commit()
            finally:
                raw.close()

            with pytest.raises(Exception) as exc:
                _run_sql(engine, UP, schema)
            assert "doublon" in str(exc.value).lower()

            # Transactionnel : l'échec ne doit laisser aucune modification partielle.
            columns = _columns(engine, schema, "loan_applications")
            assert "commission_fcfa" not in columns, (
                "La migration a laissé une modification partielle malgré l'échec"
            )
            assert _statuses(engine, schema) == {"approved": 2, "declined": 1}
            assert "application_status_transitions" not in {
                row[0] for row in _query(
                    engine, schema,
                    "SELECT table_name FROM information_schema.tables WHERE table_schema = %s", (schema,),
                )
            }
        finally:
            _drop_schema(engine, schema)
