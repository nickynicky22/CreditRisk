"""Limitation de débit en mémoire, par adresse IP et par action.

Protège les points d'entrée non authentifiés (connexion, inscription, MFA, SSO)
contre la force brute et l'aspersion de mots de passe. Désactivée dans
l'environnement de test pour ne pas perturber la suite de tests.
"""
from __future__ import annotations

import threading
import time
from collections import deque

from fastapi import HTTPException, Request, status

from app.config import settings

_hits: dict[str, deque] = {}
_lock = threading.Lock()


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def enforce(request: Request, bucket: str, limit: int, window_seconds: int = 60) -> None:
    if settings.app_env == "test":
        return
    key = f"{bucket}:{_client_ip(request)}"
    now = time.monotonic()
    with _lock:
        queue = _hits.setdefault(key, deque())
        while queue and queue[0] <= now - window_seconds:
            queue.popleft()
        if len(queue) >= limit:
            retry_after = max(1, int(window_seconds - (now - queue[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Trop de requêtes. Réessayez dans un instant.",
                headers={"Retry-After": str(retry_after)},
            )
        queue.append(now)
