import logging
from datetime import datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.decision import CreditDecision
from app.services.audit import write_audit_log

logger = logging.getLogger(__name__)

def check_overdue_decisions(db: Session) -> None:
    """Vérifie les décisions dont la deadline est passée sans notification.

    Crée une alerte (`Alert`) et écrit un audit entry `ALERT_DEADLINE`.
    """
    now = datetime.utcnow()
    overdue = (
        db.query(CreditDecision)
        .filter(CreditDecision.deadline.isnot(None))
        .filter(CreditDecision.deadline < now)
        .filter(CreditDecision.notification_sent_at.is_(None))
        .all()
    )
    for decision in overdue:
        from app.models.alert import Alert
        alert = Alert(
            decision_id=decision.id,
            message="Decision not notified before deadline",
            severity="high",
        )
        db.add(alert)
        write_audit_log(
            db,
            "alerts",
            alert.id,
            "ALERT_DEADLINE",
            None,
            new_values={"decision_id": str(decision.id)},
            request_id=None,
        )
    db.commit()
