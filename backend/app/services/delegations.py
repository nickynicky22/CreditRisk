"""LOT 3C — délégations de décision et double validation des personnes morales.

Séparation stricte des segments : ce module n'est appelé que pour une personne
morale. Les règles des particuliers (``ensure_decision_perimeter`` et
``DECISION_ROLES``) restent inchangées et ne lisent jamais cette table.
"""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import HTTPException, Request, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth.access import AGENCY_SCOPED_ROLES, log_access_denied
from app.models import ApplicationStatusTransition, ApplicationValidation, DelegationRule, User

ADMIN_ROLE = "admin"


def _deny(
    user: User,
    application_id,
    reason: str,
    detail: str,
    request: Request | None = None,
) -> None:
    log_access_denied(
        user, "loan_application_company_decision", application_id, reason, request
    )
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def find_delegation_rule(
    db: Session,
    *,
    client_type: str,
    role: str,
    amount: Decimal,
    on_date: date | None = None,
) -> DelegationRule | None:
    """Règle active qui couvre exactement ce montant pour ce rôle.

    La règle la plus étroite (plus petit plafond supérieur ou égal au montant)
    est retenue. Une règle sans plafond n'est utilisée qu'en dernier recours.
    """
    effective_date = on_date or date.today()
    rules = (
        db.query(DelegationRule)
        .filter(
            DelegationRule.client_type == client_type,
            DelegationRule.role == role,
            DelegationRule.is_active.is_(True),
            DelegationRule.effective_from <= effective_date,
            or_(
                DelegationRule.effective_to.is_(None),
                DelegationRule.effective_to >= effective_date,
            ),
            DelegationRule.min_amount_fcfa <= amount,
            or_(
                DelegationRule.max_amount_fcfa.is_(None),
                DelegationRule.max_amount_fcfa >= amount,
            ),
        )
        .all()
    )
    if not rules:
        return None
    rules.sort(
        key=lambda rule: (
            rule.max_amount_fcfa is None,
            rule.max_amount_fcfa if rule.max_amount_fcfa is not None else Decimal("0"),
            -rule.effective_from.toordinal(),
        )
    )
    return rules[0]


def _format_amount(value: Decimal | None) -> str:
    if value is None:
        return "sans plafond"
    return f"{value:,.0f} FCFA".replace(",", " ")


def ensure_company_delegation(
    db: Session,
    user: User,
    application,
    request: Request | None = None,
) -> DelegationRule:
    """Vérifie que le rôle et le montant du dossier sont couverts par une règle.

    Un administrateur ne décide jamais. Un superviseur ne décide que dans son
    agence. La séparation saisie/décision s'applique aussi aux entreprises.
    """
    if user.role == ADMIN_ROLE:
        _deny(
            user, application.id, "administrateur_sans_droit_de_decision",
            "Accès refusé : administrer les comptes et décider un crédit sont incompatibles.",
            request,
        )

    amount = Decimal(str(application.requested_amount_fcfa))
    rule = find_delegation_rule(
        db,
        client_type="personne_morale",
        role=user.role,
        amount=amount,
    )
    if rule is None:
        _deny(
            user,
            application.id,
            "montant_hors_delegation",
            (
                f"Décision hors délégation : votre rôle « {user.role} » ne couvre pas "
                f"{_format_amount(amount)}. Aucune règle active ne l'autorise pour ce montant."
            ),
            request,
        )

    if user.role in AGENCY_SCOPED_ROLES:
        if not user.agency or not application.agency or user.agency != application.agency:
            _deny(
                user,
                application.id,
                "decision_hors_agence",
                "Accès refusé : la décision revient à un valideur de l'agence du dossier.",
                request,
            )

    from app.auth.access import _instructor_id  # même définition que le LOT 1.B

    if application.submitted_by == user.id:
        _deny(
            user,
            application.id,
            "saisisseur",
            "Séparation des tâches : le saisisseur du dossier ne peut pas le valider.",
            request,
        )
    if _instructor_id(db, application.id) == user.id:
        _deny(
            user,
            application.id,
            "instructeur",
            "Séparation des tâches : l'auteur de l'instruction ne peut pas valider le dossier.",
            request,
        )
    return rule


def serialized_rule(rule: DelegationRule) -> dict:
    return {
        "id": str(rule.id),
        "role": rule.role,
        "min_amount_fcfa": str(rule.min_amount_fcfa),
        "max_amount_fcfa": (
            str(rule.max_amount_fcfa) if rule.max_amount_fcfa is not None else None
        ),
        "requires_double_validation": rule.requires_double_validation,
        "effective_from": rule.effective_from.isoformat(),
        "effective_to": rule.effective_to.isoformat() if rule.effective_to else None,
        "approval_reference": rule.approval_reference,
    }


def describe_delegation(db: Session, user: User, application) -> dict:
    """Délégation de l'utilisateur courant pour ce dossier, pour l'affichage."""
    amount = Decimal(str(application.requested_amount_fcfa))
    rule = find_delegation_rule(
        db,
        client_type="personne_morale",
        role=user.role,
        amount=amount,
    )
    if rule is None:
        return {
            "eligible": False,
            "role": user.role,
            "max_amount_fcfa": None,
            "requires_double_validation": True,
            "approval_reference": None,
            "reason": (
                f"Votre rôle « {user.role} » ne couvre pas {_format_amount(amount)} "
                "pour ce dossier."
            ),
        }
    return {
        "eligible": True,
        "role": user.role,
        **serialized_rule(rule),
        "reason": None,
    }


def validations_for(db: Session, application_id) -> list[ApplicationValidation]:
    return (
        db.query(ApplicationValidation)
        .filter(ApplicationValidation.loan_application_id == application_id)
        .order_by(ApplicationValidation.validation_rank)
        .all()
    )


def serialized_validations(db: Session, application_id) -> list[dict]:
    rows = (
        db.query(ApplicationValidation, User.full_name)
        .join(User, User.id == ApplicationValidation.validator_id)
        .filter(ApplicationValidation.loan_application_id == application_id)
        .order_by(ApplicationValidation.validation_rank)
        .all()
    )
    return [
        {
            "id": str(validation.id),
            "validation_rank": validation.validation_rank,
            "decision": validation.decision,
            "justification": validation.justification,
            "conditions": validation.conditions,
            "validator_id": str(validation.validator_id),
            "validator_name": validator_name,
            "delegated_amount_fcfa": str(validation.delegated_amount_fcfa),
            "created_at": (
                validation.created_at.isoformat() if validation.created_at else None
            ),
        }
        for validation, validator_name in rows
    ]


def ensure_distinct_validator(
    db: Session,
    user: User,
    application,
    request: Request | None = None,
) -> None:
    """Le même utilisateur ne peut pas signer les deux validations."""
    existing = (
        db.query(ApplicationValidation)
        .filter(
            ApplicationValidation.loan_application_id == application.id,
            ApplicationValidation.validator_id == user.id,
        )
        .first()
    )
    if existing:
        _deny(
            user,
            application.id,
            "validateur_deja_signataire",
            (
                "Double validation : vous avez déjà signé une validation sur ce dossier. "
                "La seconde validation doit être prononcée par une autre personne."
            ),
            request,
        )


def double_validation_satisfied(db: Session, application_id) -> bool:
    rows = validations_for(db, application_id)
    return (
        {row.validation_rank for row in rows} == {1, 2}
        and len({row.validator_id for row in rows}) == 2
    )


def instructor_id(db: Session, application_id):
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
