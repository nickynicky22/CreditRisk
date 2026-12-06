import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.decision import CreditDecision
from app.services.audit import write_audit_log

logger = logging.getLogger(__name__)

def send_decision_notification(db: Session, decision_id: UUID, email: str, current_user_id: UUID | None = None) -> None:
    """Enregistre la date d’envoi et crée un audit entry.

    Dans un vrai projet, cet appel déclencherait un service d’envoi d’e‑mail.
    Ici on se contente de logger et de mettre à jour le champ.
    """
    decision = db.get(CreditDecision, decision_id)
    if not decision:
        raise ValueError(f"Decision {decision_id} not found")
    # Simuler l’envoi (log only)
    logger.info("Sending decision %s to %s", decision_id, email)
    decision.notification_sent_at = datetime.utcnow()
    db.add(decision)
    write_audit_log(
        db,
        "credit_decisions",
        decision.id,
        "NOTIFY_DECISION",
        current_user_id,
        new_values={"notification_sent_at": decision.notification_sent_at},
        request_id=None,
    )
    db.commit()
