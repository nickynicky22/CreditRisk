"""LOT 2E — trace persistée de la notification de décision au client.

La notification elle-même (courrier, SMS, email) reste un canal d'exploitation.
Ce module garantit que l'application conserve la preuve de son déclenchement,
dans le journal d'audit chaîné, avec l'horodatage et le type de notification.
"""
from datetime import datetime, timezone

from app.services.audit import write_audit_log


def record_client_notification(
    db,
    application,
    notification_type: str,
    content: str,
    user,
    request_id: str | None = None,
):
    """Écrit une entrée ``CLIENT_NOTIFICATION`` pour un dossier.

    Aucune donnée d'identité n'est recopiée : seuls le dossier, le type de
    notification, le contenu et l'horodatage sont conservés.
    """
    now = datetime.now(timezone.utc)
    return write_audit_log(
        db,
        "loan_applications",
        application.id,
        "CLIENT_NOTIFICATION",
        getattr(user, "id", None),
        new_values={
            "application_id": str(application.id),
            "notification_type": notification_type,
            "contenu": content,
            "notification_at": now.isoformat(),
            "delai_48h": "sous 48 heures",
        },
        request_id=request_id,
    )
