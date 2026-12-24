import logging
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.demo.guards import deny_in_demo
from app.auth.security import create_access_token, decode_access_token, hash_password, verify_password
from app.config import settings
from app.database import get_db
from app.models import User
from app.observability import account_ref
from app.schemas.user import (
    MfaChallengeIn,
    MfaConfirmIn,
    MfaEnrollOut,
    PasswordChangeIn,
    ProfileUpdateIn,
    SessionRevokeIn,
    SsoGroupMappingIn,
    Token,
    UserOut,
    UserRegister,
)
from app.services import login_protection, rate_limit, sso
from app.services.audit import write_audit_log
from app.services.mfa import (
    check_mfa_throttle,
    generate_totp_secret,
    is_privileged_role,
    provisioning_uri,
    record_mfa_failure,
    reset_mfa_failures,
    verify_totp,
)
from app.services.password_policy import validate_password_strength
from app.services.sessions import (
    clear_session_cookie,
    create_session,
    get_active_session,
    revoke_all_user_sessions,
    revoke_session,
    set_session_cookie,
    validate_session,
)

logger = logging.getLogger("creditrisk.auth")

router = APIRouter(prefix="/auth", tags=["Authentification"])

# Message unique : il ne doit jamais permettre de distinguer « compte inconnu »,
# « mot de passe faux » ou « compte verrouillé » d'un compte existant.
_INVALID_CREDENTIALS = "Email ou mot de passe incorrect"
_dummy_hash_cache: list[str] = []


def _dummy_hash() -> str:
    if not _dummy_hash_cache:
        _dummy_hash_cache.append(hash_password("mot-de-passe-factice-de-reference-lot5b"))
    return _dummy_hash_cache[0]


def _request_id(request: Request | None) -> str | None:
    return getattr(request.state, "request_id", None) if request else None


def _local_login_allowed() -> bool:
    return bool(getattr(settings, "local_login_enabled", True))


def _mfa_challenge_token(user: User) -> str:
    minutes = max(1, int(getattr(settings, "mfa_challenge_minutes", 5) or 5))
    return create_access_token(
        subject=str(user.id),
        role=user.role,
        scope="mfa",
        expires_minutes=minutes,
    )


def _complete_login(
    db: Session, response: Response, user: User, request: Request, method: str
) -> Token:
    session, token = create_session(db, user, request)
    set_session_cookie(response, token)
    write_audit_log(
        db,
        "auth_sessions",
        session.id,
        "LOGIN",
        user.id,
        new_values={"method": method, "role": user.role},
        request_id=_request_id(request),
    )
    db.commit()
    return Token(role=user.role, message="Authentification réussie")


def _require_mfa_challenge_or_session(
    db: Session, response: Response, user: User, request: Request, method: str
):
    if is_privileged_role(user.role):
        if user.mfa_enabled and user.totp_secret:
            challenge = _mfa_challenge_token(user)
            return Token(
                token_type="mfa",
                role=user.role,
                mfa_required=True,
                mfa_challenge=challenge,
                message="Double authentification requise pour ce rôle privilégié.",
            )
        # Rôle privilégié sans MFA enrôlée : on exige l'enrôlement via un défi.
        challenge = _mfa_challenge_token(user)
        return Token(
            token_type="mfa",
            role=user.role,
            mfa_required=True,
            mfa_challenge=challenge,
            message="Enrôlement de la double authentification requis pour ce rôle privilégié.",
        )
    return _complete_login(db, response, user, request, method)


@router.post("/register", status_code=status.HTTP_202_ACCEPTED)
def register(request: Request, payload: UserRegister, db: Session = Depends(get_db)):
    """Inscription publique. La réponse est identique que l'email existe déjà ou
    non, pour ne pas permettre d'énumérer les comptes."""
    rate_limit.enforce(request, "auth_register", limit=5, window_seconds=60)
    if not _local_login_allowed():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La création de compte local est désactivée.",
        )
    validate_password_strength(payload.password)
    existing = db.query(User).filter(func.lower(User.email) == payload.email.lower()).first()
    if existing is None:
        user = User(
            email=payload.email.lower(),
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            role="analyst",
        )
        db.add(user)
        db.commit()
    else:
        # Même coût de calcul pour ne pas révéler l'existence du compte.
        hash_password(payload.password)
    return {"status": "accepted", "message": "Demande d'inscription prise en compte."}


@router.post("/login", response_model=Token)
async def login(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> Token:
    rate_limit.enforce(request, "auth_login", limit=30, window_seconds=60)
    if not _local_login_allowed():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="La connexion locale est désactivée. Utilisez le fournisseur d'identité de l'entreprise.",
        )
    # Detect payload type based on Content-Type header
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        # JSON payload
        payload = await request.json()
        email = payload.get("email") or payload.get("username")
        password = payload.get("password")
    else:
        # Form payload (application/x-www-form-urlencoded or multipart/form-data)
        form = await request.form()
        email = form.get("username")
        password = form.get("password")
    # Ensure we have both fields; otherwise raise 401 (invalid credentials)
    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_INVALID_CREDENTIALS,
            headers={"WWW-Authenticate": "Bearer"},
        )
    # Normalize email and proceed with login logic
    email = login_protection.normalize_email(email)
    client_ip = request.client.host if request.client else None

    locked, retry_after = login_protection.lock_state(db, email)
    if locked:
        logger.warning("LOGIN_LOCKOUT account_ref=%s retry_after=%s", account_ref(email), retry_after)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Trop de tentatives de connexion échouées. Compte temporairement verrouillé.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.query(User).filter(func.lower(User.email) == email).first()
    password_ok = verify_password(password, user.password_hash) if user else verify_password(password, _dummy_hash())
    login_ok = bool(user and user.is_active and password_ok)

    login_protection.record_attempt(db, email, client_ip, success=login_ok)
    db.commit()

    if not login_ok:
        logger.warning("LOGIN_FAILURE account_ref=%s", account_ref(email))
        if user is None or not password_ok:
            now_locked, retry = login_protection.lock_state(db, email)
            if now_locked:
                logger.warning("LOGIN_LOCKOUT account_ref=%s retry_after=%s", account_ref(email), retry)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=_INVALID_CREDENTIALS,
            headers={"WWW-Authenticate": "Bearer"},
        )
    return _require_mfa_challenge_or_session(db, response, user, request, "password")


@router.post("/mfa/verify", response_model=Token)
def verify_mfa(
    payload: MfaChallengeIn,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    rate_limit.enforce(request, "auth_mfa", limit=20, window_seconds=60)
    claims = decode_access_token(payload.challenge)
    if not claims or claims.get("scope") != "mfa":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Défi MFA invalide ou expiré")
    user = db.query(User).filter(User.id == UUID(claims["sub"])).first()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Utilisateur introuvable")
    locked, retry_after = check_mfa_throttle(user.id)
    if locked:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Trop de codes de double authentification invalides. Réessayez dans quelques minutes.",
            headers={"Retry-After": str(retry_after)},
        )
    if not user.totp_secret or not user.mfa_enabled:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Aucune double authentification active. Enrôlez un dispositif TOTP avant de vérifier.",
        )
    if not verify_totp(user.totp_secret, payload.code):
        record_mfa_failure(user.id)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Code de double authentification invalide")
    reset_mfa_failures(user.id)
    return _complete_login(db, response, user, request, "mfa_totp")


@router.post("/mfa/enroll", response_model=MfaEnrollOut)
def enroll_mfa(
    request: Request,
    challenge: str | None = Body(default=None, embed=True),
    db: Session = Depends(get_db),
):
    """Enrôle un dispositif TOTP. Nécessite soit un défi MFA (rôle privilégié en cours
    de connexion), soit une session authentifiée valide et non révoquée."""
    rate_limit.enforce(request, "auth_mfa", limit=20, window_seconds=60)
    user = None
    if challenge:
        claims = decode_access_token(challenge)
        if not claims or claims.get("scope") != "mfa":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Défi MFA invalide ou expiré")
        user = db.query(User).filter(User.id == UUID(claims["sub"])).first()
    else:
        token = request.cookies.get(settings.session_cookie_name)
        claims = decode_access_token(token)
        if not claims or claims.get("scope") == "mfa":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentification requise pour l'enrôlement MFA")
        user = db.query(User).filter(User.id == UUID(claims.get("sub", ""))).first()
        session = get_active_session(db, claims.get("jti") or claims.get("sid"))
        validate_session(db, session, touch=False)
        if session is None or str(session.user_id) != str(user.id if user else ""):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentification requise pour l'enrôlement MFA")
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentification requise pour l'enrôlement MFA")
    if user.mfa_enabled and user.totp_secret:
        # Le secret d'un dispositif déjà actif n'est jamais réémis.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Double authentification déjà active pour ce compte.",
        )
    user.totp_secret = generate_totp_secret()
    user.mfa_enabled = False
    db.add(user)
    db.commit()
    db.refresh(user)
    uri = provisioning_uri(user.email, user.totp_secret)
    return MfaEnrollOut(secret=user.totp_secret, provisioning_uri=uri, issuer=settings.mfa_issuer_name)


@router.post("/mfa/confirm", response_model=Token)
def confirm_mfa(
    payload: MfaConfirmIn,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    rate_limit.enforce(request, "auth_mfa", limit=20, window_seconds=60)
    claims = decode_access_token(payload.challenge)
    if not claims or claims.get("scope") != "mfa":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Défi MFA invalide ou expiré")
    user = db.query(User).filter(User.id == UUID(claims["sub"])).first()
    if not user or not user.is_active or not user.totp_secret:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Enrôlement MFA introuvable")
    locked, retry_after = check_mfa_throttle(user.id)
    if locked:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Trop de codes de double authentification invalides. Réessayez dans quelques minutes.",
            headers={"Retry-After": str(retry_after)},
        )
    if not verify_totp(user.totp_secret, payload.code):
        record_mfa_failure(user.id)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Code de confirmation invalide")
    reset_mfa_failures(user.id)
    from datetime import datetime, timezone

    user.mfa_enabled = True
    user.mfa_confirmed_at = datetime.now(timezone.utc)
    db.add(user)
    db.commit()
    return _complete_login(db, response, user, request, "mfa_enroll_confirm")


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    """Déconnexion : révocation de la session serveur et effacement du cookie."""
    # Mode démonstration : on révoque la session de démo et on supprime son schéma.
    if getattr(request.state, "demo_session", None) is not None:
        from app.demo.service import clear_demo_cookie, revoke_demo_session

        revoke_demo_session(request.state.demo_session, reason="deconnexion")
        clear_demo_cookie(response)
        return {"status": "ok"}
    token = request.cookies.get(settings.session_cookie_name)
    claims = decode_access_token(token) if token else None
    session_id = claims.get("jti") if claims else None
    if session_id:
        revoke_session(db, session_id, reason="deconnexion")
        db.commit()
    clear_session_cookie(response)
    return {"status": "ok"}


@router.post("/sessions/revoke", dependencies=[Depends(deny_in_demo)])
def revoke_sessions(
    request: Request,
    payload: SessionRevokeIn | None = Body(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Révoque un jeton/session (soi-même) ou, pour un admin, les sessions d'un utilisateur."""
    payload = payload or SessionRevokeIn()
    if payload.user_id and str(payload.user_id) != str(current_user.id):
        if current_user.role != "admin":
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Réservé aux administrateurs")
        count = revoke_all_user_sessions(db, payload.user_id, reason="admin_revocation")
        db.commit()
        return {"status": "ok", "revoked_sessions": count}
    token = request.cookies.get(settings.session_cookie_name)
    claims = decode_access_token(token) if token else {}
    session_id = payload.session_id or claims.get("jti")
    revoke_session(db, session_id, reason="revocation")
    db.commit()
    return {"status": "ok", "revoked_sessions": 1}


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserOut, dependencies=[Depends(deny_in_demo)])
def update_me(
    payload: ProfileUpdateIn,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Change son propre nom affiché. Le rôle et l'agence restent réservés à l'admin."""
    old_name = current_user.full_name
    current_user.full_name = payload.full_name.strip()
    write_audit_log(
        db, "users", current_user.id, "UPDATE_USER", current_user.id,
        old_values={"full_name": old_name},
        new_values={"full_name": current_user.full_name},
        request_id=_request_id(request),
    )
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/password", dependencies=[Depends(deny_in_demo)])
def change_password(
    payload: PasswordChangeIn,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Change son mot de passe. Les autres sessions sont révoquées."""
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Mot de passe actuel incorrect.",
        )
    validate_password_strength(payload.new_password)
    if verify_password(payload.new_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Le nouveau mot de passe doit être différent de l'ancien.",
        )
    current_user.password_hash = hash_password(payload.new_password)
    current_user.password_changed_at = datetime.now(timezone.utc)
    revoked = revoke_all_user_sessions(db, current_user.id, reason="changement_mot_de_passe")
    # La session courante est relancée : l'utilisateur reste connecté, les autres non.
    session, token = create_session(db, current_user, request)
    set_session_cookie(response, token)
    write_audit_log(
        db, "users", current_user.id, "UPDATE_USER", current_user.id,
        new_values={"password_changed": True, "revoked_sessions": revoked},
        request_id=_request_id(request),
    )
    db.commit()
    return {"status": "ok", "revoked_sessions": revoked, "session_id": str(session.id)}


# ---------------------------------------------------------------------------
# SSO / OIDC (démo)
# ---------------------------------------------------------------------------

@router.get("/sso/config")
def sso_config():
    return {
        "enabled": sso.sso_enabled(),
        "protocol": getattr(settings, "sso_protocol", "oidc"),
        "demo_enabled": sso.demo_sso_allowed(),
        "local_login_enabled": _local_login_allowed(),
    }


@router.get("/sso/authorize")
def sso_authorize(state: str = "demo-state"):
    if not sso.demo_sso_allowed():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SSO non activé")
    # Mode démo : redirection interne vers l'interface de simulation.
    return {"authorization_url": sso.demo_authorize_url(state), "protocol": "oidc-demo"}


@router.get("/sso/demo/authorize")
def sso_demo_authorize(state: str = "demo-state", redirect_uri: str = "/auth/sso/callback"):
    if not sso.demo_sso_allowed():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SSO non activé")
    return {
        "mode": "oidc-demo",
        "state": state,
        "redirect_uri": redirect_uri,
        "hint": "POST /auth/sso/demo/callback avec un code signé émis par le fournisseur de démonstration",
    }


@router.post("/sso/demo/callback", response_model=Token)
def sso_demo_callback(
    payload: SsoGroupMappingIn,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    """Callback SSO de démonstration : n'accepte qu'un code signé (HMAC), jamais
    des attributs d'identité fournis directement par l'appelant."""
    rate_limit.enforce(request, "auth_sso", limit=20, window_seconds=60)
    if not sso.demo_sso_allowed():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SSO non activé")
    claims = sso.demo_decode_code(payload.code or "")
    if not claims:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Code SSO invalide ou expiré")
    claims["provider"] = "oidc-demo"
    user = sso.provision_sso_user(db, claims)
    write_audit_log(
        db,
        "users",
        user.id,
        "SSO_LOGIN",
        user.id,
        new_values={"provider": "oidc-demo", "role": user.role, "groups": claims.get("groups")},
        request_id=_request_id(request),
    )
    db.commit()
    return _require_mfa_challenge_or_session(db, response, user, request, "sso_demo")


@router.get("/sso/callback", response_model=Token)
def sso_callback(
    request: Request,
    response: Response,
    code: str,
    state: str | None = None,
    db: Session = Depends(get_db),
):
    """Callback SSO : accepte un code de démo signé. Un fournisseur OIDC réel
    échangerait ici le code contre des jetons d'identité."""
    rate_limit.enforce(request, "auth_sso", limit=20, window_seconds=60)
    if not sso.demo_sso_allowed():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="SSO non activé")
    claims = sso.demo_decode_code(code)
    if not claims:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Code SSO invalide")
    claims["provider"] = claims.get("provider") or "oidc-demo"
    user = sso.provision_sso_user(db, claims)
    write_audit_log(
        db,
        "users",
        user.id,
        "SSO_LOGIN",
        user.id,
        new_values={"provider": claims["provider"], "role": user.role},
        request_id=_request_id(request),
    )
    db.commit()
    return _require_mfa_challenge_or_session(db, response, user, request, "sso_oidc")
