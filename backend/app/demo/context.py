"""Contexte de requête « mode démonstration ».

Le drapeau est posé par le middleware HTTP pour toute la durée de la requête.
Les services qui écrivent hors de la base (emails, export de journal) le
consultent pour ne jamais déclencher d'effet réel depuis une session de démo.
"""
from contextvars import ContextVar

_demo_request: ContextVar[bool] = ContextVar("creditrisk_demo_request", default=False)


def set_demo_request(active: bool):
    return _demo_request.set(bool(active))


def reset_demo_request(token) -> None:
    _demo_request.reset(token)


def is_demo_request() -> bool:
    return bool(_demo_request.get())
