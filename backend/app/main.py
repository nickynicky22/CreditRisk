import logging
import time
import uuid

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.config import settings
from app.observability import configure_logging, request_id_var, set_request_id
from app.routers import (
    ai, auth, customers, loans, loan_types, dashboard, users, lot2c_governance, reporting,
    lot4b_completion, participants, documents_upload,
)

# LOT 5 — journaux JSON sur une ligne, sans donnée personnelle directe.
configure_logging()
logger = logging.getLogger("creditrisk")

# La documentation OpenAPI (/docs, /redoc, /openapi.json) décrit l'API entière :
# elle est désactivée par défaut et ne s'active qu'explicitement hors production
# (API_DOCS_ENABLED=true), jamais dans une configuration « production ».
def api_documentation_urls(config=settings) -> dict[str, str | None]:
    """Chemins de documentation effectivement exposés.

    LOT 1.E — double verrou : la documentation doit être explicitement activée
    ET l'environnement ne doit pas être « production » (ENVIRONMENT ou APP_ENV).
    """
    enabled = bool(config.api_docs_enabled) and config.app_env != "production"
    return {
        "docs_url": "/docs" if enabled else None,
        "redoc_url": "/redoc" if enabled else None,
        "openapi_url": "/openapi.json" if enabled else None,
    }


def parse_cors_origins(config=settings) -> list[str]:
    """Liste des origines CORS lue depuis CORS_ORIGINS (jamais codée en dur)."""
    return [o.strip() for o in config.cors_origins.split(",") if o.strip()]


_docs = api_documentation_urls()

app = FastAPI(
    title="CreditRisk AI",
    description="Plateforme d'analyse du risque de crédit — référentiel complet",
    version="2.0.0",
    docs_url=_docs["docs_url"],
    redoc_url=_docs["redoc_url"],
    openapi_url=_docs["openapi_url"],
)

_origins = parse_cors_origins()
if settings.app_env == "production" and "*" in _origins:
    raise RuntimeError("CORS_ORIGINS ne peut pas valoir « * » en production")


def validate_ai_configuration(config=settings) -> None:
    """LOT 4 — garde-fous de démarrage des trois modes d'explication.

    * ``disabled`` : aucun appel réseau, aucune clé requise.
    * ``local`` : fournisseur local, autorisé même sur des données réelles.
    * ``gemini`` : cloud, réservé aux données explicitement synthétiques ; en
      production, le palier doit en outre être payant et une clé est requise.

    Le mode cloud est refusé dès que ``AI_DATA_CLASSIFICATION`` vaut ``real``,
    quel que soit l'environnement : un mode cloud ne doit jamais recevoir des
    données de clients. Le contrôle est aussi répété dans le service
    d'explication (défense en profondeur).
    """
    from app.services.ai_assistant import effective_ai_mode

    mode = effective_ai_mode(config)
    if mode == "disabled":
        return
    if mode == "local":
        if not config.ai_local_base_url.strip():
            raise RuntimeError(
                "Démarrage refusé : AI_MODE=local mais AI_LOCAL_BASE_URL est vide."
            )
        return
    if mode == "gemini":
        if config.app_env == "production" and config.ai_provider_tier.strip().lower() != "paid":
            raise RuntimeError(
                "Démarrage refusé : mode Gemini avec AI_PROVIDER_TIER="
                f"« {config.ai_provider_tier} » en production. Le palier gratuit autorise le "
                "fournisseur à réutiliser les données envoyées, ce qui est incompatible avec "
                "des données de clients. Configurer un palier payant assorti d'une garantie "
                "de non-réutilisation, ou désactiver l'IA (AI_MODE=disabled)."
            )
        if not config.gemini_api_key.strip():
            raise RuntimeError(
                "Démarrage refusé : AI_MODE=gemini sans GEMINI_API_KEY. "
                "Configurer la clé ou choisir AI_MODE=disabled/local."
            )
        if config.ai_data_classification.strip().lower() != "synthetic":
            raise RuntimeError(
                "Démarrage refusé : AI_MODE=gemini est réservé aux données synthétiques. "
                "AI_DATA_CLASSIFICATION doit valoir « synthetic » ; un mode cloud ne peut "
                "jamais recevoir des données réelles."
            )
        return
    raise RuntimeError(f"Démarrage refusé : AI_MODE inconnu « {mode} ».")


# Marqueurs présents dans .env.example et les valeurs de démonstration : un
# secret qui les contient n'a pas sa place dans un environnement réel.
_EXAMPLE_SECRET_MARKERS = (
    "change_me", "change-me", "changeme", "ton_mot_de_passe", "remplacer",
    "example", "exemple", "devpassword", "motdepasse", "password", "secret",
)


def weak_secret_reason(value: str | None, min_length: int = 32) -> str | None:
    """Retourne le motif de faiblesse d'un secret, ou None s'il est acceptable."""
    secret = (value or "").strip()
    if len(secret) < min_length:
        return f"moins de {min_length} caractères"
    lowered = secret.lower()
    if any(marker in lowered for marker in _EXAMPLE_SECRET_MARKERS):
        return "identique à une valeur d'exemple"
    if len(set(secret)) < 10:
        return "trop peu de caractères distincts"
    return None


def database_password_reason(database_url: str) -> str | None:
    """Contrôle du mot de passe de la base (LOT 1.F)."""
    from sqlalchemy.engine import make_url

    try:
        password = make_url(database_url).password
    except Exception:
        return "URL de base de données illisible"
    if not password:
        return "mot de passe absent"
    return weak_secret_reason(password, min_length=16)


def validate_security_configuration(config=settings) -> None:
    """LOT 1.E/F — refuse une configuration de démarrage indéfendable.

    En production : un secret JWT par défaut, issu d'un exemple, trop court ou
    trop peu varié rend les jetons forgeables ; la documentation d'API est
    interdite ; la durée de session est bornée. Hors production, les mêmes
    faiblesses sont signalées sans bloquer le poste de développement.
    """
    jwt_reason = weak_secret_reason(config.jwt_secret_key)
    db_reason = database_password_reason(config.database_url)

    if config.app_env != "production":
        if jwt_reason:
            logger.warning(
                "Configuration de développement : JWT_SECRET_KEY faible (%s). "
                "Un environnement réel refusera de démarrer.",
                jwt_reason,
            )
        if db_reason:
            logger.warning(
                "Configuration de développement : mot de passe de base faible (%s).", db_reason
            )
        return

    if config.api_docs_enabled:
        raise RuntimeError(
            "Démarrage refusé : API_DOCS_ENABLED doit rester désactivé en production "
            "(la documentation expose toute la surface de l'API)."
        )
    if jwt_reason:
        raise RuntimeError(
            "Démarrage refusé : JWT_SECRET_KEY est faible (" + jwt_reason + "). En production, "
            "le secret doit provenir de l'environnement (ou d'un coffre), être propre à "
            "l'installation et ne jamais reprendre une valeur d'exemple."
        )
    if db_reason:
        raise RuntimeError(
            "Démarrage refusé : le mot de passe de DATABASE_URL est faible (" + db_reason + ")."
        )
    minutes = int(config.jwt_access_token_expire_minutes)
    if minutes < 5 or minutes > 480:
        raise RuntimeError(
            f"Démarrage refusé : durée de session de {minutes} minutes hors bornes (5 à 480)."
        )


validate_ai_configuration()
validate_security_configuration()

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    # LOT 5 — le navigateur doit pouvoir lire les en-têtes de pagination et de
    # corrélation ; sans cette liste, ils restent invisibles au JavaScript.
    expose_headers=[
        "X-Total-Count",
        "X-Total-Pages",
        "X-Page",
        "X-Page-Size",
        "X-Request-ID",
        "Retry-After",
    ],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """P0 — en-têtes de sécurité HTTP sur toutes les réponses de l'API."""
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    response.headers.setdefault("Permissions-Policy", "geolocation=(), microphone=(), camera=()")
    response.headers.setdefault("Cache-Control", "no-store")
    if request.url.scheme == "https":
        response.headers.setdefault(
            "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
        )
    return response


@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    """LOT 1 — un identifiant de corrélation par requête.

    Il est repris de l'en-tête X-Request-ID s'il est fourni (utile derrière un
    réverse proxy), sinon généré. Il est renvoyé à l'appelant, attaché à la
    requête pour la piste d'audit et injecté dans chaque ligne de journal.

    LOT 5 — une ligne d'accès structurée par requête : méthode, chemin sans
    query string, statut et durée. Ni l'adresse IP ni le corps ne sont
    journalisés.
    """
    incoming = (request.headers.get("X-Request-ID") or "").strip()[:128]
    request_id = incoming or str(uuid.uuid4())
    request.state.request_id = request_id
    token = request_id_var.set(request_id)
    started = time.perf_counter()
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        logger.info(
            "http_request",
            extra={
                "event": "http_request",
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 1),
            },
        )
        return response
    except Exception:
        logger.exception(
            "http_request",
            extra={
                "event": "http_request",
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": 500,
                "duration_ms": round((time.perf_counter() - started) * 1000, 1),
            },
        )
        raise
    finally:
        request_id_var.reset(token)


def _exec_idempotent(conn, statement: str) -> None:
    try:
        conn.execute(text(statement))
    except Exception:
        # Le rôle applicatif peut ne pas avoir le droit DDL ; la migration fait foi.
        pass


def ensure_security_tables() -> None:
    """Crée les tables/colonnes de sécurité si absentes (rejouable).

    L'opération officielle reste les scripts/migrations/ ; ce garde-fou évite
    des erreurs d'exécution quand une migration n'a pas encore été appliquée.
    """
    from sqlalchemy import text

    from app.database import engine

    login_attempts_missing = False
    try:
        with engine.connect() as conn:
            login_attempts_missing = (
                conn.execute(text("SELECT to_regclass('login_attempts')")).scalar() is None
            )
    except Exception:  # pragma: no cover - journalisé
        logger.error("Impossible de vérifier la présence de login_attempts.", exc_info=True)

    try:
        with engine.begin() as conn:
            if login_attempts_missing:
                _exec_idempotent(
                    conn,
                    """
                    CREATE TABLE IF NOT EXISTS login_attempts (
                        id BIGSERIAL PRIMARY KEY,
                        email VARCHAR(255) NOT NULL,
                        ip_address VARCHAR(45),
                        success BOOLEAN NOT NULL DEFAULT FALSE,
                        attempted_at TIMESTAMPTZ NOT NULL DEFAULT now()
                    )
                    """,
                )
                _exec_idempotent(
                    conn,
                    "CREATE INDEX IF NOT EXISTS ix_login_attempts_email ON login_attempts (email)",
                )
            # LOT 5B — sessions serveur et chaînage d'audit (idempotent).
            _exec_idempotent(
                conn,
                """
                CREATE TABLE IF NOT EXISTS auth_sessions (
                    id UUID PRIMARY KEY,
                    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT now(),
                    expires_at TIMESTAMPTZ NOT NULL,
                    revoked_at TIMESTAMPTZ NULL,
                    revoke_reason VARCHAR(100) NULL,
                    ip_hint VARCHAR(64) NULL,
                    user_agent_hint VARCHAR(128) NULL
                )
                """,
            )
            _exec_idempotent(conn, "CREATE INDEX IF NOT EXISTS ix_auth_sessions_user_active ON auth_sessions (user_id, revoked_at)")
            _exec_idempotent(conn, "CREATE SEQUENCE IF NOT EXISTS audit_logs_chain_seq")
            _exec_idempotent(conn, "ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS chain_sequence BIGINT")
            _exec_idempotent(conn, "ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS prev_hash VARCHAR(64)")
            _exec_idempotent(conn, "ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS entry_hash VARCHAR(64)")
    except Exception:  # pragma: no cover - journalisé, les migrations font foi
        logger.error(
            "Impossible de vérifier les tables de sécurité (login_attempts/auth_sessions/audit). "
            "Exécuter les migrations avant la mise en service.",
            exc_info=True,
        )


@app.on_event("startup")
def _startup() -> None:
    ensure_security_tables()
    from app.database import SessionLocal
    from app.services.rule_registry import sync_decision_rules

    db = SessionLocal()
    try:
        sync_decision_rules(db)
    finally:
        db.close()


app.include_router(auth.router)
app.include_router(customers.router)
app.include_router(loans.router)
app.include_router(loan_types.router)
app.include_router(dashboard.router)
app.include_router(lot2c_governance.router)
app.include_router(lot4b_completion.router)
app.include_router(participants.router)
app.include_router(documents_upload.router)
app.include_router(reporting.router)
app.include_router(users.router)
app.include_router(ai.router)


@app.get("/health/live", tags=["Système"])
def health_live():
    """Vivacité : le processus répond, sans dépendre de la base."""
    return {"status": "ok"}


@app.get("/health/ready", tags=["Système"])
def health_ready(response: Response):
    """Disponibilité : la base répond à un SELECT 1.

    En cas d'échec, le statut HTTP est 503 et le corps ne contient aucun détail
    technique (pas d'URL, pas de message SQL).
    """
    from sqlalchemy import text

    from app.database import engine

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception:
        logger.warning("health_ready_failed", extra={"event": "health_ready"})
        response.status_code = 503
        return {"status": "unavailable", "checks": {"database": "down"}}
    return {"status": "ok", "checks": {"database": "up"}}


@app.get("/health", tags=["Système"])
def health_check(response: Response):
    """Alias de disponibilité, conservé pour les clients existants."""
    return health_ready(response)
