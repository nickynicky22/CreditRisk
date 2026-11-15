from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.pagination import Page, apply_page, page_params, set_page_headers
from app.schemas.user import UserCreateByAdmin, UserOut
from app.auth.dependencies import require_admin
from app.auth.security import hash_password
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
