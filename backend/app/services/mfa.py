"""LOT 5B — double authentification TOTP (mot de passe à usage unique temporel)."""

from __future__ import annotations

import base64
import secrets
from urllib.parse import quote

import pyotp

from app.config import csv_list, settings


def privileged_roles() -> frozenset[str]:
    return csv_list(getattr(settings, "mfa_required_roles", "")) or frozenset(
        {"admin", "supervisor", "pme_director", "credit_committee", "compliance_officer"}
    )


def is_privileged_role(role: str | None) -> bool:
    return (role or "").strip().lower() in privileged_roles()


def generate_totp_secret() -> str:
    # 160 bits, base32 sans padding — compatible avec les applications TOTP.
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def provisioning_uri(email: str, secret: str) -> str:
    issuer = getattr(settings, "mfa_issuer_name", "CreditRisk") or "CreditRisk"
    label = quote(f"{issuer}:{email}")
    issuer_q = quote(issuer)
    return f"otpauth://totp/{label}?secret={secret}&issuer={issuer_q}&algorithm=SHA1&digits=6&period=30"


MFA_MAX_FAILURES = 5
MFA_WINDOW_SECONDS = 300
_mfa_failures: dict[str, list[float]] = {}


def check_mfa_throttle(user_id: str, now: float | None = None) -> tuple[bool, int]:
    """Verrouille la vérification MFA d'un compte après 5 codes faux en 5 minutes."""
    import time

    now = time.monotonic() if now is None else now
    cutoff = now - MFA_WINDOW_SECONDS
    attempts = [t for t in _mfa_failures.get(str(user_id), []) if t > cutoff]
    _mfa_failures[str(user_id)] = attempts
    if len(attempts) >= MFA_MAX_FAILURES:
        return True, max(1, int(MFA_WINDOW_SECONDS - (now - attempts[0])))
    return False, 0


def record_mfa_failure(user_id: str) -> None:
    import time

    _mfa_failures.setdefault(str(user_id), []).append(time.monotonic())


def reset_mfa_failures(user_id: str) -> None:
    _mfa_failures.pop(str(user_id), None)


def verify_totp(secret: str | None, code: str | None, valid_window: int = 1) -> bool:
    if not secret or not code:
        return False
    normalized = "".join(ch for ch in str(code) if ch.isdigit())
    if len(normalized) != 6:
        return False
    try:
        totp = pyotp.TOTP(secret)
        return bool(totp.verify(normalized, valid_window=valid_window))
    except Exception:
        return False
