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
    issuer = getattr(settings, "mfa_issuer_name", "CreditRisk AI") or "CreditRisk AI"
    label = quote(f"{issuer}:{email}")
    issuer_q = quote(issuer)
    return f"otpauth://totp/{label}?secret={secret}&issuer={issuer_q}&algorithm=SHA1&digits=6&period=30"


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
