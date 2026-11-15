"""Lot 5C — reporting, tableaux de bord par profil, exports mensuels, qualité des données."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.auth.access import READ_ONLY_ROLES, DIRECTION_ROLES, is_read_only_role
from app.auth.dependencies import get_current_user
from app.database import get_db
from app.models import User
from app.services.audit import write_audit_log
from app.services import reporting

router = APIRouter(prefix="/reporting", tags=["Reporting Lot 5C"])


def _deny_profile(user: User, profile: str):
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail=f"Accès refusé : votre rôle ne permet pas d'accéder au tableau de bord « {profile} ».",
    )


def _require_roles(user: User, roles: set[str], profile: str):
    if getattr(user, "role", None) not in roles:
        _deny_profile(user, profile)


@router.get("/profiles/analyst")
def profile_analyst(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_roles(current_user, {"analyst", "admin"}, "analyst")
    return reporting.dashboard_analyst(db, current_user)


@router.get("/profiles/supervisor")
def profile_supervisor(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_roles(current_user, {"supervisor", "admin"}, "responsable crédit")
    return reporting.dashboard_supervisor(db, current_user)


@router.get("/profiles/risques")
def profile_risques(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _require_roles(current_user, {"risques", "controle_interne", "auditor", "admin"}, "risques")
    return reporting.dashboard_risques(db, current_user)


@router.get("/profiles/direction")
def profile_direction(
    request: Request,
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_roles(current_user, {"direction", "admin"}, "direction")
    return reporting.dashboard_direction(db, current_user, month=month)


@router.get("/profiles/audit")
def profile_audit(
    request: Request,
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _require_roles(current_user, {"auditor", "controle_interne", "admin"}, "audit")
    return reporting.dashboard_audit(db, current_user, limit=limit)


@router.get("/data-quality")
def data_quality(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # accessible aux rôles de pilotage/contrôle ; direction reçoit agrégats sans nominatif
    allowed = {"analyst", "supervisor", "risques", "controle_interne", "auditor", "direction", "admin",
               "pme_director", "credit_committee", "compliance_officer"}
    _require_roles(current_user, allowed, "qualité des données")
    return reporting.data_quality(db, current_user)


def _export_allowed(user: User) -> bool:
    return getattr(user, "role", None) in {
        "analyst", "supervisor", "risques", "controle_interne", "auditor", "direction", "admin",
        "pme_director", "credit_committee", "compliance_officer",
    }


@router.get("/monthly-states")
def monthly_state(
    request: Request,
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not _export_allowed(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé.")
    return reporting.monthly_state(db, current_user, month=month)


@router.get("/monthly-states/export.xlsx")
def export_monthly_xlsx(
    request: Request,
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not _export_allowed(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé.")
    state = reporting.monthly_state(db, current_user, month=month)
    content = reporting.build_monthly_state_xlsx(state)
    write_audit_log(
        db,
        "reporting_monthly_state",
        current_user.id,
        "EXPORT",
        current_user.id,
        new_values={
            "resource": "monthly_state",
            "format": "xlsx",
            "month": state.get("month"),
            "role": current_user.role,
            "mention": state.get("export_mention"),
            "nominative_data": state.get("nominative_data"),
        },
    )
    db.commit()
    filename = f"etat-mensuel-{state.get('month','courant')}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/monthly-states/export.pdf")
def export_monthly_pdf(
    request: Request,
    month: str | None = Query(default=None, pattern=r"^\d{4}-\d{2}$"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not _export_allowed(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé.")
    state = reporting.monthly_state(db, current_user, month=month)
    content = reporting.build_monthly_state_pdf(state)
    write_audit_log(
        db,
        "reporting_monthly_state",
        current_user.id,
        "EXPORT",
        current_user.id,
        new_values={
            "resource": "monthly_state",
            "format": "pdf",
            "month": state.get("month"),
            "role": current_user.role,
            "mention": state.get("export_mention"),
            "nominative_data": state.get("nominative_data"),
        },
    )
    db.commit()
    filename = f"etat-mensuel-{state.get('month','courant')}.pdf"
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/_guard/mutation-check")
def mutation_guard_check(request: Request, current_user: User = Depends(get_current_user)):
    """Endpoint de contrôle : un rôle de lecture seule ne peut pas effectuer d'action de mutation."""
    if is_read_only_role(current_user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Accès refusé : rôle en lecture seule.")
    return {"ok": True}
