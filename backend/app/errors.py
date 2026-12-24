"""Format d'erreur unique de l'API (étape 3.3.5).

Toute erreur sort avec la même enveloppe ::

    {
      "detail": "<message lisible, en français>",
      "error": {"code": "<code stable>", "message": "<même message>", "request_id": "..."},
      "errors": [{"champ": "...", "message": "...", "code": "..."}]   # validation seulement
    }

``detail`` reste présent pour les clients existants (dont l'interface web).
Une erreur métier déjà structurée (``detail`` sous forme de dictionnaire, par
exemple un conflit 409) est renvoyée telle quelle.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("creditrisk.errors")

STATUS_CODES = {
    400: "bad_request",
    401: "unauthenticated",
    403: "forbidden",
    404: "not_found",
    405: "method_not_allowed",
    409: "conflict",
    413: "payload_too_large",
    415: "unsupported_media_type",
    422: "validation_error",
    429: "too_many_requests",
    500: "internal_error",
    503: "unavailable",
}

STATUS_TITLES = {
    400: "Requête invalide",
    401: "Authentification requise",
    403: "Accès refusé",
    404: "Ressource introuvable",
    405: "Méthode non autorisée",
    409: "Conflit",
    413: "Contenu trop volumineux",
    415: "Type de contenu non pris en charge",
    422: "Données invalides",
    429: "Trop de tentatives",
    500: "Erreur interne",
    503: "Service indisponible",
}

# Emplacement d'un champ, dans le vocabulaire de l'utilisateur.
LOCATIONS = {
    "body": "corps de la requête",
    "query": "paramètre",
    "path": "chemin",
    "header": "en-tête",
    "cookie": "cookie",
}

# Messages français des erreurs de validation les plus fréquentes (Pydantic v2).
# Un type inconnu garde le message d'origine : mieux vaut un message technique
# qu'un message vide.
TYPE_MESSAGES = {
    "missing": "champ obligatoire",
    "string_too_short": "texte trop court (minimum {min_length} caractères)",
    "string_too_long": "texte trop long (maximum {max_length} caractères)",
    "string_type": "un texte est attendu",
    "int_parsing": "un nombre entier est attendu",
    "int_type": "un nombre entier est attendu",
    "float_parsing": "un nombre est attendu",
    "float_type": "un nombre est attendu",
    "decimal_parsing": "un montant décimal est attendu",
    "bool_parsing": "une valeur vrai/faux est attendue",
    "bool_type": "une valeur vrai/faux est attendue",
    "greater_than": "la valeur doit être supérieure à {gt}",
    "greater_than_equal": "la valeur doit être supérieure ou égale à {ge}",
    "less_than": "la valeur doit être inférieure à {lt}",
    "less_than_equal": "la valeur doit être inférieure ou égale à {le}",
    "string_pattern_mismatch": "le format de la valeur est incorrect",
    "date_parsing": "une date valide est attendue (AAAA-MM-JJ)",
    "date_from_datetime_parsing": "une date valide est attendue (AAAA-MM-JJ)",
    "datetime_parsing": "une date et une heure valides sont attendues",
    "uuid_parsing": "un identifiant valide est attendu",
    "enum": "la valeur ne fait pas partie des choix autorisés",
    "literal_error": "la valeur ne fait pas partie des choix autorisés",
    "list_type": "une liste est attendue",
    "dict_type": "un objet est attendu",
    "model_type": "un objet est attendu",
    "extra_forbidden": "ce champ n'est pas autorisé",
    "json_invalid": "le corps de la requête n'est pas un JSON valide",
    "value_error": None,  # message métier, déjà rédigé par le schéma
}


def _format(template: str, context: dict[str, Any]) -> str:
    try:
        return template.format(**context)
    except (KeyError, IndexError, ValueError):
        return template


def field_label(error: dict[str, Any]) -> str:
    """Libellé lisible du champ fautif, sans les préfixes techniques."""
    location = list(error.get("loc") or ())
    prefix = LOCATIONS.get(str(location[0]), "champ") if location else "champ"
    parts = [str(part) for part in location if str(part) not in LOCATIONS]
    field = ".".join(parts) if parts else ""
    if prefix == "corps de la requête":
        return f"champ « {field} »" if field else "corps de la requête"
    return f"{prefix} « {field} »" if field else prefix


def field_message(error: dict[str, Any]) -> str:
    """Message français d'une erreur de validation Pydantic."""
    error_type = str(error.get("type") or "")
    context = error.get("ctx") or {}
    if error_type == "value_error":
        raw = str(error.get("msg") or "")
        return raw.removeprefix("Value error, ").strip() or "valeur invalide"
    template = TYPE_MESSAGES.get(error_type)
    if template:
        return _format(template, context)
    return str(error.get("msg") or "valeur invalide")


def validation_payload(errors: list[dict[str, Any]]) -> tuple[str, list[dict[str, str]]]:
    """Résumé lisible et liste détaillée des erreurs de validation."""
    details = [
        {
            "champ": field_label(error),
            "message": field_message(error),
            "code": str(error.get("type") or "invalid"),
        }
        for error in errors
    ]
    if not details:
        return "Données invalides.", []
    first = details[0]
    summary = f"Données invalides : {first['champ']} — {first['message']}."
    remaining = len(details) - 1
    if remaining:
        summary += f" ({remaining} autre{'s' if remaining > 1 else ''} erreur{'s' if remaining > 1 else ''} de validation.)"
    return summary, details


def _request_id(request: Request | None) -> str | None:
    return getattr(request.state, "request_id", None) if request is not None else None


def error_body(
    code: str,
    message: str,
    request: Request | None,
    details: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "detail": message,
        "error": {
            "code": code,
            "message": message,
            "request_id": _request_id(request),
        },
    }
    if details is not None:
        body["errors"] = details
    return body


def register_error_handlers(app: FastAPI) -> None:
    """Branche les gestionnaires : validation, HTTP, identifiant invalide, erreur imprévue."""

    from sqlalchemy.exc import DataError

    @app.exception_handler(DataError)
    async def _data_error(request: Request, exc: DataError) -> JSONResponse:
        # Un identifiant mal formé (UUID invalide) ne doit jamais produire un 500
        # ni exposer le message SQL : réponse 400 générique et trace courte.
        logger.warning(
            "invalid_data",
            extra={
                "event": "invalid_data",
                "request_id": _request_id(request),
                "path": getattr(getattr(request, "url", None), "path", None),
            },
        )
        return JSONResponse(
            status_code=400,
            content=error_body("bad_request", "Identifiant ou valeur invalide.", request),
        )

    @app.exception_handler(RequestValidationError)
    async def _validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        summary, details = validation_payload(list(exc.errors()))
        return JSONResponse(
            status_code=422,
            content=error_body("validation_error", summary, request, details),
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        detail = exc.detail
        # Un conflit structuré (dictionnaire ou liste) garde son contenu, sous la
        # clé « detail » comme le fait FastAPI : les clients existants la lisent.
        if isinstance(detail, (dict, list)):
            return JSONResponse(
                status_code=exc.status_code,
                content={"detail": detail},
                headers=exc.headers,
            )
        code = STATUS_CODES.get(exc.status_code, f"http_{exc.status_code}")
        message = str(detail) if detail else STATUS_TITLES.get(exc.status_code, "Erreur")
        return JSONResponse(
            status_code=exc.status_code,
            content=error_body(code, message, request),
            headers=exc.headers,
        )

    @app.exception_handler(Exception)
    async def _unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        # Aucun détail technique dans la réponse : il pourrait décrire le schéma
        # ou des données internes. L'identifiant de requête relie la réponse au journal.
        logger.exception(
            "unhandled_error",
            extra={
                "event": "unhandled_error",
                "request_id": _request_id(request),
                "path": getattr(getattr(request, "url", None), "path", None),
                "error_type": type(exc).__name__,
            },
        )
        message = (
            "Erreur interne du service. Communiquez l'identifiant de requête à "
            "l'administrateur : il permet de retrouver l'incident dans les journaux."
        )
        return JSONResponse(
            status_code=500,
            content=error_body("internal_error", message, request),
        )
