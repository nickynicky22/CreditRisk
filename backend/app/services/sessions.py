"""LOT 5B — sessions révocables avec expiration par inactivité."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.auth.security import create_access_token
from app.config import settings
from app.models import AuthSession, User
from app.models.security import as_utc


def _now() -> datetime:
    return datetime.now(timezone.utc)


def inactivity_minutes() -> int:
    return max(1, int(getattr(settings, "session_inactivity_minutes", 15) or 15))


def absolute_minutes() -> int:
    # borne : au moins l'inactivité, au plus session_absolute_minutes
    configured = int(getattr(settings, "session_absolute_minutes", 480) or 480)
    return max(inactivity_minutes(), min(configured, 7 * 24 * 60))


def create_session(db: Session, user: User, request: Request | None = None) -> tuple[AuthSession, str]:
    now = _now()
    session_id = uuid.uuid4()
    cap = now + timedelta(minutes=absolute_minutes())
    expires_at = min(now + timedelta(minutes=inactivity_minutes()), cap)
    ip_hint = None
    if request and request.client and request.client.host:
        # Pas d'IP brute dans un journal métier ; on conserve un indice court non nominatif.
        host = request.client.host
        ip_hint = ("v6" if ":" in host else "v4")[:64]
    session = AuthSession(
        id=session_id,
        user_id=user.id,
        created_at=now,
        last_seen_at=now,
        expires_at=expires_at,
        ip_hint=ip_hint,
    )
    db.add(session)
    db.flush()
    token = create_access_token(
        subject=str(user.id),
        role=user.role,
        session_id=str(session_id),
        expires_minutes=absolute_minutes(),
    )
    return session, token


def set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=settings.session_cookie_name,
        value=token,
        max_age=absolute_minutes() * 60,
        httponly=True,
        samesite="strict",
        secure=bool(settings.session_cookie_secure or settings.app_env == "production"),
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(key=settings.session_cookie_name, path="/")


def get_active_session(db: Session, session_id: str | None) -> AuthSession | None:
    if not session_id:
        return None
    try:
        sid = uuid.UUID(str(session_id))
    except Exception:
        return None
    return db.query(AuthSession).filter(AuthSession.id == sid).first()


def validate_session(db: Session, session: AuthSession | None, *, touch: bool = True) -> AuthSession:
    if session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session invalide")
    now = _now()
    if session.is_expired(now):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expirée")
    if session.is_inactive(now, inactivity_minutes()):
        session.revoke(now, reason="inactivite")
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expirée après inactivité")
    if touch:
        cap = as_utc(session.created_at) + timedelta(minutes=absolute_minutes())
        session.touch(now, inactivity_minutes(), cap)
        # flush pour que la lecture suivante voie l'état ; le commit est laissé à l'appelant
        db.add(session)
        db.flush()
    return session


def revoke_session(db: Session, session_id: str | None, reason: str = "deconnexion") -> None:
    session = get_active_session(db, session_id)
    if session and not session.revoked_at:
        session.revoke(_now(), reason=reason)
        db.add(session)


def revoke_all_user_sessions(db: Session, user_id, reason: str = "revocation") -> int:
    now = _now()
    sessions = (
        db.query(AuthSession)
        .filter(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .all()
    )
    for session in sessions:
        session.revoke(now, reason=reason)
        db.add(session)
    return len(sessions)
