"""Étape 3.6.3 — API des notifications internes.

Chaque compte ne voit et ne marque que ses propres notifications.
"""
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models import InternalNotification, User
from app.pagination import Page, apply_page, page_params, set_page_headers
from app.schemas.notification import NotificationOut

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationOut])
def list_notifications(
    response: Response,
    unread_only: bool = False,
    page: Page = Depends(page_params),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(InternalNotification).filter(InternalNotification.user_id == current_user.id)
    if unread_only:
        query = query.filter(InternalNotification.read_at.is_(None))
    query = query.order_by(InternalNotification.created_at.desc(), InternalNotification.id.desc())
    rows, total = apply_page(query, page)
    set_page_headers(response, page, total)
    return rows


@router.get("/unread-count")
def get_unread_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total = (
        db.query(InternalNotification)
        .filter(
            InternalNotification.user_id == current_user.id,
            InternalNotification.read_at.is_(None),
        )
        .count()
    )
    return {"unread": total}


@router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = (
        db.query(InternalNotification)
        .filter(
            InternalNotification.id == notification_id,
            InternalNotification.user_id == current_user.id,
        )
        .first()
    )
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification introuvable.")
    if row.read_at is None:
        row.read_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(row)
    return row


@router.post("/read-all")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)
    changed = (
        db.query(InternalNotification)
        .filter(
            InternalNotification.user_id == current_user.id,
            InternalNotification.read_at.is_(None),
        )
        .update({InternalNotification.read_at: now}, synchronize_session=False)
    )
    db.commit()
    return {"status": "ok", "updated": changed}
