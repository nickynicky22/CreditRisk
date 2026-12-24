from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from jwt import InvalidTokenError
from passlib.context import CryptContext

from app.config import settings

pwd_context = CryptContext(schemes=["sha256_crypt"], deprecated="auto")
# Anciens comptes hachés avec bcrypt-sha256 : vérification seule, sans rehash.
_legacy_context = CryptContext(schemes=["bcrypt_sha256"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifie un mot de passe sans jamais lever d'exception sur un hash
    inconnu ou corrompu (un hash illisible vaut un échec d'authentification)."""
    if not plain_password or not hashed_password:
        return False
    for context in (pwd_context, _legacy_context):
        try:
            return bool(context.verify(plain_password, hashed_password))
        except Exception:
            continue
    return False


def create_access_token(
    subject: str,
    role: str,
    expires_minutes: Optional[int] = None,
    session_id: str | None = None,
    scope: str | None = None,
    extra: dict | None = None,
) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expires_minutes or settings.jwt_access_token_expire_minutes
    )
    payload = {"sub": subject, "role": role, "exp": expire}
    # LOT 5B — identifiant de session (jti) pour révocation/inactivité.
    if session_id:
        payload["jti"] = session_id
        payload["sid"] = session_id
    # LOT 5B — jeton de défi MFA (portée restreinte, courte durée).
    if scope:
        payload["scope"] = scope
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str | None) -> Optional[dict]:
    """Décode un jeton. Un jeton absent ou vide est traité comme invalide (LOT 1)."""
    if not token or not isinstance(token, str):
        return None
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except InvalidTokenError:
        return None
