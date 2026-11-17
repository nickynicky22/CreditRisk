import uuid

from sqlalchemy import Boolean, Column, DateTime, BigInteger, Integer, String, ForeignKey, Index, func
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class LoginAttempt(Base):
    """Traçage des tentatives de connexion (P0 — verrouillage force brute).

    La table est créée par la chaîne Alembic (révision initiale), comme le reste
    du schéma.
    """
    __tablename__ = "login_attempts"

    id = Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    email = Column(String(255), nullable=False, index=True)
    ip_address = Column(String(45))
    success = Column(Boolean, nullable=False, default=False)
    attempted_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_login_attempts_email_attempted", "email", "attempted_at"),
    )


class AuthSession(Base):
    """LOT 5B — session applicative révocable, avec expiration par inactivité."""

    __tablename__ = "auth_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    last_seen_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())
    expires_at = Column(DateTime(timezone=True), nullable=False)
    revoked_at = Column(DateTime(timezone=True), nullable=True)
    revoke_reason = Column(String(120), nullable=True)
    ip_hint = Column(String(64), nullable=True)

    @property
    def is_revoked(self) -> bool:
        return self.revoked_at is not None

    def is_expired(self, now) -> bool:
        return self.revoked_at is not None or self.expires_at <= now

    def is_inactive(self, now, inactivity_minutes: int) -> bool:
        from datetime import timedelta

        if self.last_seen_at is None:
            return True
        ref = self.last_seen_at
        if getattr(ref, "tzinfo", None) is None:
            from datetime import timezone

            ref = ref.replace(tzinfo=timezone.utc)
        return (now - ref) >= timedelta(minutes=max(1, int(inactivity_minutes)))

    def touch(self, now, inactivity_minutes: int, absolute_cap) -> None:
        from datetime import timedelta

        self.last_seen_at = now
        sliding = now + timedelta(minutes=max(1, int(inactivity_minutes)))
        cap = absolute_cap
        if getattr(cap, "tzinfo", None) is None:
            from datetime import timezone

            cap = cap.replace(tzinfo=timezone.utc)
        self.expires_at = min(sliding, cap)

    def revoke(self, now, reason: str = "revoked") -> None:
        self.revoked_at = now
        self.revoke_reason = (reason or "revoked")[:120]


def as_utc(value):
    from datetime import timezone

    if value is None:
        return None
    return value if getattr(value, "tzinfo", None) is not None else value.replace(tzinfo=timezone.utc)


__all__ = ["LoginAttempt", "AuthSession", "as_utc"]
