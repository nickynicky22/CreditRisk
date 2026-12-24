"""LOT 2C — versionnement, dérogations, refus et délégations.

Un seul routeur porte tous les endpoints 2C. Les contrats historiques
`/lot2c/version` restent exposés ; ils utilisent le même service persistant que
`/lot2c/versions`.
"""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.auth.access import ensure_application_access
from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models import DecisionRule, Derogation, LoanApplication, User
from app.schemas.lot2c import (
    DelegationCheck, DelegationOut, DerogationApproveIn, DerogationCreateIn,
    RefusCodeCheck, RefusCodeOut, RuleVersionApproveIn, RuleVersionCreateIn,
    VersionCreate, VersionOut,
)
from app.services import derogations as derogation_svc
from app.services import rule_versioning as versioning_svc
from app.services.lot2c_governance import DelegationEnforcement, RefusMotifs

router = APIRouter(prefix="/lot2c", tags=["Lot 2C Gouvernance"])


def _threshold(db: Session, rule_code: str, threshold: str | None) -> str:
    if threshold is not None:
        return threshold
    current = (
        db.query(DecisionRule)
        .filter(DecisionRule.rule_code == rule_code)
        .first()
    )
    if current is None or current.threshold_value is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "threshold_value est obligatoire : aucune règle existante ne "
                "permet de reprendre un seuil."
            ),
        )
    return str(current.threshold_value)


def _create_version(db: Session, user: User, payload: RuleVersionCreateIn):
    return versioning_svc.create_version(
        db,
        rule_code=payload.rule_code,
        version=payload.new_version,
        threshold_value=_threshold(db, payload.rule_code, payload.threshold_value),
        effective_date=payload.effect_date,
        user=user,
        label=payload.label,
        comparison_operator=payload.comparison_operator,
        is_blocking=payload.is_blocking,
        payload=payload.payload,
    )


def _history(rows) -> dict:
    return {
        "versions": [
            {
                "id": str(row.id),
                "version": row.version,
                "parent_version": row.parent_version,
                "status": row.status,
                "threshold_value": row.threshold_value,
                "author": row.author,
                "approver": row.approver,
                "effective_date": row.effective_date.isoformat(),
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ],
    }


@router.post("/version", response_model=VersionOut, status_code=status.HTTP_201_CREATED)
def create_rule_version(
    payload: VersionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Contrat historique : créer une version persistante."""
    row = _create_version(db, current_user, payload)
    return {
        "rule_code": row.rule_code,
        "new_version": row.version,
        "parent_version": row.parent_version,
        "effect_date": row.effective_date.isoformat(),
        "author": row.author,
        "approver": row.approver,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "is_editable": row.status == "en_attente",
        "modification_history": [],
    }


@router.post("/versions", status_code=status.HTTP_201_CREATED)
def create_version(
    payload: RuleVersionCreateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = _create_version(db, current_user, payload)
    return {
        "id": str(row.id),
        "rule_code": row.rule_code,
        "version": row.version,
        "parent_version": row.parent_version,
        "status": row.status,
        "author": row.author,
        "effective_date": row.effective_date.isoformat(),
        "threshold_value": row.threshold_value,
    }


@router.get("/version/{rule_code}")
@router.get("/versions/{rule_code}")
def get_rule_versions(
    rule_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = versioning_svc.list_versions(db, rule_code)
    return {"rule_code": rule_code, **_history(rows)}


@router.post("/versions/{version_id}/approve")
def approve_version(
    version_id: UUID,
    payload: RuleVersionApproveIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = versioning_svc.approve_version(db, version_id, current_user, payload.decision_reason)
    return {"id": str(row.id), "status": row.status, "approver": row.approver}


@router.post("/derogations", status_code=status.HTTP_201_CREATED)
def create_derogation(
    payload: DerogationCreateIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = derogation_svc.create_derogation(db, payload, current_user)
    return {
        "id": str(row.id),
        "status": row.status,
        "dti_before_percent": float(row.dti_before_percent),
        "dti_after_percent": float(row.dti_after_percent),
        "cap_percent": float(row.cap_percent),
    }


@router.get("/derogations/{application_id}")
def list_derogations(
    application_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if application is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable.")
    ensure_application_access(current_user, application, request)
    rows = (
        db.query(Derogation)
        .filter(Derogation.loan_application_id == application_id)
        .order_by(Derogation.requested_at.desc())
        .all()
    )
    return {
        "application_id": str(application_id),
        "derogations": [
            {
                "id": str(row.id),
                "rule_code": row.rule_code,
                "status": row.status,
                "reason": row.reason,
                "dti_before_percent": float(row.dti_before_percent),
                "dti_after_percent": float(row.dti_after_percent),
                "cap_percent": float(row.cap_percent),
            }
            for row in rows
        ],
    }


@router.post("/derogations/{derogation_id}/approve")
def approve_derogation(
    derogation_id: UUID,
    payload: DerogationApproveIn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = derogation_svc.approve_derogation(db, derogation_id, current_user, payload.decision_reason)
    return {"id": str(row.id), "status": row.status}


@router.post("/refus-code", response_model=RefusCodeOut)
def validate_refus_code(payload: RefusCodeCheck, current_user: User = Depends(get_current_user)):
    """Valider qu'un code de refus est l'un des 14 codes codifiés."""
    if not RefusMotifs.validate_refus_code(payload.code):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Code de refus invalide. Codes valides: R01-R14",
        )
    return {
        "code": payload.code,
        "motif": RefusMotifs.get_motif_label(payload.code),
        "valid": True,
    }


@router.post("/delegation/check", response_model=DelegationOut)
def check_delegation_endpoint(
    payload: DelegationCheck,
    current_user: User = Depends(get_current_user),
):
    allowed, reason, delegation_role = DelegationEnforcement.check_delegation(
        role=current_user.role,
        amount_fcfa=payload.amount_fcfa,
        current_user_role=current_user.role,
    )
    return {
        "allowed": allowed,
        "reason": reason,
        "delegation_role": delegation_role,
        "user_role": current_user.role,
    }
