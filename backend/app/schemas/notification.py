"""Schémas des notifications internes (étape 3.6.3)."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    notification_type: str
    title: str
    message: str
    link: str | None = None
    read_at: datetime | None = None
    created_at: datetime
