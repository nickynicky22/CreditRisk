"""Étape 3.6.3 — notifications internes (dans l'application).

Règle d'envoi, volontairement simple et vérifiable :

* un dossier transmis pour revue ou validation prévient les superviseurs de
  son agence ;
* un dossier d'entreprise prévient aussi la direction PME ;
* l'auteur de l'action ne se notifie jamais lui-même.

Aucun nom de client, aucune pièce n'est recopiée dans le message.
"""
from __future__ import annotations

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app.models import InternalNotification, User

REVIEW_STATUSES = frozenset({"en_revue", "en_attente_validation"})


def notify_users(
    db: Session,
    user_ids,
    notification_type: str,
    title: str,
    message: str,
    link: str | None = None,
) -> int:
    """Crée une notification par destinataire. Retourne le nombre créé."""
    unique = {str(uid) for uid in user_ids if uid is not None}
    created = 0
    for user_id in unique:
        db.add(
            InternalNotification(
                user_id=user_id,
                notification_type=notification_type,
                title=title,
                message=message,
                link=link,
            )
        )
        created += 1
    return created


def _recipients(db: Session, application, customer):
    filters = []
    if getattr(application, "agency", None):
        filters.append(and_(User.role == "supervisor", User.agency == application.agency))
    if customer is not None and customer.client_type == "personne_morale":
        filters.append(User.role == "pme_director")
    if not filters:
        return []
    return (
        db.query(User)
        .filter(User.is_active.is_(True), or_(*filters))
        .all()
    )


def notify_application_transition(db: Session, application, customer, actor, to_status: str) -> int:
    """Notifie les rôles qui doivent agir après un changement de statut."""
    recipients = _recipients(db, application, customer)
    actor_id = getattr(actor, "id", None)
    user_ids = [user.id for user in recipients if str(user.id) != str(actor_id)]

    if to_status in REVIEW_STATUSES:
        title = "Dossier à valider"
        message = f"Un dossier attend votre validation (statut « {to_status} »)."
        notification_type = "dossier_a_valider"
    else:
        title = "Dossier mis à jour"
        message = f"Le statut d'un dossier est passé à « {to_status} »."
        notification_type = "dossier_mis_a_jour"

    return notify_users(
        db, user_ids, notification_type, title, message,
        link=f"/loans/{application.id}",
    )


def unread_count(db: Session, user_id) -> int:
    return (
        db.query(InternalNotification)
        .filter(InternalNotification.user_id == user_id, InternalNotification.read_at.is_(None))
        .count()
    )


__all__ = ["notify_users", "notify_application_transition", "unread_count"]
