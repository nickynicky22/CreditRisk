"""LOT 2D — co-emprunteur et caution d'un dossier de crédit."""
from decimal import Decimal
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.access import ensure_application_access
from app.auth.dependencies import get_current_user, require_write_role
from app.database import get_db
from app.models import CoBorrower, Guarantor, LoanApplication, User
from app.services.audit import write_audit_log

router = APIRouter(prefix="/loans/{application_id}/participants", tags=["Lot 2D Participants"])


class ParticipantIn(BaseModel):
    role: str = Field(pattern="^(co_emprunteur|caution)$")
    full_name: str = Field(min_length=2, max_length=255)
    national_id_number: Optional[str] = Field(default=None, max_length=80)
    monthly_income_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    employment_status: Optional[str] = Field(default=None, max_length=30)
    employment_seniority_months: Optional[int] = Field(default=None, ge=0)
    monthly_charges_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    debt_level_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    relationship_to_borrower: Optional[str] = Field(default=None, max_length=100)


def _application(db: Session, application_id: UUID) -> LoanApplication:
    application = (
        db.query(LoanApplication)
        .filter(LoanApplication.id == application_id)
        .first()
    )
    if application is None:
        raise HTTPException(status_code=404, detail="Demande introuvable.")
    return application


@router.post("", status_code=201, dependencies=[Depends(require_write_role)])
def add_participant(
    application_id: UUID,
    payload: ParticipantIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    application = _application(db, application_id)
    ensure_application_access(current_user, application, request)
    values = payload.model_dump(exclude={"role"})
    if payload.role == "co_emprunteur":
        row = CoBorrower(loan_application_id=application.id, customer_id=application.customer_id, **values)
    else:
        row = Guarantor(loan_application_id=application.id, customer_id=application.customer_id, **values)
    db.add(row)
    db.flush()
    write_audit_log(
        db, "participants", row.id, "INSERT", current_user.id,
        new_values={"application": str(application.id), "role": payload.role,
                    "full_name": payload.full_name},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    return {"id": str(row.id), "role": payload.role, "full_name": row.full_name}


@router.get("")
def list_participants(
    application_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    application = _application(db, application_id)
    ensure_application_access(current_user, application, request)
    co_borrowers = (
        db.query(CoBorrower)
        .filter(CoBorrower.loan_application_id == application.id)
        .all()
    )
    guarantors = (
        db.query(Guarantor)
        .filter(Guarantor.loan_application_id == application.id)
        .all()
    )
    return {
        "application_id": str(application.id),
        "co_borrowers": [
            {"id": str(row.id), "full_name": row.full_name,
             "monthly_income_fcfa": float(row.monthly_income_fcfa) if row.monthly_income_fcfa else None}
            for row in co_borrowers
        ],
        "guarantors": [
            {"id": str(row.id), "full_name": row.full_name,
             "monthly_income_fcfa": float(row.monthly_income_fcfa) if row.monthly_income_fcfa else None}
            for row in guarantors
        ],
    }
