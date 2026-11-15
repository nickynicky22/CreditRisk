"""LOT 2.E — Machine à états d'un dossier de crédit.

Règles :
  * neuf statuts canoniques, contraints aussi en base ;
  * seules les transitions listées dans ``TRANSITIONS`` sont possibles ;
  * chaque rôle ne peut déclencher que les transitions de ``ROLE_TRANSITIONS`` ;
  * toute transition est journalisée (qui, quand, motif, transaction PostgreSQL)
    et corrélée à la requête HTTP ;
  * aucun routeur ne modifie ``status`` directement : seule
    ``transition_application`` écrit, et le déclencheur
    ``trg_application_status_guard`` rejette tout autre chemin.
"""

from dataclasses import dataclass
from typing import FrozenSet

STATUSES: tuple[str, ...] = (
    "brouillon",              # créé, pas encore soumis à l'instruction
    "incomplet",              # pièces ou données manquantes
    "en_analyse",             # instruction en cours (moteur ou analyste)
    "en_revue",               # analyse terminée, en attente de relecture
    "en_attente_validation",  # transmis pour validation finale (délégation)
    "approuve",               # décision favorable, dossier clos
    "refuse",                 # décision défavorable, dossier clos
    "suspendu",               # bloqué temporairement (conformité, pièces)
    "annule",                 # retiré par le client ou la banque
)

TERMINAL_STATUSES: FrozenSet[str] = frozenset({"approuve", "refuse", "annule"})

# Statuts à partir desquels les conditions financières ne sont plus modifiables.
LOCKED_STATUSES: FrozenSet[str] = frozenset({"approuve", "refuse", "annule"})

TRANSITIONS: dict[str, FrozenSet[str]] = {
    "brouillon": frozenset({"incomplet", "en_analyse", "annule"}),
    "incomplet": frozenset({"en_analyse", "annule"}),
    "en_analyse": frozenset({"incomplet", "en_revue", "suspendu", "annule"}),
    "en_revue": frozenset({"en_analyse", "incomplet", "en_attente_validation", "approuve", "refuse", "suspendu", "annule"}),
    "en_attente_validation": frozenset({"en_revue", "approuve", "refuse", "annule"}),
    "suspendu": frozenset({"en_analyse", "annule"}),
    "approuve": frozenset(),
    "refuse": frozenset(),
    "annule": frozenset(),
}

ROLE_TRANSITIONS: dict[str, FrozenSet[tuple[str, str]]] = {
    # LOT 1.B — le chargé de clientèle instruit et transmet, mais ne prononce
    # jamais la décision finale (retiré : en_revue → approuve/refuse).
    "analyst": frozenset({
        ("brouillon", "incomplet"),
        ("brouillon", "en_analyse"),
        ("brouillon", "annule"),
        ("incomplet", "en_analyse"),
        ("en_analyse", "incomplet"),
        ("en_analyse", "en_revue"),
        ("en_analyse", "suspendu"),
        ("en_analyse", "annule"),
        ("en_revue", "en_attente_validation"),
        ("en_revue", "en_analyse"),
        ("en_revue", "incomplet"),
        ("suspendu", "en_analyse"),
    }),
    # LOT 1.B — le superviseur tranche les dossiers de son agence (le contrôle
    # d'agence est fait par app.auth.access.ensure_decision_perimeter).
    "supervisor": frozenset({
        # LOT 3C — sur un dossier d'entreprise, la première validation ne
        # prononce pas la décision : elle transmet au second valideur.
        ("en_revue", "en_attente_validation"),
        ("en_revue", "approuve"),
        ("en_revue", "refuse"),
        ("en_revue", "en_analyse"),
        ("en_revue", "incomplet"),
        ("en_revue", "suspendu"),
        ("en_attente_validation", "approuve"),
        ("en_attente_validation", "refuse"),
        ("en_attente_validation", "en_revue"),
    }),
    # LOT 3C — direction PME : seconde validation des dossiers d'entreprise.
    # Le périmètre et le plafond sont lus dans `delegation_rules`.
    "pme_director": frozenset({
        ("en_revue", "en_attente_validation"),
        ("en_attente_validation", "approuve"),
        ("en_attente_validation", "refuse"),
        ("en_attente_validation", "en_revue"),
    }),
    # Le comité tranche les dossiers en revue ou transmis, et renvoie au besoin.
    "credit_committee": frozenset({
        ("en_revue", "en_attente_validation"),
        ("en_revue", "approuve"),
        ("en_revue", "refuse"),
        ("en_revue", "en_analyse"),
        ("en_attente_validation", "approuve"),
        ("en_attente_validation", "refuse"),
        ("en_attente_validation", "en_revue"),
    }),
    # La conformité suspend et lève une suspension, elle ne décide jamais.
    "compliance_officer": frozenset({
        ("en_analyse", "suspendu"),
        ("en_revue", "suspendu"),
        ("en_attente_validation", "suspendu"),
        ("suspendu", "en_analyse"),
    }),
    # LOT 1.A — l'administrateur n'a plus aucune action sur un dossier : il gère
    # les comptes. Il n'apparaît donc plus dans la table des transitions.
}


class TransitionRefusee(ValueError):
    """Transition non autorisée (422 si le statut est inconnu, 409 sinon)."""


class TransitionInterdite(PermissionError):
    """Transition possible mais interdite à ce rôle (403)."""


@dataclass(frozen=True)
class TransitionRecord:
    from_status: str
    to_status: str
    actor_id: object
    reason: str


def is_known(status: str) -> bool:
    return status in STATUSES


def allowed_targets(current: str, role: str) -> FrozenSet[str]:
    """Statuts accessibles depuis ``current`` pour ce rôle."""
    return frozenset(
        target for source, target in ROLE_TRANSITIONS.get(role, frozenset()) if source == current
    )


def check_transition(current: str, target: str, role: str) -> None:
    if not is_known(target):
        raise TransitionRefusee(
            f"Statut inconnu : {target!r}. Statuts autorisés : {', '.join(STATUSES)}."
        )
    if current not in TRANSITIONS:
        raise TransitionRefusee(f"Statut actuel hors référentiel : {current!r}")
    if target not in TRANSITIONS[current]:
        raise TransitionRefusee(
            f"Transition {current} → {target} non autorisée par la machine à états."
        )
    if (current, target) not in ROLE_TRANSITIONS.get(role, frozenset()):
        raise TransitionInterdite(
            f"Transition {current} → {target} interdite au rôle « {role} »."
        )


def transition_application(db, application, target: str, actor, reason: str, request_id: str | None = None) -> TransitionRecord:
    """Applique une transition autorisée et l'écrit au journal, dans la transaction courante.

    La ligne de journal est écrite AVANT la mise à jour du statut : le déclencheur
    PostgreSQL exige, pour toute modification de ``status``, une ligne
    correspondante portant le même ``transaction_id``.
    """
    from sqlalchemy import text

    from app.models import ApplicationStatusTransition

    reason = (reason or "").strip()
    if len(reason) < 5:
        raise TransitionRefusee("Un motif d'au moins 5 caractères est exigé pour changer le statut.")

    current = application.status
    check_transition(current, target, actor.role)

    transaction_id = db.execute(text("SELECT txid_current()")).scalar()
    db.add(ApplicationStatusTransition(
        loan_application_id=application.id,
        from_status=current,
        to_status=target,
        actor_id=actor.id,
        reason=reason,
        request_id=request_id,
        transaction_id=transaction_id,
    ))
    db.flush()
    application.status = target
    db.flush()

    return TransitionRecord(from_status=current, to_status=target, actor_id=actor.id, reason=reason)


def analysis_reliability(db, application) -> tuple[bool, str | None]:
    """Un dossier est « fiable » si son identité est vérifiée et son statut exploitable."""
    from app.models import Customer, CustomerIdentification, DocumentAttachment

    if application.status == "incomplet":
        return False, (
            "Dossier incomplet : des pièces ou données sont manquantes. L'analyse affichée "
            "est indicative et ne peut pas fonder une décision."
        )
    if application.status == "suspendu":
        return False, (
            "Dossier suspendu : l'analyse est figée à des fins de traçabilité et ne reflète "
            "plus une instruction en cours."
        )
    # LOT 2D — consultation bureau crédit obligatoire avant toute décision
    if application.credit_bureau_service_unavailable:
        return False, (
            "Consultation bureau crédit indisponible : le dossier reste en attente "
            "jusqu'à ce que la consultation soit effectuée."
        )
    if not application.credit_bureau_consulted:
        return False, (
            "Consultation bureau crédit non effectuée : aucun rapport de crédit "
            "ne peut fonder de décision. Le dossier reste en attente."
        )

    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()
    if customer and customer.client_type == "personne_morale":
        # LOT 3C — la fiabilité d'une analyse d'entreprise repose sur la
        # complétude des trois exercices financiers ; la vérification d'identité
        # relève du KYC et ne conditionne pas les ratios.
        from app.services.business import check_company_financials

        complete, reason = check_company_financials(db, application.customer_id)
        if complete:
            return True, None
        return False, (
            f"États financiers incomplets ({reason}) : les ratios ne peuvent pas "
            "fonder une décision."
        )

    verified = (
        db.query(CustomerIdentification)
        .filter(
            CustomerIdentification.customer_id == application.customer_id,
            CustomerIdentification.verified.is_(True),
            CustomerIdentification.is_expired.is_(False),
        )
        .first()
    )
    if not verified:
        return False, (
            "Identité non vérifiée : aucune pièce contrôlée n'est enregistrée pour ce client. "
            "L'analyse reste indicative."
        )

    # LOT 2D — seules les pièces OBLIGATOIRES expirées ou rejetées invalident
    # l'analyse. Une pièce facultative (bulletin de salaire, relevé, photo...)
    # ne doit jamais bloquer tout le dossier.
    from datetime import date

    from sqlalchemy import func

    from app.services.documents import MANDATORY_DOCUMENT_TYPES

    invalid_mandatory = (
        db.query(DocumentAttachment)
        .filter(
            DocumentAttachment.customer_id == application.customer_id,
            func.lower(DocumentAttachment.document_type).in_(tuple(MANDATORY_DOCUMENT_TYPES)),
            (
                (DocumentAttachment.expiry_date.is_not(None))
                & (DocumentAttachment.expiry_date < date.today())
            )
            | (DocumentAttachment.status.in_(["expire", "rejete"])),
        )
        .first()
    )
    if invalid_mandatory is not None:
        return False, (
            f"Pièce obligatoire expirée ou rejetée ({invalid_mandatory.document_type}) : "
            "le dossier ne peut pas être analysé tant qu'une pièce valide ne l'a pas remplacée."
        )
    return True, None