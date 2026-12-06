from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.pagination import Page, apply_page, page_params, set_page_headers
from app.schemas.user import UserCreateByAdmin, UserOut, UserUpdateByAdmin
from app.auth.dependencies import require_admin
from app.auth.security import hash_password
from app.services.audit import write_audit_log
from app.services.password_policy import validate_password_strength

router = APIRouter(prefix="/users", tags=["Utilisateurs (admin)"])


@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def create_user(payload: UserCreateByAdmin, db: Session = Depends(get_db)):
    """Seul un admin peut créer un compte admin, credit_committee ou compliance_officer.
    L'auto-inscription publique (/auth/register) crée toujours un simple 'analyst'."""
    if payload.role in ("supervisor", "back_office") and not (payload.agency or "").strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Une agence est obligatoire pour un rôle à périmètre d'agence.",
        )
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cet email est déjà enregistré")
    validate_password_strength(payload.password)
    user = User(email=payload.email, password_hash=hash_password(payload.password),
                full_name=payload.full_name, role=payload.role, agency=payload.agency)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("", response_model=list[UserOut], dependencies=[Depends(require_admin)])
def list_users(response: Response, page: Page = Depends(page_params), db: Session = Depends(get_db)):
    """Comptes de la plateforme, paginés (LOT 5).

    Le tri est déterministe (date de création puis identifiant) : sans lui, deux
    pages consécutives pourraient répéter ou omettre une ligne.
    """
    query = db.query(User).order_by(User.created_at.desc(), User.id.desc())
    rows, total = apply_page(query, page)
    set_page_headers(response, page, total)
    return rows


@router.patch("/{user_id}", response_model=UserOut)
def update_user(
    user_id: UUID,
    payload: UserUpdateByAdmin,
    request: Request,
    current_admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Modifie le rôle, l'agence ou l'état actif d'un compte (admin uniquement)."""
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable.")

    if payload.is_active is False and target.id == current_admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Un administrateur ne peut pas désactiver son propre compte.",
        )

    new_role = payload.role if payload.role is not None else target.role
    new_agency = payload.agency if payload.agency is not None else target.agency
    if new_role in ("supervisor", "back_office") and not (new_agency or "").strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Une agence est obligatoire pour un rôle à périmètre d'agence.",
        )

    old_values = {"role": target.role, "agency": target.agency, "is_active": target.is_active}
    if payload.role is not None:
        target.role = payload.role
    if payload.agency is not None:
        target.agency = payload.agency.strip() or None
    if payload.is_active is not None:
        target.is_active = payload.is_active

    new_values = {"role": target.role, "agency": target.agency, "is_active": target.is_active}
    write_audit_log(
        db,
        "users",
        target.id,
        "UPDATE_USER",
        current_admin.id,
        old_values=old_values,
        new_values=new_values,
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    db.refresh(target)
    return target
