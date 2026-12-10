"""Étape 3.6.3 — notification interne, propre à un compte.

Une notification n'est pas une donnée métier : elle indique qu'un dossier
attend une action. Le contenu ne recopie ni identité ni pièce.
"""
from sqlalchemy import (
    BigInteger, Column, DateTime, ForeignKey, Index, Integer, String, Text, func,
)
from sqlalchemy.dialects.postgresql import UUID

from app.database import Base


class InternalNotification(Base):
    __tablename__ = "internal_notifications"

    id = Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    notification_type = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    link = Column(String(255), nullable=True)
    read_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_internal_notifications_user_unread", "user_id", "read_at", "created_at"),
    )


__all__ = ["InternalNotification"]
