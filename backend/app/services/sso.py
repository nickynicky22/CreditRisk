"""LOT 5B — SSO (OIDC) et correspondance groupes d'annuaire -> rôles.

Une implémentation de démonstration est fournie via les endpoints /auth/sso/demo/*.
Un fournisseur OIDC réel se configure par variables d'environnement. Le protocole
SAML est déclaré comme supportable par configuration ; la démo livrée est OIDC.
"""

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urlencode

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models import User

APP_ROLES = {
    "admin",
    "analyst",
    "supervisor",
    "pme_director",
    "credit_committee",
    "back_office",
    "compliance_officer",
    "auditor",
    "risques",
    "controle_interne",
    "direction",
}

_ROLE_ALIASES = {
    "risk_manager": "risques", "risk": "risques", "risque": "risques",
    "internal_control": "controle_interne", "control_interne": "controle_interne",
    "executive": "direction", "dir": "direction",
}


def parse_group_role_mapping(raw: str | None = None) -> dict[str, str]:
    raw = raw if raw is not None else getattr(settings, "sso_group_role_mapping", "")
    mapping: dict[str, str] = {}
    for item in (raw or "").split(","):
        if ":" not in item:
            continue
        group, role = item.split(":", 1)
        group = group.strip().lower()
        role = _ROLE_ALIASES.get(role.strip().lower(), role.strip().lower())
        if group and role in APP_ROLES:
            mapping[group] = role
    return mapping


def role_from_groups(groups: list[str] | None, mapping: dict[str, str] | None = None) -> str:
    mapping = mapping if mapping is not None else parse_group_role_mapping()
    raw_default = (getattr(settings, "sso_default_role", "analyst") or "analyst").strip().lower()
    default_role = _ROLE_ALIASES.get(raw_default, raw_default)
    if default_role not in APP_ROLES:
        default_role = "analyst"
    for group in groups or []:
        role = mapping.get(str(group).strip().lower())
        if role:
            return _ROLE_ALIASES.get(role, role)
    return default_role


def local_login_enabled() -> bool:
    return bool(getattr(settings, "local_login_enabled", True))


def sso_enabled() -> bool:
    return bool(getattr(settings, "sso_enabled", False))


def demo_sso_allowed() -> bool:
    """Le SSO de démonstration n'est ouvert que s'il est activé explicitement,
    hors production, et jamais par défaut."""
    return bool(
        getattr(settings, "sso_enabled", False)
        and getattr(settings, "sso_demo_enabled", False)
        and getattr(settings, "app_env", "development") != "production"
    )


def demo_authorize_url(state: str, redirect_uri: str | None = None) -> str:
    params = {
        "response_type": "code",
        "client_id": "creditrisk-demo",
        "state": state,
        "redirect_uri": redirect_uri or "/auth/sso/callback",
        "scope": "openid profile email groups",
    }
    return "/auth/sso/demo/authorize?" + urlencode(params)


def demo_issue_code(subject: str, email: str, full_name: str, groups: list[str]) -> str:
    # Code de démonstration autoportant, signé HMAC par le secret applicatif.
    import hashlib
    import hmac
    import json
    import base64

    payload = {
        "sub": subject,
        "email": email,
        "name": full_name,
        "groups": groups,
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "nonce": secrets.token_hex(8),
    }
    raw = base64.urlsafe_b64encode(json.dumps(payload, sort_keys=True).encode("utf-8")).decode("ascii").rstrip("=")
    sig = hmac.new(
        (settings.jwt_secret_key or "demo").encode("utf-8"), raw.encode("utf-8"), hashlib.sha256
    ).hexdigest()[:32]
    return f"{raw}.{sig}"


def demo_decode_code(code: str) -> dict[str, Any] | None:
    import hashlib
    import hmac
    import json
    import base64

    try:
        raw, sig = code.rsplit(".", 1)
        expected = hmac.new(
            (settings.jwt_secret_key or "demo").encode("utf-8"), raw.encode("utf-8"), hashlib.sha256
        ).hexdigest()[:32]
        if not hmac.compare_digest(sig, expected):
            return None
        padded = raw + "=" * (-len(raw) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        # codes de démo courts (10 minutes)
        if int(datetime.now(timezone.utc).timestamp()) - int(payload.get("iat", 0)) > 600:
            return None
        return payload
    except Exception:
        return None


def provision_sso_user(db: Session, claims: dict[str, Any]) -> User:
    """Crée ou met à jour un utilisateur à partir des claims/attributs SSO."""
    provider = str(claims.get("provider") or "oidc-demo")
    subject = str(claims.get("sub") or "").strip()
    email = str(claims.get("email") or "").strip().lower()
    full_name = str(claims.get("name") or claims.get("full_name") or email or "Utilisateur SSO").strip()
    groups = claims.get("groups") or []
    if isinstance(groups, str):
        groups = [groups]
    role = role_from_groups([str(g) for g in groups])

    user = None
    if subject:
        user = (
            db.query(User)
            .filter(User.sso_provider == provider, User.sso_subject == subject)
            .first()
        )
    if user is None and email:
        user = db.query(User).filter(func.lower(User.email) == email).first()
    if user is None:
        from app.auth.security import hash_password

        # Les colonnes gouvernance (date_effet, auteur) sont NOT NULL dans le modèle :
        # on renseigne des valeurs de provisionnement sûres.
        user = User(
            email=email or f"{subject}@sso.local",
            password_hash=hash_password(secrets.token_urlsafe(24)),
            full_name=full_name[:255],
            role=role,
            is_active=True,
            sso_provider=provider,
            sso_subject=subject or email,
            date_effet=datetime.now(timezone.utc).date(),
            auteur="sso-provisioning",
            version="1.0",
            is_modifiable=False,
        )
        db.add(user)
    else:
        user.sso_provider = provider
        user.sso_subject = subject or user.sso_subject
        user.role = role
        if full_name:
            user.full_name = full_name[:255]
        if email:
            user.email = email
    db.flush()
    return user
