"""API du mode démonstration sans authentification.

Aucune route de ce module n'utilise ``get_db`` : elles manipulent uniquement le
registre des sessions et les schémas de démonstration, jamais les données réelles.
"""
from __future__ import annotations

import logging
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from pydantic import BaseModel

from app.config import settings
from app.demo.service import (
    DEMO_EXPIRED_DETAIL,
    DEMO_MODE_ACCOUNT,
    DEMO_MODE_GUEST,
    DEMO_USER_AGENCY,
    DEMO_USER_EMAIL,
    DEMO_USER_ID,
    DEMO_USER_NAME,
    DEMO_USER_ROLE,
    DemoSession,
    clear_demo_cookie,
    create_demo_session,
    resolve_demo_session,
    reset_demo_session,
    revoke_demo_session,
    set_demo_cookie,
)

logger = logging.getLogger("creditrisk.demo")

router = APIRouter(prefix="/demo", tags=["Mode démonstration"])


class DemoUserOut(BaseModel):
    id: UUID
    email: str
    full_name: str
    role: str
    agency: str | None = None


class DemoSessionOut(BaseModel):
    demo: bool = True
    # "account" : compte de démonstration ; "guest" : mode démo libre.
    mode: str = DEMO_MODE_GUEST
    role: str
    user: DemoUserOut
    expires_at: datetime
    absolute_expires_at: datetime
    inactivity_minutes: int
    message: str


class DemoConfigOut(BaseModel):
    enabled: bool
    inactivity_minutes: int
    absolute_minutes: int
    modes: list[str] = [DEMO_MODE_ACCOUNT, DEMO_MODE_GUEST]


def _demo_user() -> DemoUserOut:
    return DemoUserOut(
        id=DEMO_USER_ID,
        email=DEMO_USER_EMAIL,
        full_name=DEMO_USER_NAME,
        role=DEMO_USER_ROLE,
        agency=DEMO_USER_AGENCY,
    )


def _session_out(session: DemoSession, message: str) -> DemoSessionOut:
    return DemoSessionOut(
        mode=session.mode,
        role=DEMO_USER_ROLE,
        user=_demo_user(),
        expires_at=session.expires_at,
        absolute_expires_at=session.absolute_expires_at,
        inactivity_minutes=int(settings.demo_session_inactivity_minutes),
        message=message,
    )


def current_demo_session(request: Request) -> DemoSession:
    """Session de démonstration active déduite du cookie HttpOnly, sinon 401."""
    token = request.cookies.get(settings.demo_session_cookie_name)
    session = resolve_demo_session(token) if token else None
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=DEMO_EXPIRED_DETAIL,
            headers={"WWW-Authenticate": "Bearer"},
        )
    return session


@router.get("/config", response_model=DemoConfigOut)
def demo_config():
    """Indique si le bouton « Essayer la démo » doit être proposé."""
    return DemoConfigOut(
        enabled=bool(settings.demo_mode_enabled),
        inactivity_minutes=int(settings.demo_session_inactivity_minutes),
        absolute_minutes=int(settings.demo_session_absolute_minutes),
        modes=[DEMO_MODE_ACCOUNT, DEMO_MODE_GUEST],
    )


@router.post("/session", response_model=DemoSessionOut, status_code=status.HTTP_201_CREATED)
def start_demo_session(
    request: Request,
    response: Response,
    mode: str = Query(default=DEMO_MODE_GUEST, pattern="^(account|guest)$"),
):
    """Crée une session de démonstration isolée et pose son cookie HttpOnly.

    ``mode=account`` : accès rapide avec le compte de démonstration dédié.
    ``mode=guest``   : mode démo libre, sans authentification classique.
    Les deux modes utilisent le même schéma isolé par visiteur ; aucun
    identifiant n'est demandé au visiteur côté navigateur.
    """
    session, token = create_demo_session(request, mode)
    set_demo_cookie(response, token)
    message = (
        "Compte de démonstration activé. Les données affichées sont fictives."
        if session.mode == DEMO_MODE_ACCOUNT
        else "Session de démonstration libre initialisée. Les modifications sont temporaires."
    )
    return _session_out(session, message)


@router.get("/session", response_model=DemoSessionOut)
def get_demo_session(session: DemoSession = Depends(current_demo_session)):
    return _session_out(
        session,
        "Session de démonstration active. Les modifications ne concernent que des données fictives.",
    )


@router.post("/reset", response_model=DemoSessionOut)
def reset_demo(session: DemoSession = Depends(current_demo_session)):
    """Réinitialise les données fictives de la session courante."""
    fresh = reset_demo_session(session)
    return _session_out(
        fresh,
        "Les données de démonstration ont été réinitialisées.",
    )


@router.delete("/session")
def exit_demo_session(request: Request, response: Response):
    """Quitte la démonstration : révoque la session et supprime son schéma."""
    token = request.cookies.get(settings.demo_session_cookie_name)
    if token:
        try:
            session = resolve_demo_session(token)
            if session is not None:
                revoke_demo_session(session, reason="sortie_demo")
        except Exception:
            logger.warning("demo_exit_cleanup_failed", exc_info=False)
    clear_demo_cookie(response)
    return {"status": "ok", "message": "Vous avez quitté le mode démonstration."}
