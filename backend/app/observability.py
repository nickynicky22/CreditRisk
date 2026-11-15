"""Observation : journaux JSON, corrélation et pseudonymisation (LOT 5).

Les journaux ne contiennent aucune donnée personnelle directe : ni email, ni
nom, ni adresse IP. Un compte est désigné par une référence HMAC tronquée,
calculée avec le secret de l'installation ; elle permet de corréler les
tentatives sans permettre de retrouver l'adresse par simple hachage.

Chaque ligne est un objet JSON d'une seule ligne, prêt pour un collecteur
(Loki, Elastic, CloudWatch…). Le chemin est journalisé sans query string :
une recherche peut contenir un nom ou un numéro de pièce.
"""
from __future__ import annotations

import contextvars
import hashlib
import hmac
import json
import logging
import sys
from datetime import datetime, timezone

from app.config import settings

request_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "request_id", default=None
)

# Champs autorisés en plus du message : liste fermée, pour qu'un `extra`
# accidentel ne fasse pas fuiter un objet métier complet dans les journaux.
_EXTRA_FIELDS = (
    "event",
    "method",
    "path",
    "status_code",
    "duration_ms",
    "account_ref",
    "role",
    "mode",
    "provider",
    "model",
    "referential",
    "prompt_sha256",
    "fallback_reason",
    "rule_codes",
)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = getattr(record, "request_id", None) or request_id_var.get()
        if request_id:
            payload["request_id"] = request_id
        for field in _EXTRA_FIELDS:
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        if record.exc_info:
            # Le type seul : le message d'une exception SQL peut contenir des
            # valeurs de lignes (donc des données personnelles).
            payload["error"] = record.exc_info[0].__name__
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: int = logging.INFO) -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
    # L'accès HTTP est journalisé par notre middleware (sans IP ni query string).
    logging.getLogger("uvicorn.access").disabled = True
    logging.getLogger("uvicorn.error").propagate = True
    logging.getLogger("sqlalchemy.engine").setLevel(logging.WARNING)
    # Les clients HTTP (httpx et son transport) journalisent l'URL COMPLÈTE, query
    # string comprise : une recherche peut y contenir un nom ou un numéro de
    # pièce. Ces journaux sont donc réduits aux avertissements, et notre
    # middleware reste la seule source d'accès HTTP.
    for noisy in ("httpx", "httpcore"):
        logging.getLogger(noisy).setLevel(logging.WARNING)


def set_request_id(value: str | None) -> None:
    request_id_var.set(value)


def get_request_id() -> str | None:
    return request_id_var.get()


def account_ref(email: str) -> str:
    """Référence de compte non réversible, stable pour une installation."""
    key = (settings.jwt_secret_key or "creditrisk").encode("utf-8")
    return hmac.new(key, (email or "").strip().lower().encode("utf-8"), hashlib.sha256).hexdigest()[:12]
