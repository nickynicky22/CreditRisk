"""LOT 2C — dérogations encadrées.

Une dérogation ne peut jamais dépasser 10 points de DTI, exige un motif écrit
et ne peut pas être approuvée par son demandeur. Un dossier non conforme au
plafond d'usure ne peut faire l'objet d'aucune dérogation d'approbation.
"""
from __future__ import annotations

from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import AffordabilityAssessment, Derogation, LoanApplication, User
from app.services.audit import write_audit_log

MAX_DEROGATION_POINTS = Decimal("10")
REQUEST_ROLES = {
    "charge_clientelle", "analyste", "analyst", "directeur_agence", "supervisor",
    "pme_director", "credit_committee", "risques",
}
APPROVE_ROLES = {"supervisor", "direction_regionale", "credit_committee", "risques"}


def validate_envelope(dti_before: Decimal, dti_after: Decimal) -> None:
    """Contrôle pur, testable sans base : plafond de 10 points."""
    dti_before = Decimal(str(dti_before))
    dti_after = Decimal(str(dti_after))
    if dti_after < dti_before:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Le DTI après dérogation ne peut pas être inférieur au DTI initial.",
        )
    if dti_after - dti_before > MAX_DEROGATION_POINTS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"Dérogation refusée : {dti_after - dti_before} points demandés, "
                f"plafond {MAX_DEROGATION_POINTS} points de DTI."
            ),
        )


def create_derogation(db: Session, payload, user: User) -> Derogation:
    if user.role not in REQUEST_ROLES:
        raise HTTPException(status_code=403, detail="Rôle non autorisé à demander une dérogation.")
    application = (
        db.query(LoanApplication)
        .filter(LoanApplication.id == payload.loan_application_id)
        .first()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Demande introuvable.")
    if application.status not in ("en_revue", "en_analyse", "en_attente_validation"):
        raise HTTPException(
            status_code=409,
            detail=f"Dérogation impossible depuis le statut « {application.status} ».",
        )
    if len((payload.reason or "").strip()) < 20:
        raise HTTPException(
            status_code=422,
            detail="Le motif de dérogation doit être écrit et comporter au moins 20 caractères.",
        )
    assessment = (
        db.query(AffordabilityAssessment)
        .filter(AffordabilityAssessment.loan_application_id == application.id)
        .first()
    )
    if assessment is None or assessment.dti_ratio is None:
        raise HTTPException(
            status_code=422,
            detail="DTI initial indisponible : la dérogation ne peut pas être calculée.",
        )
    dti_before = Decimal(str(assessment.dti_ratio))
    if dti_before <= 1:
        dti_before *= 100
    dti_after = Decimal(str(payload.dti_after_percent))
    validate_envelope(dti_before, dti_after)

    row = Derogation(
        loan_application_id=application.id,
        customer_id=application.customer_id,
        rule_code=payload.rule_code,
        reason=payload.reason.strip(),
        dti_before_percent=dti_before,
        dti_after_percent=dti_after,
        cap_percent=MAX_DEROGATION_POINTS,
        status="en_attente",
        requested_by=user.id,
        requested_by_role=user.role,
    )
    db.add(row)
    db.flush()
    write_audit_log(
        db, "derogations", row.id, "INSERT", user.id,
        new_values={"application": str(application.id), "rule_code": row.rule_code,
                    "dti_before": float(dti_before), "dti_after": float(dti_after)},
    )
    db.commit()
    db.refresh(row)
    return row


def approve_derogation(db: Session, derogation_id, user: User, reason: str | None = None) -> Derogation:
    if user.role not in APPROVE_ROLES:
        raise HTTPException(status_code=403, detail="Rôle non autorisé à approuver une dérogation.")
    row = db.query(Derogation).filter(Derogation.id == derogation_id).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Dérogation introuvable.")
    if row.requested_by == user.id:
        raise HTTPException(
            status_code=403,
            detail="Séparation des tâches : le demandeur ne peut pas approuver sa dérogation.",
        )
    if row.status != "en_attente":
        raise HTTPException(status_code=409, detail=f"Dérogation déjà traitée ({row.status}).")
    validate_envelope(row.dti_before_percent, row.dti_after_percent)
    application = db.query(LoanApplication).filter(LoanApplication.id == row.loan_application_id).first()
    if application is not None and application.usury_rate_compliant is False:
        raise HTTPException(
            status_code=409,
            detail="Dérogation refusée : un dossier non conforme au plafond d'usure ne peut pas être approuvé.",
        )
    row.status = "approuvee"
    row.approved_by = user.id
    from datetime import datetime, timezone
    row.approved_at = datetime.now(timezone.utc)
    row.decision_reason = reason
    write_audit_log(
        db, "derogations", row.id, "APPROVE", user.id,
        old_values={"status": "en_attente"}, new_values={"status": "approuvee"},
    )
    db.commit()
    db.refresh(row)
    return row
