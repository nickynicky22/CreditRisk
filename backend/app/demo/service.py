"""Cycle de vie des sessions de démonstration.

Chaque session de démonstration possède son propre schéma PostgreSQL
(``creditrisk_demo_<32 hex>``). Toutes les requêtes de la session utilisent une
connexion dont le ``search_path`` ne contient QUE ce schéma : aucune requête de
démo ne peut donc lire ou modifier les tables réelles du schéma ``public``.

La session est identifiée par un jeton aléatoire opaque, stocké dans un cookie
HttpOnly et vérifié côté serveur (empreinte SHA-256 dans une table de registre
dédiée). Un paramètre d'URL n'est jamais accepté comme preuve d'autorisation.
"""
from __future__ import annotations

import hashlib
import logging
import re
import secrets
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request, Response, status
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import NullPool

from app.config import settings
from app.database import engine

logger = logging.getLogger("creditrisk.demo")

DEMO_USER_ID = uuid.UUID("00000000-0000-4000-8000-00000000d3a0")
DEMO_USER_EMAIL = "visiteur.demo@demo.invalid"
DEMO_USER_NAME = "Visiteur démo"
DEMO_USER_AGENCY = "Agence Démo Plateau"
DEMO_USER_ROLE = "analyst"

DEMO_DISABLED_DETAIL = "Le mode démonstration est désactivé."

# Deux modes de démonstration, tous deux isolés dans leur propre schéma :
#   * ``account`` : accès rapide avec le compte de démonstration dédié ;
#   * ``guest``   : mode démo libre, sans authentification classique.
DEMO_MODE_ACCOUNT = "account"
DEMO_MODE_GUEST = "guest"
DEMO_MODES = (DEMO_MODE_ACCOUNT, DEMO_MODE_GUEST)
DEMO_EXPIRED_DETAIL = (
    "Session de démonstration expirée. Relancez la démonstration pour continuer."
)

# Tables de référence recopiées depuis le schéma public. Liste fermée : aucune
# table nominative, aucun compte, aucune session réelle n'est copiée.
_REFERENCE_TABLES = (
    "rule_versions",
    "decision_rules",
    "loan_types",
    "credit_rating_scale",
    "regulatory_usury_rates",
    "sector_risk_reference",
    "geographic_risk_reference",
    "regulatory_capital_ratios",
    "macroeconomic_indicators",
    "delegation_rules",
)
_SERIAL_REFERENCE_TABLES = (
    "decision_rules",
    "loan_types",
    "credit_rating_scale",
    "regulatory_usury_rates",
    "sector_risk_reference",
    "geographic_risk_reference",
    "regulatory_capital_ratios",
    "macroeconomic_indicators",
)


@dataclass(frozen=True)
class DemoSession:
    id: uuid.UUID
    schema_name: str
    created_at: datetime
    expires_at: datetime
    absolute_expires_at: datetime
    mode: str = DEMO_MODE_GUEST


_registry_ready = False
_registry_lock = threading.Lock()
_engines_lock = threading.Lock()
_demo_engines: dict = {}
_rate_lock = threading.Lock()
_rate_events: dict[str, deque] = {}


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _registry_schema() -> str:
    name = (getattr(settings, "demo_registry_schema", "creditrisk_demo") or "").strip()
    if not re.fullmatch(r"[a-z_][a-z0-9_]{1,60}", name):
        raise RuntimeError("DEMO_REGISTRY_SCHEMA invalide.")
    return name


def _validate_schema_name(schema: str) -> str:
    prefix = getattr(settings, "demo_schema_prefix", "creditrisk_demo_") or ""
    if not prefix or not re.fullmatch(re.escape(prefix) + r"[0-9a-f]{32}", schema or ""):
        raise ValueError("Nom de schéma de démonstration invalide.")
    return schema


def _inactivity_minutes() -> int:
    return max(1, int(getattr(settings, "demo_session_inactivity_minutes", 30) or 30))


def _absolute_minutes() -> int:
    absolute = int(getattr(settings, "demo_session_absolute_minutes", 120) or 120)
    return max(_inactivity_minutes(), min(absolute, 24 * 60))


def _token_hash(token: str) -> str:
    return hashlib.sha256((token or "").encode("utf-8")).hexdigest()


def _client_ip(request: Request) -> str:
    return request.client.host if request.client and request.client.host else "unknown"


def _client_ip_hash(request: Request) -> str:
    raw = f"{_client_ip(request)}|{settings.jwt_secret_key}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


# ---------------------------------------------------------------------------
# Registre des sessions de démonstration
# ---------------------------------------------------------------------------

def _registry_statements() -> list[str]:
    schema = _registry_schema()
    return [
        f'CREATE SCHEMA IF NOT EXISTS "{schema}"',
        f"""
        CREATE TABLE IF NOT EXISTS "{schema}".demo_sessions (
            id UUID PRIMARY KEY,
            token_hash VARCHAR(64) NOT NULL UNIQUE,
            schema_name VARCHAR(80) NOT NULL UNIQUE,
            created_at TIMESTAMPTZ NOT NULL,
            last_seen_at TIMESTAMPTZ NOT NULL,
            expires_at TIMESTAMPTZ NOT NULL,
            absolute_expires_at TIMESTAMPTZ NOT NULL,
            revoked_at TIMESTAMPTZ NULL,
            revoke_reason VARCHAR(120) NULL,
            ip_hash VARCHAR(64) NULL,
            mode VARCHAR(16) NOT NULL DEFAULT 'guest'
        )
        """,
        # Registre déjà créé avant l'ajout des deux modes.
        f'ALTER TABLE "{schema}".demo_sessions '
        "ADD COLUMN IF NOT EXISTS mode VARCHAR(16) NOT NULL DEFAULT 'guest'",
        f'CREATE INDEX IF NOT EXISTS ix_demo_sessions_expires_at '
        f'ON "{schema}".demo_sessions (expires_at)',
        f'CREATE INDEX IF NOT EXISTS ix_demo_sessions_active '
        f'ON "{schema}".demo_sessions (revoked_at, expires_at)',
    ]


def ensure_registry() -> None:
    """Crée (une seule fois) le schéma et la table de registre des démos."""
    global _registry_ready
    if _registry_ready:
        return
    with _registry_lock:
        if _registry_ready:
            return
        with engine.begin() as conn:
            for statement in _registry_statements():
                conn.exec_driver_sql(statement)
        _registry_ready = True


# ---------------------------------------------------------------------------
# Provisionnement d'un schéma de démonstration
# ---------------------------------------------------------------------------

def _build_demo_engine(schema: str):
    _validate_schema_name(schema)
    # search_path = schéma de démo UNIQUEMENT : jamais de repli silencieux sur public.
    return create_engine(
        settings.database_url,
        poolclass=NullPool,
        connect_args={
            "options": f"-csearch_path={schema}",
            "connect_timeout": 5,
        },
    )


def _get_demo_engine(schema: str):
    _validate_schema_name(schema)
    with _engines_lock:
        demo_engine = _demo_engines.get(schema)
        if demo_engine is None:
            demo_engine = _build_demo_engine(schema)
            _demo_engines[schema] = demo_engine
        return demo_engine


def open_demo_db(schema: str):
    """Ouvre une session SQLAlchemy liée au schéma de démonstration demandé."""
    factory = sessionmaker(
        bind=_get_demo_engine(schema), autocommit=False, autoflush=False
    )
    return factory()


def _drop_schema(schema: str) -> None:
    try:
        _validate_schema_name(schema)
    except ValueError:
        logger.error("demo_schema_drop_refused")
        return
    with _engines_lock:
        demo_engine = _demo_engines.pop(schema, None)
    if demo_engine is not None:
        demo_engine.dispose()
    try:
        with engine.begin() as conn:
            conn.execute(text("SET LOCAL lock_timeout = '5s'"))
            conn.exec_driver_sql(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE')
    except Exception as exc:  # pragma: no cover - dépend du moteur PostgreSQL
        logger.warning("demo_schema_drop_failed error_type=%s", type(exc).__name__)


_DEMO_TRIGGER_DDL = """
CREATE OR REPLACE FUNCTION prevent_audit_log_modification() RETURNS trigger AS $$
BEGIN
    RAISE EXCEPTION 'audit_logs est append-only : % interdit', TG_OP;
END;
$$ LANGUAGE plpgsql
"""

_SET_UPDATED_AT_DDL = """
CREATE OR REPLACE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql
"""

_AUDIT_IMMUTABLE_TRIGGER_DDL = """
CREATE TRIGGER trg_audit_logs_immutable
    BEFORE DELETE OR UPDATE ON audit_logs
    FOR EACH ROW EXECUTE FUNCTION prevent_audit_log_modification()
"""

_UPDATED_AT_TABLES = (
    ("accounts", "trg_accounts_updated_at"),
    ("customers", "trg_customers_updated_at"),
    ("customer_employment", "trg_employment_updated_at"),
    ("customer_expenses", "trg_expenses_updated_at"),
    ("customer_household", "trg_household_updated_at"),
    ("customer_income", "trg_income_updated_at"),
    ("loans", "trg_loans_updated_at"),
    ("users", "trg_users_updated_at"),
    ("loan_applications", "trg_applications_updated_at"),
)


def _install_demo_guards(demo_engine) -> None:
    """Installe les garde-fous PostgreSQL dans le schéma de démonstration."""
    from app.services.integrity import ensure_integrity_guards

    # Déclencheur de statut + fonction, créés dans le schéma de démo.
    ensure_integrity_guards(demo_engine)
    raw = demo_engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.execute(_DEMO_TRIGGER_DDL)
        cur.execute(_SET_UPDATED_AT_DDL)
        cur.execute(_AUDIT_IMMUTABLE_TRIGGER_DDL)
        for table, trigger in _UPDATED_AT_TABLES:
            cur.execute(
                f"CREATE TRIGGER {trigger} BEFORE UPDATE ON {table} "
                "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
            )
        cur.execute("CREATE SEQUENCE IF NOT EXISTS audit_logs_chain_seq")
        raw.commit()
    finally:
        raw.close()


def _copy_reference_tables(schema: str) -> None:
    """Copie les seules tables de référence (règles, types de prêt, barèmes)."""
    with engine.begin() as conn:
        for table in _REFERENCE_TABLES:
            exists = conn.execute(
                text(
                    "SELECT 1 FROM information_schema.tables "
                    "WHERE table_schema = 'public' AND table_name = :table"
                ),
                {"table": table},
            ).first()
            if not exists:
                continue
            demo_columns = [
                row[0]
                for row in conn.execute(
                    text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = :schema AND table_name = :table "
                        "ORDER BY ordinal_position"
                    ),
                    {"schema": schema, "table": table},
                ).all()
            ]
            public_columns = {
                row[0]
                for row in conn.execute(
                    text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = 'public' AND table_name = :table"
                    ),
                    {"table": table},
                ).all()
            }
            columns = [column for column in demo_columns if column in public_columns]
            if not columns:
                continue
            column_sql = ", ".join(f'"{column}"' for column in columns)
            conn.exec_driver_sql(
                f'INSERT INTO "{schema}"."{table}" ({column_sql}) '
                f'SELECT {column_sql} FROM public."{table}"'
            )
        for table in _SERIAL_REFERENCE_TABLES:
            exists = conn.execute(
                text(
                    "SELECT 1 FROM information_schema.tables "
                    "WHERE table_schema = :schema AND table_name = :table"
                ),
                {"schema": schema, "table": table},
            ).first()
            if exists:
                conn.exec_driver_sql(
                    f"""SELECT setval(
                        pg_get_serial_sequence('"{schema}"."{table}"', 'id'),
                        COALESCE((SELECT MAX(id) FROM "{schema}"."{table}"), 1),
                        (SELECT MAX(id) FROM "{schema}"."{table}") IS NOT NULL
                    )"""
                )


def _provision_schema(schema: str) -> None:
    _validate_schema_name(schema)
    with engine.begin() as conn:
        conn.exec_driver_sql(f'CREATE SCHEMA "{schema}"')
    demo_engine = _build_demo_engine(schema)
    try:
        # Import tardif : enregistre toutes les tables ORM dans Base.metadata.
        import app.models  # noqa: F401
        from app.database import Base
        from app.demo.seed import seed_demo_data

        Base.metadata.create_all(bind=demo_engine)
        _install_demo_guards(demo_engine)
        _copy_reference_tables(schema)
        seed_demo_data(demo_engine)
    finally:
        demo_engine.dispose()


# ---------------------------------------------------------------------------
# Limitation de débit et quotas
# ---------------------------------------------------------------------------

def _check_rate_limit(ip_hash: str) -> None:
    limit = max(1, int(getattr(settings, "demo_rate_limit_per_minute", 10) or 10))
    now = time.monotonic()
    with _rate_lock:
        queue = _rate_events.setdefault(ip_hash, deque())
        while queue and queue[0] <= now - 60:
            queue.popleft()
        if len(queue) >= limit:
            retry_after = max(1, int(60 - (now - queue[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Trop de demandes de démonstration. Réessayez dans un instant.",
                headers={"Retry-After": str(retry_after)},
            )


def _record_creation(ip_hash: str) -> None:
    with _rate_lock:
        _rate_events.setdefault(ip_hash, deque()).append(time.monotonic())


def _count_active(conn, now: datetime, ip_hash: str | None = None) -> int:
    schema = _registry_schema()
    sql = (
        f'SELECT count(*) FROM "{schema}".demo_sessions '
        "WHERE revoked_at IS NULL AND expires_at > :now AND absolute_expires_at > :now"
    )
    params: dict = {"now": now}
    if ip_hash is not None:
        sql += " AND ip_hash = :ip_hash"
        params["ip_hash"] = ip_hash
    return int(conn.execute(text(sql), params).scalar() or 0)


def purge_expired_demo_sessions() -> int:
    """Révoque les sessions expirées et supprime leurs schémas."""
    if not settings.demo_mode_enabled:
        return 0
    ensure_registry()
    schema = _registry_schema()
    now = _now()
    with engine.begin() as conn:
        expired = conn.execute(
            text(
                f'UPDATE "{schema}".demo_sessions '
                "SET revoked_at = :now, revoke_reason = 'expiration' "
                "WHERE revoked_at IS NULL "
                "AND (expires_at <= :now OR absolute_expires_at <= :now) "
                "RETURNING schema_name"
            ),
            {"now": now},
        ).scalars().all()
    for schema_name in expired:
        _drop_schema(schema_name)
    if expired:
        logger.info("demo_sessions_purged count=%s", len(expired))
    return len(expired)


# ---------------------------------------------------------------------------
# Opérations de session
# ---------------------------------------------------------------------------

def create_demo_session(request: Request, mode: str = DEMO_MODE_GUEST) -> tuple[DemoSession, str]:
    if mode not in DEMO_MODES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Mode de démonstration inconnu (attendu : account ou guest).",
        )
    if not settings.demo_mode_enabled:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=DEMO_DISABLED_DETAIL)
    ensure_registry()
    now = _now()
    ip_hash = _client_ip_hash(request)
    _check_rate_limit(ip_hash)
    purge_expired_demo_sessions()

    registry = _registry_schema()
    max_per_ip = max(1, int(getattr(settings, "demo_max_sessions_per_ip", 3) or 3))
    max_active = max(1, int(getattr(settings, "demo_max_active_sessions", 20) or 20))
    with engine.begin() as conn:
        if _count_active(conn, now, ip_hash) >= max_per_ip:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    "Trop de sessions de démonstration actives pour ce visiteur. "
                    "Quittez une démonstration existante puis réessayez."
                ),
            )
        if _count_active(conn, now) >= max_active:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=(
                    "Le nombre maximal de démonstrations simultanées est atteint. "
                    "Réessayez dans quelques minutes."
                ),
            )

    # Un nouveau clic sur « Essayer la démo » remplace la session précédente.
    existing_token = request.cookies.get(settings.demo_session_cookie_name)
    if existing_token:
        _revoke_by_token(existing_token, reason="remplacement")

    prefix = getattr(settings, "demo_schema_prefix", "creditrisk_demo_") or "creditrisk_demo_"
    schema_name = f"{prefix}{uuid.uuid4().hex}"
    _validate_schema_name(schema_name)
    session_id = uuid.uuid4()
    token = secrets.token_urlsafe(32)
    try:
        _provision_schema(schema_name)
    except Exception:
        logger.exception("demo_schema_provision_failed")
        _drop_schema(schema_name)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Impossible d'initialiser la démonstration pour le moment. Réessayez plus tard.",
        )

    absolute_expires_at = now + timedelta(minutes=_absolute_minutes())
    expires_at = min(now + timedelta(minutes=_inactivity_minutes()), absolute_expires_at)
    return _insert_demo_session(
        registry=registry,
        session_id=session_id,
        token=token,
        schema_name=schema_name,
        now=now,
        expires_at=expires_at,
        absolute_expires_at=absolute_expires_at,
        ip_hash=ip_hash,
        mode=mode,
    )


def _insert_demo_session(
    *,
    registry: str,
    session_id: uuid.UUID,
    token: str,
    schema_name: str,
    now: datetime,
    expires_at: datetime,
    absolute_expires_at: datetime,
    ip_hash: str,
    mode: str = DEMO_MODE_GUEST,
) -> tuple[DemoSession, str]:
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    f'INSERT INTO "{registry}".demo_sessions '
                    "(id, token_hash, schema_name, created_at, last_seen_at, expires_at, "
                    "absolute_expires_at, ip_hash, mode) "
                    "VALUES (:id, :token_hash, :schema_name, :created_at, :last_seen_at, "
                    ":expires_at, :absolute_expires_at, :ip_hash, :mode)"
                ),
                {
                    "id": session_id,
                    "token_hash": _token_hash(token),
                    "schema_name": schema_name,
                    "created_at": now,
                    "last_seen_at": now,
                    "expires_at": expires_at,
                    "absolute_expires_at": absolute_expires_at,
                    "ip_hash": ip_hash,
                    "mode": mode,
                },
            )
    except Exception:
        logger.exception("demo_session_registry_insert_failed")
        _drop_schema(schema_name)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Impossible d'initialiser la démonstration pour le moment. Réessayez plus tard.",
        )
    _record_creation(ip_hash)
    logger.info("demo_session_created session_id=%s", session_id)
    return (
        DemoSession(
            id=session_id,
            schema_name=schema_name,
            created_at=now,
            expires_at=expires_at,
            absolute_expires_at=absolute_expires_at,
            mode=mode,
        ),
        token,
    )


def resolve_demo_session(token: str | None) -> DemoSession | None:
    """Valide un jeton de démonstration et prolonge sa session si elle est active."""
    if not token or not settings.demo_mode_enabled:
        return None
    ensure_registry()
    registry = _registry_schema()
    token_hash = _token_hash(token)
    now = _now()
    expired_schema: str | None = None
    result: DemoSession | None = None
    with engine.begin() as conn:
        row = conn.execute(
            text(
                f'SELECT id, schema_name, created_at, expires_at, absolute_expires_at, revoked_at, mode '
                f'FROM "{registry}".demo_sessions WHERE token_hash = :token_hash FOR UPDATE'
            ),
            {"token_hash": token_hash},
        ).mappings().first()
        if row is None or row["revoked_at"] is not None:
            return None
        expires_at = _as_utc(row["expires_at"])
        absolute_expires_at = _as_utc(row["absolute_expires_at"])
        if expires_at <= now or absolute_expires_at <= now:
            conn.execute(
                text(
                    f'UPDATE "{registry}".demo_sessions '
                    "SET revoked_at = :now, revoke_reason = 'expiration' WHERE id = :id"
                ),
                {"now": now, "id": row["id"]},
            )
            expired_schema = row["schema_name"]
        else:
            new_expires_at = min(now + timedelta(minutes=_inactivity_minutes()), absolute_expires_at)
            conn.execute(
                text(
                    f'UPDATE "{registry}".demo_sessions '
                    "SET last_seen_at = :now, expires_at = :expires_at WHERE id = :id"
                ),
                {"now": now, "expires_at": new_expires_at, "id": row["id"]},
            )
            result = DemoSession(
                id=row["id"],
                schema_name=row["schema_name"],
                created_at=_as_utc(row["created_at"]),
                expires_at=new_expires_at,
                absolute_expires_at=absolute_expires_at,
                mode=row.get("mode") or DEMO_MODE_GUEST,
            )
    if expired_schema is not None:
        _drop_schema(expired_schema)
        return None
    return result


def _revoke_by_token(token: str, reason: str = "deconnexion") -> None:
    ensure_registry()
    registry = _registry_schema()
    schema_name = None
    with engine.begin() as conn:
        row = conn.execute(
            text(
                f'UPDATE "{registry}".demo_sessions '
                "SET revoked_at = COALESCE(revoked_at, :now), "
                "revoke_reason = COALESCE(revoke_reason, :reason) "
                "WHERE token_hash = :token_hash RETURNING schema_name"
            ),
            {"now": _now(), "reason": reason[:120], "token_hash": _token_hash(token)},
        ).first()
        if row is not None:
            schema_name = row[0]
    if schema_name:
        _drop_schema(schema_name)


def revoke_demo_session(session: DemoSession | None, reason: str = "deconnexion") -> None:
    if session is None:
        return
    registry = _registry_schema()
    with engine.begin() as conn:
        conn.execute(
            text(
                f'UPDATE "{registry}".demo_sessions '
                "SET revoked_at = COALESCE(revoked_at, :now), "
                "revoke_reason = COALESCE(revoke_reason, :reason) WHERE id = :id"
            ),
            {"now": _now(), "reason": reason[:120], "id": session.id},
        )
    _drop_schema(session.schema_name)
    logger.info("demo_session_revoked session_id=%s", session.id)


def reset_demo_session(session: DemoSession) -> DemoSession:
    """Reconstruit le schéma de la session avec les données fictives d'origine."""
    registry = _registry_schema()
    now = _now()
    with engine.begin() as conn:
        row = conn.execute(
            text(
                f'SELECT id, schema_name, created_at, absolute_expires_at, mode '
                f'FROM "{registry}".demo_sessions '
                "WHERE id = :id AND revoked_at IS NULL FOR UPDATE"
            ),
            {"id": session.id},
        ).mappings().first()
    if row is None or row["schema_name"] != session.schema_name:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=DEMO_EXPIRED_DETAIL)
    absolute_expires_at = _as_utc(row["absolute_expires_at"])
    if absolute_expires_at <= now:
        revoke_demo_session(session, reason="expiration")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=DEMO_EXPIRED_DETAIL)

    _drop_schema(session.schema_name)
    try:
        _provision_schema(session.schema_name)
    except Exception:
        logger.exception("demo_reset_failed session_id=%s", session.id)
        revoke_demo_session(session, reason="echec_reinitialisation")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "La réinitialisation de la démonstration a échoué. "
                "Quittez la démonstration puis relancez-la."
            ),
        )
    expires_at = min(now + timedelta(minutes=_inactivity_minutes()), absolute_expires_at)
    with engine.begin() as conn:
        conn.execute(
            text(
                f'UPDATE "{registry}".demo_sessions '
                "SET last_seen_at = :now, expires_at = :expires_at WHERE id = :id"
            ),
            {"now": now, "expires_at": expires_at, "id": session.id},
        )
    logger.info("demo_session_reset session_id=%s", session.id)
    return DemoSession(
        id=session.id,
        schema_name=session.schema_name,
        created_at=_as_utc(row["created_at"]),
        expires_at=expires_at,
        absolute_expires_at=absolute_expires_at,
        mode=row.get("mode") or session.mode,
    )


# ---------------------------------------------------------------------------
# Cookie de session de démonstration
# ---------------------------------------------------------------------------

def set_demo_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.demo_session_cookie_name,
        value=token,
        max_age=_absolute_minutes() * 60,
        httponly=True,
        samesite="strict",
        secure=bool(settings.session_cookie_secure or settings.app_env == "production"),
        path="/",
    )


def clear_demo_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.demo_session_cookie_name, path="/")
