"""
Rôles applicatifs (LOT 1) :
  admin              - gère les comptes, ne lit pas le contenu des dossiers
  analyst            - chargé de clientèle : crée/instruit ses dossiers
  supervisor         - valide les dossiers de son agence
  pme_director       - direction PME : seconde validation des dossiers d'entreprise
  credit_committee   - valide les dossiers en revue manuelle (Partie 27.3)
  back_office        - saisit le suivi de remboursement dans son périmètre
  compliance_officer - traite les alertes KYC/LBC-FT (Partie 21)
  auditor            - lecture seule, jamais d'écriture
"""
from uuid import UUID

from fastapi import Cookie, Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth.access import log_access_denied
from app.auth.security import decode_access_token
from app.config import settings
from app.database import get_db
from app.models import User
from app.services.sessions import get_active_session, validate_session

# auto_error=False : l'absence d'en-tête Authorization n'est pas une erreur en soi,
# car le jeton est normalement porté par le cookie de session.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def get_current_user(
    request: Request,
    token: str | None = Depends(oauth2_scheme),
    session_token: str | None = Cookie(default=None, alias=settings.session_cookie_name),
    db: Session = Depends(get_db),
) -> User:
    """Authentifie la requête par le cookie de session (LOT 1), avec repli sur
    l'en-tête `Authorization: Bearer` pour les clients d'API scriptés."""
    # Un en-tête Authorization explicite prime sur le cookie : c'est ce qui permet
    # à un client scripté (ou à un test) d'épingler une identité précise. Le
    # navigateur, lui, n'envoie que le cookie.
    # Mode démonstration : session de démo valide (cookie opaque vérifié côté
    # serveur par le middleware) -> compte fictif « analyst » du schéma de démo.
    # Aucun rôle privilégié n'est jamais accordé par cette voie.
    if getattr(request.state, "demo_session", None) is not None:
        from app.demo.service import DEMO_USER_ID, DEMO_USER_ROLE

        demo_user = db.query(User).filter(User.id == DEMO_USER_ID).first()
        if demo_user is None or not demo_user.is_active or demo_user.role != DEMO_USER_ROLE:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session de démonstration invalide.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        # Attributs lus par UserOut (schéma de réponse) : jamais stockés en base.
        demo_user.is_demo = True
        demo_user.demo_mode = request.state.demo_session.mode
        demo_user.demo_expires_at = request.state.demo_session.expires_at
        return demo_user
    if getattr(request.state, "demo_expired", False):
        from app.demo.service import DEMO_EXPIRED_DETAIL

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=DEMO_EXPIRED_DETAIL,
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = token or session_token
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Impossible de valider les identifiants",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if not token:
        # Aucun cookie ni en-tête : 401 propre, sans tenter de décoder « None ».
        raise credentials_exception
    payload = decode_access_token(token)
    if payload is None:
        raise credentials_exception
    # LOT 5B — un jeton de défi MFA ne donne pas accès aux ressources.
    if payload.get("scope") == "mfa":
        raise credentials_exception
    user_id = payload.get("sub")
    if user_id is None:
        raise credentials_exception
    user = db.query(User).filter(User.id == UUID(user_id)).first()
    if user is None or not user.is_active:
        raise credentials_exception
    # LOT 5B — session serveur : expiration par inactivité (15 min) et révocation.
    session_id = payload.get("jti") or payload.get("sid")
    if session_id:
        try:
            session = get_active_session(db, session_id)
            validate_session(db, session, touch=True)
            db.commit()
        except HTTPException:
            try:
                db.rollback()
            except Exception:
                pass
            raise
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass
            raise credentials_exception
        # Cohérence : la session doit appartenir à l'utilisateur du jeton.
        if session is not None and str(session.user_id) != str(user.id):
            raise credentials_exception
    return user


def require_write_role(current_user: User = Depends(get_current_user)) -> User:
    """Création/instruction de dossiers : chargés de clientèle uniquement.

    LOT 1.A — l'administrateur est retiré : il gère les comptes, il ne saisit ni
    ne consulte un dossier de crédit.
    """
    if current_user.role != "analyst":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès en écriture refusé : la saisie est réservée aux chargés de clientèle.",
        )
    return current_user


def require_committee_role(current_user: User = Depends(get_current_user)) -> User:
    """Validation des dossiers en revue manuelle : admin + credit_committee."""
    if current_user.role not in ("admin", "credit_committee"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Réservé au comité de crédit")
    return current_user


def require_decision_role(
    request: Request, current_user: User = Depends(get_current_user)
) -> User:
    """Validation finale d'un dossier de crédit : rôles de DECISION_ROLES."""
    from app.auth.access import configured_decision_roles

    if current_user.role not in configured_decision_roles():
        log_access_denied(
            current_user, "loan_application_decision", None, "role_non_decisionnaire", request
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Réservé aux rôles habilités à prononcer une décision de crédit.",
        )
    return current_user


def require_repayment_role(
    request: Request, current_user: User = Depends(get_current_user)
) -> User:
    """LOT 1.C — seul un rôle habilité peut modifier le suivi de remboursement."""
    from app.auth.access import configured_repayment_roles

    if current_user.role not in configured_repayment_roles():
        log_access_denied(
            current_user, "loan_repayment_tracking", None, "role_non_habilite", request
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès refusé : votre rôle ne permet pas de modifier le suivi de remboursement.",
        )
    return current_user


def require_compliance_role(current_user: User = Depends(get_current_user)) -> User:
    """Traitement des alertes KYC/LBC-FT : admin + compliance_officer."""
    if current_user.role not in ("admin", "compliance_officer"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Réservé à la conformité")
    return current_user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Gestion des comptes : administrateur uniquement."""
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Réservé aux administrateurs")
    return current_user


__all__ = [
    "get_current_user",
    "require_write_role",
    "require_committee_role",
    "require_decision_role",
    "require_repayment_role",
    "require_compliance_role",
    "require_admin",
    "oauth2_scheme",
]
