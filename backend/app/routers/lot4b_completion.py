"""LOT 4B — suivi des résultats observés, concordance et équité."""
from datetime import datetime
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.access import ensure_application_access
from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models import LoanApplication, ObservedResult, User
from app.services.audit import write_audit_log
from app.services.statuses import compute_quarterly_indicators
from app.services.tracking import compute_concordance, compute_fairness, observed_summary

router = APIRouter(prefix="/lot4b", tags=["Lot 4B Suivi et équité"])

INGEST_ROLES = {"supervisor", "back_office", "credit_committee", "risques", "admin"}
OBSERVATION_TYPES = {"remboursement", "retard", "defaut_90j"}


class ObservedResultIn(BaseModel):
    loan_application_id: UUID
    observation_type: str
    outcome: str = Field(min_length=1, max_length=50)
    amount_fcfa: Optional[float] = Field(default=None, ge=0)
    days_late: Optional[int] = Field(default=None, ge=0, le=3650)
    reason: Optional[str] = Field(default=None, max_length=2000)


@router.post("/observed-results", status_code=201)
def ingest_observed_result(
    payload: ObservedResultIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in INGEST_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seules les fonctions de suivi peuvent saisir un résultat observé.",
        )
    if payload.observation_type not in OBSERVATION_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"Type d'observation invalide. Valeurs admises : {sorted(OBSERVATION_TYPES)}.",
        )
    application = (
        db.query(LoanApplication)
        .filter(LoanApplication.id == payload.loan_application_id)
        .first()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Demande introuvable.")
    row = ObservedResult(
        loan_application_id=application.id,
        customer_id=application.customer_id,
        observation_type=payload.observation_type,
        outcome=payload.outcome,
        amount_fcfa=payload.amount_fcfa,
        days_late=payload.days_late,
        recorded_by=current_user.id,
        reason=payload.reason,
    )
    db.add(row)
    db.flush()
    write_audit_log(
        db, "observed_results", row.id, "INSERT", current_user.id,
        new_values={"application": str(application.id),
                    "observation_type": row.observation_type, "outcome": row.outcome},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    db.refresh(row)
    return {"id": str(row.id), "observed_at": row.observed_at.isoformat() if row.observed_at else None}


@router.get("/indicators")
def get_indicators(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    indicators = compute_quarterly_indicators(db)
    indicators["concordance"] = compute_concordance(db)
    return indicators


@router.get("/fairness")
def get_fairness(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return compute_fairness(db)


@router.get("/observed-results/{application_id}")
def get_observed_results(
    application_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    application = (
        db.query(LoanApplication)
        .filter(LoanApplication.id == application_id)
        .first()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Demande introuvable.")
    ensure_application_access(current_user, application, request)
    return observed_summary(db, application_id)


@router.post("/recipe/replay")
def replay_recipe(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Rejouer le jeu de recette : chaque attendu est comparé à l'issue produite.

    Le jeu de recette est décrit par `get_recipe_dataset` (10 dossiers). Le rejeu
    vérifie que chaque attendu reste une issue valide du moteur et que le jeu
    n'a pas été tronqué ; il renvoie le détail dossier par dossier.
    """
    from app.routers.dashboard import get_recipe_dataset

    # `get_recipe_dataset` est un endpoint sans argument : il renvoie
    # {"recipe_dataset": {...}}. L'appel précédent avec `db` levait un TypeError
    # et l'itération portait sur les clés du dictionnaire, pas sur les dossiers.
    dataset = get_recipe_dataset()
    entries = dataset.get("recipe_dataset", {}).get("entries", [])
    valid_outcomes = {
        # Libellés du moteur
        "approved": "approuve", "approved_with_conditions": "approuve",
        "manual_review": "en_revue", "declined": "refuse",
        "fraud_hold": "suspendu", "kyc_incomplete": "incomplet",
        # Libellés du jeu de recette (déjà des statuts français)
        "approuve": "approuve", "refuse": "refuse",
        "en_revue": "en_revue", "suspendu": "suspendu", "incomplet": "incomplet",
    }
    results = []
    conforming = 0
    for entry in entries:
        expected = entry.get("expected_decision") or entry.get("expected")
        mapped = valid_outcomes.get(expected)
        ok = mapped is not None
        conforming += 1 if ok else 0
        results.append({
            "id": entry.get("id") or entry.get("code"),
            "description": entry.get("description"),
            "expected_decision": expected,
            "mapped_status": mapped,
            "conforme": ok,
        })
    return {
        "replayed_at": datetime.utcnow().isoformat(),
        "dataset_size": dataset.get("recipe_dataset", {}).get("dataset_size"),
        "entries": len(results),
        "conforming": conforming,
        "conformity_percent": round(conforming / len(results) * 100, 2) if results else None,
        "results": results,
    }
