from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, ConfigDict, field_validator

from app.config import settings


def _password_min() -> int:
    return max(12, int(getattr(settings, "password_min_length", 12) or 12))


class UserRegister(BaseModel):
    """Auto-inscription publique -> toujours role='analyst', jamais choisi par l'appelant."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=255)

    @field_validator("password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        minimum = _password_min()
        if len(value) < minimum:
            raise ValueError(f"Le mot de passe doit contenir au moins {minimum} caractères.")
        return value


class UserCreateByAdmin(UserRegister):
    # LOT 1 — « supervisor » (valide les dossiers de son agence) et « back_office »
    # (saisit le suivi de remboursement) rejoignent les cinq rôles historiques.
    # LOT 3C — « pme_director » (direction PME) seconde validation des entreprises.
    role: str = Field(
        pattern="^(admin|analyst|supervisor|pme_director|credit_committee|back_office|compliance_officer|auditor|risques|controle_interne|direction)$"
    )
    # Obligatoire pour un rôle à périmètre d'agence ; ignoré pour les autres.
    agency: str | None = Field(default=None, max_length=120)


class UserUpdateByAdmin(BaseModel):
    """Mise à jour administrative d'un compte (rôle, agence, activation)."""

    role: str | None = Field(
        default=None,
        pattern="^(admin|analyst|supervisor|pme_director|credit_committee|back_office|compliance_officer|auditor|risques|controle_interne|direction)$",
    )
    agency: str | None = Field(default=None, max_length=120)
    is_active: bool | None = None


class ProfileUpdateIn(BaseModel):
    """Mise à jour de son propre profil (nom affiché seulement)."""

    full_name: str = Field(min_length=2, max_length=255)


class PasswordChangeIn(BaseModel):
    """Changement de mot de passe par l'utilisateur lui-même."""

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AdminPasswordResetIn(BaseModel):
    """Réinitialisation d'un mot de passe par un administrateur."""

    new_password: str = Field(min_length=8, max_length=128)


class UserSessionOut(BaseModel):
    """Session active d'un compte, vue par l'administration."""

    model_config = ConfigDict(from_attributes=True)
    id: UUID
    created_at: datetime
    last_seen_at: datetime | None = None
    expires_at: datetime
    ip_hint: str | None = None


class UserOut(BaseModel):
    """Vue d'un compte. `email` est typé `str` et non `EmailStr` : la validation
    d'adresse vaut pour l'entrée, pas pour la sortie."""

    model_config = ConfigDict(from_attributes=True)
    id: UUID
    email: str
    full_name: str
    role: str
    agency: str | None = None
    is_active: bool
    mfa_enabled: bool = False
    created_at: datetime
    # Mode démonstration : vrais uniquement pour la session de démo.
    is_demo: bool = False
    # Mode de démonstration (compte démo), None pour un compte réel.
    demo_mode: str | None = None
    demo_expires_at: datetime | None = None


class Token(BaseModel):
    """Réponse de connexion.

    Le jeton n'est plus renvoyé dans le corps : il est porté par un cookie
    HttpOnly + SameSite=Strict (LOT 1). LOT 5B : un défi MFA peut être exigé.
    """

    role: str | None = None
    token_type: str = "cookie"
    mfa_required: bool = False
    mfa_challenge: str | None = None
    message: str | None = None


class MfaChallengeIn(BaseModel):
    challenge: str = Field(min_length=16, max_length=2048)
    code: str = Field(min_length=6, max_length=12)


class MfaEnrollOut(BaseModel):
    secret: str
    provisioning_uri: str
    issuer: str


class MfaConfirmIn(BaseModel):
    challenge: str = Field(min_length=16, max_length=2048)
    code: str = Field(min_length=6, max_length=12)


class SessionRevokeIn(BaseModel):
    session_id: str | None = None
    user_id: str | None = None
    reason: str = Field(default="revocation", max_length=120)


class SsoGroupMappingIn(BaseModel):
    code: str | None = Field(default=None, max_length=4096)
    groups: list[str] = Field(default_factory=list)
    subject: str | None = None
    email: str | None = None
    full_name: str | None = None
