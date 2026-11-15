"""
LOT 1.D — Protection contre le force brute sur /auth/login.

Règle appliquée : N échecs dans une fenêtre de W minutes sur un même compte
verrouillent ce compte pendant L minutes à compter du dernier échec. Les trois
valeurs sont configurables (LOGIN_MAX_FAILED_ATTEMPTS,
LOGIN_ATTEMPT_WINDOW_MINUTES, LOGIN_LOCKOUT_MINUTES).

Une connexion réussie remet le compteur à zéro : seuls les échecs postérieurs à
la dernière réussite sont comptés. Le verrou est propre au compte (et non à
l'adresse IP), car l'enjeu est de protéger un compte donné.

Toutes les tentatives sont journalisées dans login_attempts (email, IP, résultat,
horodatage) : c'est la trace exploitable par la supervision de sécurité. Aucune
information sur l'existence d'un compte n'est renvoyée à l'appelant.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models import LoginAttempt


def normalize_email(email: str) -> str:
    return (email or "").strip().lower()


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(value: datetime) -> datetime:
    """Tolérance si le pilote renvoie un datetime naïf (SQLite, certains drivers)."""
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _window_minutes() -> int:
    return max(1, int(settings.login_attempt_window_minutes))


def _failures_in_window(db: Session, email: str):
    """Échecs du compte dans la fenêtre, postérieurs à la dernière réussite."""
    since = _utcnow() - timedelta(minutes=_window_minutes())
    query = db.query(LoginAttempt).filter(
        LoginAttempt.email == email,
        LoginAttempt.success.is_(False),
        LoginAttempt.attempted_at >= since,
    )
    last_success = (
        db.query(func.max(LoginAttempt.attempted_at))
        .filter(LoginAttempt.email == email, LoginAttempt.success.is_(True))
        .scalar()
    )
    if last_success is not None:
        query = query.filter(LoginAttempt.attempted_at > _as_utc(last_success))
    return query


def lock_state(db: Session, email: str) -> tuple[bool, int]:
    """Retourne (verrouillé, secondes_avant_nouvel_essai)."""
    email = normalize_email(email)
    max_attempts = max(1, int(settings.login_max_failed_attempts))
    lock_minutes = max(1, int(settings.login_lockout_minutes))

    query = _failures_in_window(db, email)
    failures = query.count()
    if failures < max_attempts:
        return False, 0

    last_failure_at = _as_utc(query.order_by(LoginAttempt.attempted_at.desc()).first().attempted_at)
    remaining = (last_failure_at + timedelta(minutes=lock_minutes) - _utcnow()).total_seconds()
    if remaining <= 0:
        return False, 0
    return True, int(remaining) + 1


def record_attempt(
    db: Session,
    email: str,
    ip_address: str | None,
    success: bool,
    attempted_at: datetime | None = None,
) -> None:
    db.add(LoginAttempt(
        email=normalize_email(email),
        ip_address=(ip_address or "")[:45] or None,
        success=success,
        attempted_at=attempted_at or _utcnow(),
    ))
