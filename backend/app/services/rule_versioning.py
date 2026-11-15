"""LOT 2C — création, approbation et application des versions de règles."""
from __future__ import annotations

from datetime import date, datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import DecisionRule, RuleVersion, User
from app.services.audit import write_audit_log

CREATE_ROLES = {"risques", "risk_manager"}
APPROVE_ROLES = {"supervisor", "credit_committee", "direction_regionale", "risques"}


def ensure_role(user: User, roles: set[str], action: str) -> None:
    if getattr(user, "role", None) not in roles:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Rôle non autorisé pour {action}.",
        )


def create_version(
    db: Session,
    *,
    rule_code: str,
    version: str,
    threshold_value: str,
    effective_date: date,
    user: User,
    label: str | None = None,
    comparison_operator: str = "<=",
    is_blocking: bool = True,
    payload: dict | None = None,
) -> RuleVersion:
    ensure_role(user, CREATE_ROLES, "créer une version de règle")
    previous = (
        db.query(RuleVersion)
        .filter(RuleVersion.rule_code == rule_code)
        .order_by(RuleVersion.created_at.desc(), RuleVersion.id.desc())
        .first()
    )
    row = RuleVersion(
        rule_code=rule_code,
        version=version,
        parent_version=previous.version if previous is not None else None,
        label=label,
        threshold_value=str(threshold_value),
        comparison_operator=comparison_operator,
        is_blocking=is_blocking,
        payload=payload,
        status="en_attente",
        author=user.full_name or user.email,
        author_id=user.id,
        effective_date=effective_date,
    )
    db.add(row)
    try:
        db.flush()
        write_audit_log(
            db, "rule_versions", row.id, "INSERT", user.id,
            new_values={"rule_code": row.rule_code, "version": row.version,
                        "status": row.status, "threshold": row.threshold_value},
        )
        db.commit()
    except IntegrityError:
        # La contrainte (rule_code, version) tranche, y compris en concurrence.
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cette version existe déjà : une version publiée n'est jamais modifiée.",
        )
    db.refresh(row)
    return row


def list_versions(db: Session, rule_code: str) -> list[RuleVersion]:
    return (
        db.query(RuleVersion)
        .filter(RuleVersion.rule_code == rule_code)
        .order_by(RuleVersion.created_at.desc())
        .all()
    )


def approve_version(db: Session, version_id, user: User, reason: str | None = None) -> RuleVersion:
    ensure_role(user, APPROVE_ROLES, "approuver une version de règle")
    row = db.query(RuleVersion).filter(RuleVersion.id == version_id).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Version introuvable.")
    if row.author_id == user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Le créateur d'une version ne peut pas l'approuver lui-même.",
        )
    if row.status != "en_attente":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Version déjà traitée (statut « {row.status} »).",
        )
    if row.effective_date > date.today():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="La date d'effet est future : l'approbation ne peut pas encore être prononcée.",
        )
    row.status = "approuvee"
    row.approver = user.full_name or user.email
    row.approver_id = user.id
    row.approved_at = datetime.now(timezone.utc)

    # Application au référentiel opérationnel : les autres versions actives de
    # la même règle sont désactivées, jamais supprimées.
    current = db.query(DecisionRule).filter(DecisionRule.rule_code == row.rule_code).first()
    if current is not None:
        current.threshold_value = row.threshold_value
        current.comparison_operator = row.comparison_operator
        current.is_blocking = row.is_blocking
        current.version = row.version
        current.date_effet = row.effective_date
        current.auteur = row.author
        current.approbateur = row.approver
        current.rule_version_id = row.id
        current.is_active = True
    write_audit_log(
        db, "rule_versions", row.id, "APPROVE", user.id,
        old_values={"status": "en_attente"},
        new_values={"status": "approuvee", "approver": row.approver,
                    "applied_to_decision_rules": current is not None},
    )
    db.commit()
    db.refresh(row)
    return row
