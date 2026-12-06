"""
LOT 1.A — Cloisonnement des dossiers (besoin d'en connaître).

Règle provisoire appliquée (à valider par la banque) :
  * chargé de clientèle (« analyst ») : uniquement les dossiers qu'il a créés ;
  * superviseur (« supervisor ») : les dossiers de son agence ;
  * administrateur (« admin ») : gère les comptes, ne lit aucun contenu de dossier ;
  * comité de crédit, direction PME, conformité et audit : visibilité globale,
    justifiée par leur mission (décision nationale, LBC-FT, audit interne) —
    exception explicite ;
  * back-office : périmètre d'agence pour le suivi de remboursement.

Le contrôle est centralisé ici pour qu'aucun routeur ne puisse l'oublier. Chaque
refus est journalisé (utilisateur, rôle, ressource, identifiant, requête).
"""
import logging

from fastapi import HTTPException, Request, status
from sqlalchemy import false, select
from sqlalchemy.orm import Query, Session, object_session

from app.config import settings
from app.models import ApplicationStatusTransition, Customer, LoanApplication, User

logger = logging.getLogger("creditrisk.access")

# Rôles dont la mission impose une lecture transversale.
GLOBAL_VISIBILITY_ROLES = frozenset({
    "credit_committee", "pme_director", "compliance_officer", "auditor",
    "risques", "controle_interne",
})
READ_ONLY_ROLES = frozenset({"auditor", "risques", "controle_interne", "direction"})
DIRECTION_ROLES = frozenset({"direction"})
# Rôles dont le périmètre est l'agence de rattachement.
AGENCY_SCOPED_ROLES = frozenset({"supervisor", "back_office"})

ADMIN_ROLE = "admin"

_FORBIDDEN_DETAIL = "Accès refusé : ce dossier n'est pas dans votre périmètre"
_FORBIDDEN_CUSTOMER_DETAIL = "Accès refusé : cette fiche client n'est pas dans votre périmètre"


def _configured_roles(raw: str) -> frozenset[str]:
    return frozenset(part.strip().lower() for part in (raw or "").split(",") if part.strip())


def configured_decision_roles() -> frozenset[str]:
    return _configured_roles(settings.decision_roles)


def configured_repayment_roles() -> frozenset[str]:
    return _configured_roles(settings.repayment_update_roles)


def configured_related_party_roles() -> frozenset[str]:
    return _configured_roles(settings.related_party_access_roles)


def _request_id(request: Request | None) -> str | None:
    return getattr(request.state, "request_id", None) if request is not None else None


def log_access_denied(
    user: User,
    resource: str,
    resource_id,
    reason: str,
    request: Request | None = None,
) -> None:
    """Trace exploitable par la supervision de sécurité (LOT 1.A)."""
    logger.warning(
        "ACCES_REFUSE user_id=%s role=%s agency=%s resource=%s resource_id=%s reason=%s request_id=%s",
        getattr(user, "id", None),
        getattr(user, "role", None),
        getattr(user, "agency", None),
        resource,
        resource_id,
        reason,
        _request_id(request),
    )


def _deny(
    user: User,
    resource: str,
    resource_id,
    reason: str,
    detail: str,
    request: Request | None = None,
) -> None:
    log_access_denied(user, resource, resource_id, reason, request)
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def is_read_only_role(user: User) -> bool:
    return getattr(user, "role", None) in READ_ONLY_ROLES


def ensure_not_readonly(user: User, request: Request | None = None) -> None:
    if is_read_only_role(user):
        _deny(
            user, "mutation", None, "role_lecture_seule",
            "Accès refusé : votre rôle est en lecture seule.",
            request,
        )


def has_global_visibility(user: User) -> bool:
    """Vision transversale. L'administrateur et la direction sont exclus du contenu nominatif."""
    role = getattr(user, "role", None)
    if role in DIRECTION_ROLES:
        return False
    return role in GLOBAL_VISIBILITY_ROLES


def ensure_related_party_access(
    user: User,
    customer: Customer,
    request: Request | None = None,
) -> None:
    """LOT 2E — une fiche « personne liée » est réservée au groupe habilité.

    La règle s'applique à la consultation comme à la décision. Le groupe est
    configurable (``RELATED_PARTY_ACCESS_ROLES``) ; la valeur par défaut est une
    hypothèse à valider par la banque.
    """
    from app.services.lot2c_governance import PersonnesLiees

    allowed, reason = PersonnesLiees.check_access_restriction(user, customer)
    if not allowed:
        _deny(
            user, "customer", getattr(customer, "id", None),
            "personne_liee_hors_groupe", reason, request,
        )


def ensure_case_listing_allowed(user: User, resource: str, request: Request | None = None) -> None:
    """Un administrateur n'accède à aucune liste de dossiers/clients ; la direction n'accède qu'aux agrégats."""
    if user.role == ADMIN_ROLE:
        _deny(
            user, resource, None, "administrateur_sans_acces_au_contenu",
            "Accès refusé : l'administration gère les comptes et ne consulte pas les dossiers.",
            request,
        )
    if user.role in DIRECTION_ROLES:
        _deny(
            user, resource, None, "direction_agregats_uniquement",
            "Accès refusé : la direction n'accède qu'aux indicateurs agrégés, sans données nominatives.",
            request,
        )


def ensure_application_access(
    user: User,
    application: LoanApplication,
    request: Request | None = None,
) -> None:
    """Lève 403 si l'utilisateur n'a pas le droit de consulter cette demande."""
    if user.role == ADMIN_ROLE:
        _deny(
            user, "loan_application", application.id, "administrateur_sans_acces_au_contenu",
            "Accès refusé : l'administration gère les comptes et ne consulte pas les dossiers.",
            request,
        )
    session = object_session(application)
    if session is not None:
        customer = (
            session.query(Customer)
            .filter(Customer.id == application.customer_id)
            .first()
        )
        if customer is not None:
            ensure_related_party_access(user, customer, request)
    if has_global_visibility(user):
        return
    if user.role in AGENCY_SCOPED_ROLES:
        # Une agence non renseignée ne donne aucun droit (jamais de « NULL == NULL »).
        if user.agency and application.agency and user.agency == application.agency:
            return
        _deny(
            user, "loan_application", application.id, "hors_agence",
            _FORBIDDEN_DETAIL, request,
        )
    if user.role in DIRECTION_ROLES:
        _deny(user, "loan_application", application.id, "direction_agregats_uniquement",
              "Accès refusé : la direction n'accède qu'aux indicateurs agrégés.", request)
    if user.role == "analyst" and application.submitted_by == user.id:
        return
    _deny(user, "loan_application", application.id, "hors_portefeuille", _FORBIDDEN_DETAIL, request)


def ensure_customer_access(
    user: User,
    customer: Customer,
    request: Request | None = None,
) -> None:
    """Lève 403 si l'utilisateur n'a pas le droit de consulter cette fiche client."""
    if user.role == ADMIN_ROLE:
        _deny(
            user, "customer", customer.id, "administrateur_sans_acces_au_contenu",
            "Accès refusé : l'administration gère les comptes et ne consulte pas les dossiers.",
            request,
        )
    ensure_related_party_access(user, customer, request)
    if has_global_visibility(user):
        return
    if user.role in AGENCY_SCOPED_ROLES:
        if user.agency and customer.agency and user.agency == customer.agency:
            return
        _deny(user, "customer", customer.id, "hors_agence", _FORBIDDEN_CUSTOMER_DETAIL, request)
    if user.role in DIRECTION_ROLES:
        _deny(user, "customer", customer.id, "direction_agregats_uniquement",
              "Accès refusé : la direction n'accède qu'aux indicateurs agrégés.", request)
    if user.role == "analyst" and customer.created_by == user.id:
        return
    _deny(user, "customer", customer.id, "hors_portefeuille", _FORBIDDEN_CUSTOMER_DETAIL, request)


def scope_applications(query: Query, user: User) -> Query:
    """Filtre SQL du périmètre de lecture des dossiers."""
    if user.role not in configured_related_party_roles():
        query = query.filter(
            ~LoanApplication.customer_id.in_(
                select(Customer.id).where(Customer.is_related_party.is_(True))
            )
        )
    if user.role in DIRECTION_ROLES:
        return query.filter(false())
    if has_global_visibility(user):
        return query
    if user.role in AGENCY_SCOPED_ROLES:
        if not user.agency:
            return query.filter(false())
        return query.filter(LoanApplication.agency == user.agency)
    return query.filter(LoanApplication.submitted_by == user.id)


def scope_customers(query: Query, user: User) -> Query:
    """Filtre SQL du périmètre de lecture des fiches client."""
    if user.role not in configured_related_party_roles():
        query = query.filter(Customer.is_related_party.is_(False))
    if user.role in DIRECTION_ROLES:
        return query.filter(false())
    if has_global_visibility(user):
        return query
    if user.role in AGENCY_SCOPED_ROLES:
        if not user.agency:
            return query.filter(false())
        return query.filter(Customer.agency == user.agency)
    return query.filter(Customer.created_by == user.id)


def _instructor_id(db: Session, application_id) -> object | None:
    """Auteur de la dernière transmission du dossier à la revue (« instruction »)."""
    row = (
        db.query(ApplicationStatusTransition)
        .filter(
            ApplicationStatusTransition.loan_application_id == application_id,
            ApplicationStatusTransition.to_status == "en_revue",
        )
        .order_by(ApplicationStatusTransition.id.desc())
        .first()
    )
    return row.actor_id if row else None


def ensure_decision_perimeter(
    db: Session,
    user: User,
    application: LoanApplication,
    request: Request | None = None,
) -> None:
    """LOT 1.B — qui peut prononcer la décision finale, et sur quel dossier.

    Règles (configurables dans app/config.py) :
      * rôle décisionnaire (DECISION_ROLES) — l'administrateur est toujours exclu ;
      * superviseur : même agence que le dossier (DECISION_REQUIRE_SAME_AGENCY) ;
      * séparation des tâches (SEPARATION_OF_DUTIES_ENABLED) : ni le saisisseur,
        ni l'auteur de l'instruction ne peuvent enregistrer la décision finale.

    LOT 3C — cette fonction reste réservée aux personnes physiques. Un dossier
    d'entreprise passe par `app.services.delegations.ensure_company_delegation`.
    """
    if user.role == ADMIN_ROLE:
        _deny(
            user, "loan_application_decision", application.id, "administrateur_sans_droit_de_decision",
            "Accès refusé : administrer les comptes et décider un crédit sont incompatibles.",
            request,
        )
    if user.role not in configured_decision_roles():
        _deny(
            user, "loan_application_decision", application.id, "role_non_decisionnaire",
            "Accès refusé : votre rôle ne permet pas de prononcer une décision de crédit.",
            request,
        )
    if settings.decision_require_same_agency and user.role in AGENCY_SCOPED_ROLES:
        if not user.agency or not application.agency or user.agency != application.agency:
            _deny(
                user, "loan_application_decision", application.id, "decision_hors_agence",
                "Accès refusé : la décision revient à un superviseur de l'agence du dossier.",
                request,
            )
    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()
    if customer is not None and customer.is_related_party:
        if (
            customer.email
            and user.email
            and customer.email.strip().lower() == user.email.strip().lower()
        ):
            _deny(
                user, "loan_application_decision", application.id, "personne_conceree",
                "Séparation des tâches : la personne concernée ne peut pas décider "
                "son propre dossier.",
                request,
            )
        ensure_related_party_access(user, customer, request)
    if settings.separation_of_duties_enabled:
        if application.submitted_by == user.id:
            _deny(
                user, "loan_application_decision", application.id, "saisisseur",
                "Séparation des tâches : le saisisseur du dossier ne peut pas en prononcer "
                "la décision finale.",
                request,
            )
        if _instructor_id(db, application.id) == user.id:
            _deny(
                user, "loan_application_decision", application.id, "instructeur",
                "Séparation des tâches : l'auteur de l'instruction ne peut pas enregistrer "
                "la décision finale.",
                request,
            )
