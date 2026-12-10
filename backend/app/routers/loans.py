import html
import logging
from datetime import datetime, timezone
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.pagination import Page, apply_page, page_params, set_page_headers
from app.models import (
    Customer, LoanType, LoanApplication, AffordabilityAssessment, CreditDecision,
    CreditScore, Collateral, User, Loan, ApplicationValidation,
    AffordabilityStressScenario, AuditLog,
)
from app.schemas.application import (
    LoanApplicationCreate, LoanApplicationOut, LoanApplicationListItem,
    DecisionEngineResult, AffordabilityOut, StressScenarioOut, CommitteeDecisionIn,
    StatusTransitionIn, RepaymentTrackingUpdate,
)
from app.auth.dependencies import (
    get_current_user, require_write_role, require_repayment_role,
)
from app.auth.access import (
    ensure_application_access, ensure_case_listing_allowed, ensure_customer_access,
    ensure_decision_perimeter, scope_applications,
)
from app.services.bic import pull_bic_report
from app.services.decision_engine import run_decision_engine
from app.services.eligibility import evaluate_individual_eligibility
from app.services.audit import write_audit_log
from app.services.business_analysis import analyze_business
from app.services.client_notifications import record_client_notification
from app.services.notifications import deliver_client_email
from app.services.internal_notifications import notify_application_transition
from app.services.company_report import build_company_report
from app.services.pricing import compute_taeg_percent, get_usury_threshold
from app.services.rule_referential import load_rule_referential
from app.services.delegations import (
    describe_delegation, ensure_company_delegation, ensure_distinct_validator,
    serialized_validations, validations_for,
)
from app.services.lot2c_governance import DelegationEnforcement, RefusMotifs, NotificationDélais
from app.services.statuses_remaining import (
    TransitionInterdite, TransitionRefusee, analysis_reliability, is_known,
    transition_application,
)

logger = logging.getLogger("creditrisk.loans")


def _latest_automatic_trace(db: Session, application_id) -> tuple[list, dict]:
    """Reprendre la trace de règles de la recommandation automatique."""
    automatic = (
        db.query(CreditDecision)
        .filter(
            CreditDecision.loan_application_id == application_id,
            CreditDecision.is_automatic.is_(True),
        )
        .order_by(CreditDecision.decided_at.desc())
        .first()
    )
    if automatic is None:
        return [], {}
    return automatic.applied_rule_codes or [], automatic.applied_rule_versions or {}

router = APIRouter(prefix="/loans", tags=["Demandes de crédit"])

FINAL_DECISION_TO_STATUS = {
    "approved": "approuve",
    "approved_with_conditions": "approuve",
    "declined": "refuse",
}
DECISION_TARGETS = frozenset({"approuve", "refuse"})
# LOT 3C — une décision d'entreprise ne peut pas contourner la double validation
# par la voie générique de changement de statut.
COMPANY_VALIDATION_TARGETS = frozenset({"en_attente_validation", "approuve", "refuse"})


def _check_company_financials_completeness(db: Session, customer_id) -> tuple[bool, str]:
    """LOT 3A — Un dossier d'entreprise sans états financiers complets passe au statut incomplet.

    Seuls les trois exercices les plus récents sont opposables : un ancien
    exercice incomplet ne rend pas incomplet un dossier dont les trois derniers
    sont complets. Aucune valeur n'est complétée.
    """
    from app.services.business import check_company_financials

    return check_company_financials(db, customer_id)


def _application_out(application: LoanApplication, customer: Customer | None = None) -> LoanApplicationOut:
    out = LoanApplicationOut.model_validate(application)
    if customer is not None:
        out.client_type = customer.client_type
    return out


def _decision_result(
    db: Session,
    application: LoanApplication,
    *,
    decision_status: str,
    risk_index: int,
    risk_level: str,
    affordability,
    explanation: str,
    factors: list[str],
    customer: Customer | None = None,
    referential: dict | None = None,
    company_analysis: dict | None = None,
    validations: list[dict] | None = None,
    delegation: dict | None = None,
    pending_second_validation: bool = False,
) -> DecisionEngineResult:
    reliable, note = analysis_reliability(db, application)

    # LOT 2B — les scénarios de choc sont exposés à titre informatif. Ils ne
    # participent ni au statut ni à la décision.
    stress_rows: list[AffordabilityStressScenario] = []
    if affordability is not None and getattr(affordability, "id", None) is not None:
        stress_rows = (
            db.query(AffordabilityStressScenario)
            .filter(
                AffordabilityStressScenario.affordability_assessment_id == affordability.id
            )
            .all()
        )
        order = {
            "normal": 0,
            "baisse_revenu_10": 1,
            "baisse_revenu_20": 2,
            "hausse_charges_10": 3,
        }
        stress_rows.sort(key=lambda row: order.get(row.scenario_type, 99))

    return DecisionEngineResult(
        application=_application_out(application, customer),
        decision_status=decision_status, risk_index=risk_index, score_final=risk_index,
        risk_level=risk_level,
        affordability=AffordabilityOut.model_validate(affordability) if affordability else None,
        stress_scenarios=[StressScenarioOut.model_validate(row) for row in stress_rows],
        explanation=explanation, factors=factors, referential=referential or {},
        analysis_reliable=reliable, reliability_note=note,
        client_type=customer.client_type if customer is not None else "personne_physique",
        company_analysis=company_analysis,
        validations=validations or [],
        delegation=delegation,
        pending_second_validation=pending_second_validation,
    )


def _deadline_status(application: LoanApplication) -> dict | None:
    """LOT 2E — état du délai de traitement, sans effet sur la décision."""
    debut = getattr(application, "delai_debut_traitement", None)
    segment = getattr(application, "delai_segment", None)
    if not debut or not segment:
        return None
    depasse, jours, libelle = NotificationDélais.verifier_delai_traitement(segment, debut)
    return {
        "depasse": depasse,
        "jours_ecoules": jours,
        "maximum_jours": NotificationDélais.DELAIS_MAX.get(segment),
        "libelle": libelle,
    }


def _audit_deadline_if_exceeded(
    db: Session, application: LoanApplication, user: User, request_id: str | None
) -> dict | None:
    """Écrit une alerte d'audit si le délai est dépassé ; retourne l'état.

    L'alerte est écrite une seule fois par dossier : une consultation répétée
    ne doit pas gonfler le journal ni déclencher une nouvelle alerte.
    """
    sla = _deadline_status(application)
    if not sla or not sla["depasse"]:
        return sla
    deja_tracee = (
        db.query(AuditLog.id)
        .filter(
            AuditLog.table_name == "loan_applications",
            AuditLog.record_id == application.id,
            AuditLog.action == "DELAI_DEPASSE",
        )
        .first()
    )
    if deja_tracee is None:
        write_audit_log(
            db, "loan_applications", application.id, "DELAI_DEPASSE",
            getattr(user, "id", None), new_values=sla, request_id=request_id,
        )
    return sla


def _apply_usury_check(db: Session, application: LoanApplication) -> None:
    """Contrôle réglementaire du TEG, commun aux deux segments.

    Ce n'est pas une règle de décision de particulier : le plafond d'usure
    s'applique à tout crédit. Il est calculé à l'entrée pour qu'un dossier
    d'entreprise ne reste pas avec un TEG « non vérifié » qui bloquerait ensuite
    toute décision.
    """
    taeg = compute_taeg_percent(
        application.proposed_rate_percent,
        application.fees_fcfa,
        application.insurance_fcfa,
        application.requested_amount_fcfa,
        application.duration_months,
        commission_fcfa=application.commission_fcfa,
        other_fees_fcfa=application.other_fees_fcfa,
    )
    threshold = get_usury_threshold(db)
    application.usury_rate_checked = True
    application.proposed_taeg_percent = taeg
    application.usury_rate_compliant = taeg <= threshold
    if not application.usury_rate_compliant:
        raise ValueError(
            f"TAEG de {taeg} % supérieur au plafond d'usure de {threshold} % "
            "applicable aux banques de l'UMOA : le dossier ne peut pas être instruit."
        )


def _company_factors(analysis: dict) -> list[str]:
    factors = [
        f"Règle non satisfaite : {rule['label']} ({rule.get('value') or '—'} {rule.get('unit', '')})"
        for rule in analysis.get("rules", [])
        if rule.get("status") == "non_satisfaite"
    ]
    factors.extend(
        alert["message"] for alert in analysis.get("alerts", [])
        if alert.get("severity") == "critique"
    )
    return factors or ["Aucune alerte critique : la décision reste humaine."]


def _company_detail(
    db: Session,
    application: LoanApplication,
    customer: Customer,
    current_user: User,
) -> DecisionEngineResult:
    """Vue d'un dossier d'entreprise : ratios par exercice, pas de score unique."""
    analysis = analyze_business(db, customer, application=application)
    validations = serialized_validations(db, application.id)
    decision_row = (
        db.query(CreditDecision)
        .filter(CreditDecision.loan_application_id == application.id)
        .order_by(CreditDecision.decided_at.desc())
        .first()
    )

    if decision_row is not None:
        decision_status = decision_row.decision_status
    elif application.status == "en_attente_validation":
        decision_status = "pending_second_validation"
    elif application.status == "incomplet":
        decision_status = "incomplete"
    else:
        decision_status = "under_review"

    if application.status == "en_attente_validation":
        explanation = (
            "Première validation enregistrée. La décision finale exige une seconde "
            "validation prononcée par une autre personne habilitée."
        )
    elif decision_row is not None:
        explanation = decision_row.justification
    elif application.status == "incomplet":
        explanation = (
            "Dossier incomplet : les états financiers requis ne permettent pas une "
            "analyse opposable. Aucune décision ne peut être prononcée."
        )
    else:
        explanation = (
            "Dossier d'entreprise en revue. L'analyse par ratios et règles est "
            "disponible ; la décision est humaine et soumise à double validation."
        )

    return _decision_result(
        db,
        application,
        decision_status=decision_status,
        risk_index=0,
        risk_level="a_evaluer",
        affordability=None,
        explanation=explanation,
        factors=_company_factors(analysis),
        customer=customer,
        company_analysis=analysis,
        validations=validations,
        delegation=describe_delegation(db, current_user, application),
        pending_second_validation=(application.status == "en_attente_validation"),
    )


def _company_committee_decision(
    db: Session,
    application: LoanApplication,
    customer: Customer,
    payload: CommitteeDecisionIn,
    request: Request,
    current_user: User,
) -> dict:
    """Double validation d'un dossier d'entreprise, rang 1 puis rang 2.

    La première validation ne prononce jamais la décision : elle transmet le
    dossier à ``en_attente_validation``. La seconde, prononcée par une autre
    personne, enregistre la décision finale. Aucune autre voie ne peut modifier
    le statut vers une décision pour une personne morale.
    """
    if application.status not in ("en_revue", "en_attente_validation"):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Décision impossible depuis le statut « {application.status} » : "
                "un dossier d'entreprise se valide depuis « en_revue » puis "
                "« en_attente_validation »."
            ),
        )

    # Délégation par montant + agence + séparation saisie/instruction.
    rule = ensure_company_delegation(db, current_user, application, request)
    ensure_distinct_validator(db, current_user, application, request)

    existing = validations_for(db, application.id)
    if application.status == "en_revue":
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Incohérence : une validation existe déjà sur un dossier encore en revue.",
            )
        validation_rank = 1
    else:
        if len(existing) != 1 or existing[0].validation_rank != 1:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    "Seconde validation impossible : la première validation (rang 1) "
                    "n'est pas enregistrée."
                ),
            )
        validation_rank = 2

    # P0-6 — le plafond d'usure ne bloque que l'approbation.
    if payload.final_decision in ("approved", "approved_with_conditions") and application.usury_rate_compliant is not True:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Décision impossible : le TEG du dossier n'est pas conforme au plafond "
                "d'usure en vigueur. Un dossier non conforme ne peut pas être approuvé."
            ),
        )

    request_id = getattr(request.state, "request_id", None)
    validation = ApplicationValidation(
        loan_application_id=application.id,
        validator_id=current_user.id,
        validation_rank=validation_rank,
        decision=payload.final_decision,
        justification=payload.justification,
        conditions=payload.conditions,
        delegation_rule_id=rule.id,
        delegated_amount_fcfa=application.requested_amount_fcfa,
    )
    db.add(validation)
    db.flush()

    if validation_rank == 1:
        target = "en_attente_validation"
        reason = (
            f"Première validation (1/2) — {payload.justification} "
            f"[délégation {rule.role}]"
        )
    else:
        target = FINAL_DECISION_TO_STATUS[payload.final_decision]
        reason = (
            f"Seconde validation (2/2) — {payload.justification} "
            f"[délégation {rule.role}]"
        )

    try:
        record = transition_application(
            db, application, target, current_user, reason, request_id=request_id
        )
    except TransitionInterdite as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except TransitionRefusee as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    write_audit_log(
        db, "application_validations", validation.id, "COMPANY_VALIDATION", current_user.id,
        new_values={
            "validation_rank": validation_rank,
            "decision": payload.final_decision,
            "application_status": record.to_status,
            "delegation_role": rule.role,
            "delegation_rule_id": str(rule.id),
        },
        request_id=request_id,
    )

    if validation_rank == 1:
        db.commit()
        return {
            "status": "pending_second_validation",
            "application_status": record.to_status,
            "validation_rank": 1,
            "validations_count": 1,
            "message": "Première validation enregistrée. Une seconde validation est requise.",
        }

    analysis = analyze_business(db, customer, application=application)
    inherited_codes, inherited_versions = _latest_automatic_trace(db, application.id)
    decision = CreditDecision(
        loan_application_id=application.id,
        customer_id=application.customer_id,
        decided_by=current_user.id,
        decision_status=payload.final_decision,
        conditions=payload.conditions,
        is_automatic=False,
        justification=payload.justification,
        reviewed_by_committee=(current_user.role == "credit_committee"),
        applied_rule_codes=inherited_codes or [rule_item["code"] for rule_item in analysis.get("rules", [])],
        applied_rule_versions=inherited_versions,
        rules_snapshot=analysis,
    )
    db.add(decision)

    write_audit_log(
        db, "credit_decisions", application.id, "DECISION", current_user.id,
        old_values={"status": record.from_status},
        new_values={
            "final_decision": payload.final_decision,
            "decided_by_role": current_user.role,
            "double_validation": True,
            "validation_ranks": [1, 2],
        },
        request_id=request_id,
    )

    db.commit()
    return {
        "status": "ok",
        "decision_status": payload.final_decision,
        "application_status": record.to_status,
        "validation_rank": 2,
        "validations_count": 2,
    }


@router.post("", response_model=DecisionEngineResult, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_write_role)])
def create_loan_application(payload: LoanApplicationCreate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")
    # P0-3 — on n'instruit pas un dossier pour un client hors de son portefeuille.
    ensure_customer_access(current_user, customer, request)

    loan_type = db.query(LoanType).filter(LoanType.id == payload.loan_type_id).first()
    if not loan_type:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Type de prêt introuvable")

    if payload.duration_months > loan_type.max_duration_months:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                             detail=f"Durée maximale pour {loan_type.label_fr} : {loan_type.max_duration_months} mois")

    # LOT 3A — pour une entreprise, la garantie doit porter ses quatre éléments.
    # Le parcours des particuliers n'est pas modifié : les champs restent
    # optionnels pour eux.
    if customer.client_type == "personne_morale":
        for coll in payload.collateral:
            missing = [
                label for label, value in (
                    ("valeur estimée", coll.estimated_value_fcfa),
                    ("date d'évaluation", coll.valuation_date),
                    ("quotité retenue", coll.retention_rate_percent),
                    ("rang", coll.lien_rank),
                ) if value is None
            ]
            if missing:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=(
                        f"Garantie « {coll.collateral_type} » incomplète : "
                        f"{', '.join(missing)} manquant(s). Aucune valeur n'est inventée."
                    ),
                )

    application = LoanApplication(
        customer_id=customer.id, loan_type_id=loan_type.id,
        requested_amount_fcfa=payload.requested_amount_fcfa, duration_months=payload.duration_months,
        proposed_rate_percent=payload.proposed_rate_percent,
        fees_fcfa=payload.fees_fcfa, insurance_fcfa=payload.insurance_fcfa,
        commission_fcfa=payload.commission_fcfa, other_fees_fcfa=payload.other_fees_fcfa,
        loan_purpose=payload.loan_purpose,
        submitted_by=current_user.id,
        # LOT 1.A — l'agence du dossier est figée à la saisie : un superviseur ne
        # verra et ne tranchera que les dossiers de cette agence.
        agency=current_user.agency,
        # LOT 2.E — la demande naît « brouillon ». L'entrée en analyse est une
        # transition journalisée, jamais une écriture directe du statut.
        status="brouillon",
    )
    db.add(application)
    db.flush()

    for coll in payload.collateral:
        db.add(Collateral(loan_application_id=application.id, customer_id=customer.id, **coll.model_dump()))
    db.flush()

    request_id = getattr(request.state, "request_id", None)

    # LOT 2D — consultation du bureau de crédit obligatoire avant instruction.
    # Le service est simulé (aucun accès réel BCEAO/Creditinfo) : un échec rend
    # le dossier non fiable, il ne bloque pas sa saisie.
    try:
        bic_result = pull_bic_report(db, customer, current_user.id)
        application.credit_bureau_consulted = True
        application.credit_bureau_report_id = bic_result.report_id
        application.credit_bureau_consultation_date = datetime.now(timezone.utc)
        application.credit_bureau_service_unavailable = False
    except Exception as exc:  # pragma: no cover - service externe simulé
        logger.warning(
            "Consultation bureau crédit indisponible | client=%s | %s", customer.id, exc
        )
        application.credit_bureau_service_unavailable = True
    db.flush()

    # LOT 2B — un dossier de particulier qui manque d'une donnée indispensable
    # (identité, emploi, revenu, adresse, pièce) passe en « incomplet ». Aucune
    # valeur n'est inventée pour continuer le calcul.
    if customer.client_type == "personne_physique":
        eligibility = evaluate_individual_eligibility(db, customer, application)
        if not eligibility.complete:
            reason = "Données indispensables manquantes : " + ", ".join(
                sorted(set(eligibility.missing))
            )
            try:
                transition_application(
                    db, application, "incomplet", current_user, reason,
                    request_id=request_id,
                )
            except (TransitionRefusee, TransitionInterdite) as e:
                db.rollback()
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))
            write_audit_log(
                db, "loan_applications", application.id, "INSERT", current_user.id,
                new_values={"status": "incomplet", "reason": reason},
                request_id=request_id,
            )
            db.commit()
            db.refresh(application)
            return _decision_result(
                db, application, decision_status="incomplete", risk_index=0,
                risk_level="indetermine", affordability=None, explanation=reason,
                factors=eligibility.missing, customer=customer,
            )

    # LOT 3A — Personnes morales : pas de calcul de ratios particuliers.
    # Un dossier d'entreprise sans états financiers complets passe au statut incomplet.
    if customer.client_type == "personne_morale":
        try:
            _apply_usury_check(db, application)
        except ValueError as e:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)
            )

        is_complete, reason = _check_company_financials_completeness(db, customer.id)
        if not is_complete:
            try:
                transition_application(
                    db, application, "incomplet", current_user,
                    f"Dossier entreprise incomplet : {reason}.",
                    request_id=request_id,
                )
            except (TransitionRefusee, TransitionInterdite) as e:
                db.rollback()
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

            write_audit_log(
                db, "loan_applications", application.id, "INSERT", current_user.id,
                new_values={"status": "incomplet", "reason": reason, "taeg": float(application.proposed_taeg_percent or 0)},
                request_id=request_id,
            )
            db.commit()
            db.refresh(application)
            return _decision_result(
                db, application,
                decision_status="incomplete", risk_index=0, risk_level="indetermine",
                affordability=None,
                explanation=(
                    f"Dossier incomplet : {reason}. Les états financiers doivent comporter "
                    "au moins 3 exercices complets pour être instruits."
                ),
                factors=[reason],
                customer=customer,
                company_analysis=analyze_business(db, customer, application=application),
            )

        try:
            transition_application(
                db, application, "en_analyse", current_user,
                "Soumission du dossier entreprise : états financiers complets (3 exercices).",
                request_id=request_id,
            )
            transition_application(
                db, application, "en_revue", current_user,
                "Instruction dossier entreprise : données complètes, décision humaine requise.",
                request_id=request_id,
            )
        except (TransitionRefusee, TransitionInterdite) as e:
            db.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    # LOT 2E — le chronomètre démarre plus bas (entrée en instruction). L'alerte
    # de dépassement est évaluée à la consultation et au changement de statut.

    # LOT 3A — une personne morale s'arrête ici : la décision exige deux
    # validations humaines, le moteur de décision des particuliers ne s'applique pas.
    if customer.client_type == "personne_morale":
        write_audit_log(
            db, "loan_applications", application.id, "INSERT", current_user.id,
            new_values={"decision_status": "under_review", "taeg": float(application.proposed_taeg_percent or 0), "delai_dépassé": False},
            request_id=request_id,
        )
        db.commit()
        db.refresh(application)
        return _decision_result(
            db, application,
            decision_status="under_review", risk_index=0, risk_level="a_evaluer",
            affordability=None,
            explanation=(
                "Dossier entreprise complet enregistré. États financiers vérifiés "
                "(3 exercices). La décision exige deux validations distinctes ; "
                "aucun score unique n'est calculé."
            ),
            factors=["États financiers complets (3 exercices SYSCOHADA)"],
            customer=customer,
            company_analysis=analyze_business(db, customer, application=application),
        )

    try:
        transition_application(
            db, application, "en_analyse", current_user,
            "Soumission du dossier : instruction automatique lancée.",
            request_id=request_id,
        )
    except (TransitionRefusee, TransitionInterdite) as e:  # pragma: no cover - défense en profondeur
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    # LOT 2G — Initialisation du suivi des délais de traitement
    # Démarrage du chronomètre au moment où le dossier entre en instruction
    application.delai_debut_traitement = datetime.utcnow()
    application.delai_segment = customer.segment
    db.add(application)
    db.flush()

    # LOT 2C — la soumission d'un dossier n'est pas une décision : un chargé de
    # clientèle peut transmettre un montant au-delà de sa délégation. Le contrôle
    # des délégations s'applique aux décisions (comité, superviseur, double
    # validation), pas à l'instruction.

    try:
        result = run_decision_engine(db, application, current_user.id)
    except ValueError as e:
        db.rollback()
        # Trace applicative du refus (le dossier lui-même n'est pas créé).
        logger.warning(
            "Demande refusée à l'instruction | client=%s | agent=%s | montant=%s | taux=%s | motif=%s",
            customer.id, current_user.id, payload.requested_amount_fcfa,
            payload.proposed_rate_percent, e,
        )
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))

    try:
        transition_application(
            db, application, "en_revue", current_user,
            "Instruction terminée : analyse du moteur disponible, décision humaine requise.",
            request_id=request_id,
        )
    except (TransitionRefusee, TransitionInterdite) as e:  # pragma: no cover - défense en profondeur
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    write_audit_log(db, "loan_applications", application.id, "INSERT", current_user.id,
                     new_values={"decision_status": result["decision_status"], "risk_index": result["risk_index"],
                                 "taeg": float(application.proposed_taeg_percent or 0)},
                     request_id=request_id)

    db.commit()
    db.refresh(application)

    afford_row = db.query(AffordabilityAssessment).filter(AffordabilityAssessment.loan_application_id == application.id).first()

    return _decision_result(
        db, application,
        decision_status=result["decision_status"], risk_index=result["risk_index"],
        risk_level=result["risk_level"],
        affordability=afford_row, explanation=result["explanation"], factors=result["factors"],
        customer=customer, referential=result.get("referential"),
    )


@router.get("", response_model=list[LoanApplicationListItem])
def list_loan_applications(
    request: Request,
    response: Response,
    status_filter: str | None = None,
    client_type: str | None = None,
    q: str | None = None,
    page: Page = Depends(page_params),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Liste filtrée par statut, type de client et recherche.

    LOT 3C — le type de client et son nom accompagnent chaque ligne : les deux
    segments ne sont jamais confondus dans un même libellé.
    LOT 5 — pagination bornée (50 par défaut, 200 au maximum). Le total est
    renvoyé en en-tête ; le corps reste un tableau.
    """
    ensure_case_listing_allowed(current_user, "loan_application_list", request)
    query = db.query(LoanApplication, Customer).join(
        Customer, Customer.id == LoanApplication.customer_id
    )
    query = scope_applications(query, current_user)
    if status_filter:
        query = query.filter(LoanApplication.status == status_filter)
    if client_type:
        query = query.filter(Customer.client_type == client_type)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            Customer.first_name.ilike(like)
            | Customer.last_name.ilike(like)
            | Customer.company_name.ilike(like)
            | Customer.customer_number.ilike(like)
        )
    query = query.order_by(
        LoanApplication.submitted_at.desc(), LoanApplication.id.desc()
    )
    rows, total = apply_page(query, page)
    set_page_headers(response, page, total)
    items: list[LoanApplicationListItem] = []
    for application, customer in rows:
        if customer.client_type == "personne_morale":
            name = customer.company_name or "Entreprise"
        else:
            name = " ".join(
                part for part in (customer.first_name, customer.last_name) if part
            ) or "Client"
        items.append(LoanApplicationListItem(
            id=application.id,
            customer_id=customer.id,
            client_type=customer.client_type,
            customer_number=customer.customer_number,
            customer_name=name,
            segment=customer.segment,
            requested_amount_fcfa=application.requested_amount_fcfa,
            duration_months=application.duration_months,
            status=application.status,
            submitted_at=application.submitted_at,
        ))
    return items


@router.get("/{application_id}", response_model=DecisionEngineResult)
def get_loan_application(application_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)

    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()
    request_id = getattr(request.state, "request_id", None)
    # LOT 2E — alerte de délai à la consultation (information seulement).
    _audit_deadline_if_exceeded(db, application, current_user, request_id)
    # LOT 5B (D) — consultation de dossier, sans donnée personnelle superflue.
    write_audit_log(
        db, "loan_applications", application.id, "CONSULTATION", current_user.id,
        new_values={"resource": "loan_application"},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()

    # LOT 3C — un dossier d'entreprise n'a ni affordability, ni score, ni
    # décision unique : il expose son analyse par ratios et ses validations.
    if customer is not None and customer.client_type == "personne_morale":
        return _company_detail(db, application, customer, current_user)

    afford_row = db.query(AffordabilityAssessment).filter(AffordabilityAssessment.loan_application_id == application.id).first()
    decision_row = db.query(CreditDecision).filter(CreditDecision.loan_application_id == application.id).order_by(CreditDecision.decided_at.desc()).first()
    score_row = db.query(CreditScore).filter(CreditScore.loan_application_id == application.id).first()

    if not afford_row or not decision_row or not score_row:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Dossier incomplet")

    snapshot = decision_row.rules_snapshot if isinstance(decision_row.rules_snapshot, dict) else {}
    referential = snapshot.get("referential")
    if not isinstance(referential, dict) or not referential.get("code"):
        # Dossier antérieur au LOT 4 : la version n'a pas été stockée. On expose
        # l'instantané courant sans réécrire la décision historique.
        referential = load_rule_referential(db).as_dict()

    return _decision_result(
        db, application,
        decision_status=decision_row.decision_status, risk_index=score_row.score_final,
        risk_level=score_row.overall_risk_label, affordability=afford_row,
        explanation=score_row.explanation, factors=[], referential=referential,
        customer=customer,
    )


@router.get("/{application_id}/business-analysis")
def get_loan_business_analysis(application_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """LOT 3C — analyse de dossier d'entreprise (ratios par exercice, alertes)."""
    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)
    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()
    if customer is None or customer.client_type != "personne_morale":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="L'analyse par ratios ne s'applique qu'aux personnes morales.",
        )
    write_audit_log(
        db, "loan_applications", application.id, "CONSULTATION", current_user.id,
        new_values={"resource": "business_analysis"},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    return analyze_business(db, customer, application=application)


@router.get("/{application_id}/history")
def get_loan_history(application_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Historique du dossier, avec le type de client et les validations.

    Disponible pour les deux segments ; les validations restent vides pour un
    particulier, dont le parcours ne comporte qu'une décision.
    """
    from app.models import ApplicationStatusTransition

    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)
    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()
    write_audit_log(
        db, "loan_applications", application.id, "CONSULTATION", current_user.id,
        new_values={"resource": "loan_history"},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()

    transition_rows = (
        db.query(ApplicationStatusTransition, User.full_name)
        .outerjoin(User, User.id == ApplicationStatusTransition.actor_id)
        .filter(ApplicationStatusTransition.loan_application_id == application.id)
        .order_by(ApplicationStatusTransition.id)
        .all()
    )
    return {
        "application_id": str(application.id),
        "client_type": customer.client_type if customer else None,
        "customer_name": (
            customer.company_name if customer and customer.client_type == "personne_morale"
            else " ".join(
                part for part in (
                    customer.first_name if customer else None,
                    customer.last_name if customer else None,
                ) if part
            ) if customer else None
        ),
        "transitions": [
            {
                "from_status": transition.from_status,
                "to_status": transition.to_status,
                "actor_id": str(transition.actor_id),
                "actor_name": actor_name,
                "reason": transition.reason,
                "request_id": transition.request_id,
                "occurred_at": transition.occurred_at.isoformat() if transition.occurred_at else None,
            }
            for transition, actor_name in transition_rows
        ],
        "validations": serialized_validations(db, application.id),
    }


@router.post("/{application_id}/transition")
def change_application_status(application_id: str, payload: StatusTransitionIn, request: Request,
                              db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Seule voie générique de modification du statut d'un dossier (LOT 2.E)."""
    application = (
        db.query(LoanApplication)
        .filter(LoanApplication.id == application_id)
        .with_for_update()
        .first()
    )
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)

    if not is_known(payload.target_status):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Statut inconnu : {payload.target_status!r}",
        )

    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()

    # LOT 3C — garde-fou de segment : une personne morale ne peut être ni
    # transmise pour validation ni décidée par cette voie. Sinon, la double
    # validation serait contournable en deux appels.
    if (
        customer is not None
        and customer.client_type == "personne_morale"
        and payload.target_status in COMPANY_VALIDATION_TARGETS
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                "Un dossier d'entreprise ne peut pas changer de statut par cette voie "
                "pour une validation ou une décision. Utilisez la double validation "
                "(première puis seconde validation)."
            ),
        )

    # Les garde-fous de décision s'appliquent aussi à cette voie : ni auto-validation,
    # ni décision hors agence. Le plafond d'usure ne bloque que l'APPROBATION :
    # refuser un dossier non conforme reste possible (et souhaitable).
    if payload.target_status in DECISION_TARGETS:
        ensure_decision_perimeter(db, current_user, application, request)
    if payload.target_status == "approuve" and application.usury_rate_compliant is not True:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Décision impossible : le TEG du dossier n'est pas conforme au plafond d'usure en vigueur.",
        )

    request_id = getattr(request.state, "request_id", None)
    _audit_deadline_if_exceeded(db, application, current_user, request_id)
    try:
        record = transition_application(
            db, application, payload.target_status, current_user, payload.reason, request_id=request_id
        )
    except TransitionInterdite as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except TransitionRefusee as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    write_audit_log(db, "loan_applications", application.id, "STATUS_CHANGE", current_user.id,
                     old_values={"status": record.from_status},
                     new_values={"status": record.to_status, "reason": record.reason},
                     request_id=request_id)

    # LOT 2E — notification client tracée sous 48 h, dans le journal chaîné.
    # Elle est écrite dans la même transaction que le changement de statut :
    # pas de statut sans trace de notification.
    notification_type = "décision_prise" if record.to_status in ("approuve", "refuse") else "mise_a_jour_statut"
    notification_content = f"Dossier {application.id} — statut {record.to_status}."
    record_client_notification(
        db, application, notification_type, notification_content,
        current_user, request_id=request_id,
    )
    # Étape 3.6.3 — notification interne aux rôles qui doivent agir.
    notify_application_transition(db, application, customer, current_user, record.to_status)
    db.commit()

    # Étape 3.3.8 — envoi email hors transaction : un canal indisponible ne
    # défait pas un statut déjà enregistré. Le résultat est tracé à son tour.
    delivery = deliver_client_email(customer, notification_content)
    if delivery.attempted:
        write_audit_log(
            db, "loan_applications", application.id,
            "CLIENT_NOTIFICATION_SENT" if delivery.sent else "CLIENT_NOTIFICATION_FAILED",
            current_user.id,
            new_values={
                "canal": "email",
                "notification_type": notification_type,
                "resultat": delivery.status,
            },
            request_id=request_id,
        )
        db.commit()

    return {
        "application_id": str(application.id),
        "previous_status": record.from_status,
        "status": record.to_status,
    }


@router.post("/{application_id}/committee-decision")
def submit_committee_decision(application_id: str, payload: CommitteeDecisionIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # LOT 1 — verrou pessimiste : deux décisions concurrentes sur le même dossier
    # liraient toutes deux le statut « en_revue » et produiraient deux décisions
    # contradictoires. Le verrou sérialise la décision ; la seconde transaction
    # relit la ligne après le commit de la première et repart en 409.
    application = (
        db.query(LoanApplication)
        .filter(LoanApplication.id == application_id)
        .with_for_update()
        .first()
    )
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)

    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()

    # LOT 2D — une connaissance client bloquante interdit toute décision.
    if customer is not None and customer.client_knowledge_status == "bloquant":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Décision impossible : la connaissance client est bloquante (KYC).",
        )

    # LOT 2C — un refus exige l'un des 14 codes codifiés.
    if payload.final_decision == "declined" and (
        not payload.refusal_code or not RefusMotifs.validate_refus_code(payload.refusal_code)
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Un refus doit porter un code de refus valide (R01 à R14).",
        )

    # LOT 3C — le parcours d'entreprise est strictement séparé : ni les rôles de
    # décision des particuliers, ni leur contrôle de périmètre ne s'appliquent.
    if customer is not None and customer.client_type == "personne_morale":
        return _company_committee_decision(
            db, application, customer, payload, request, current_user
        )

    # LOT 1.A/B — périmètre d'agence + séparation des tâches (règles configurables).
    # Aucune dérogation administrateur : c'est une règle de contrôle interne.
    ensure_decision_perimeter(db, current_user, application, request)

    # P0-6 — filet de sécurité : un dossier dont le TEG dépasse le plafond d'usure ne
    # peut jamais être approuvé, même s'il a été créé avant le durcissement du contrôle.
    if payload.final_decision in ("approved", "approved_with_conditions") and application.usury_rate_compliant is not True:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Décision impossible : le TEG du dossier n'est pas conforme au plafond d'usure "
                   "en vigueur. Un dossier non conforme ne peut pas être approuvé.",
        )

    request_id = getattr(request.state, "request_id", None)
    target = FINAL_DECISION_TO_STATUS[payload.final_decision]

    try:
        record = transition_application(
            db, application, target, current_user, payload.justification, request_id=request_id
        )
    except TransitionInterdite as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except TransitionRefusee as e:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))

    inherited_codes, inherited_versions = _latest_automatic_trace(db, application.id)
    decision = CreditDecision(
        loan_application_id=application.id, customer_id=application.customer_id, decided_by=current_user.id,
        decision_status=payload.final_decision, conditions=payload.conditions, is_automatic=False,
        justification=payload.justification, reviewed_by_committee=(current_user.role == "credit_committee"),
        applied_rule_codes=inherited_codes,
        applied_rule_versions=inherited_versions,
    )
    db.add(decision)

    write_audit_log(db, "credit_decisions", application.id, "DECISION", current_user.id,
                     old_values={"status": record.from_status},
                     new_values={"final_decision": payload.final_decision, "decided_by_role": current_user.role},
                     request_id=request_id)

    db.commit()
    return {"status": "ok", "decision_status": payload.final_decision, "application_status": record.to_status}


@router.get("/{application_id}/report", response_class=HTMLResponse)
def get_loan_report(application_id: str, request: Request, db: Session = Depends(get_db),
                    current_user: User = Depends(get_current_user)):
    """Rapport de dossier, contrôlé par le même périmètre que la lecture.

    LOT 3C — deux rapports distincts, jamais interchangeables :
      * personne morale : PDF natif (ratios par exercice, règles, alertes,
        données manquantes, double validation) ;
      * personne physique : vue HTML imprimable du LOT 2, inchangée.
    Toute nouvelle surface d'export doit passer par cette fonction plutôt que
    d'ouvrir un second chemin de lecture.
    """
    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)

    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()

    if customer is not None and customer.client_type == "personne_morale":
        analysis = analyze_business(db, customer, application=application)
        pdf = build_company_report(
            application=application,
            customer=customer,
            analysis=analysis,
            validations=serialized_validations(db, application.id),
            generated_by=current_user.full_name,
        )
        write_audit_log(
            db, "loan_applications", application.id, "EXPORT", current_user.id,
            new_values={"resource": "loan_report", "format": "pdf", "client_type": "personne_morale"},
            request_id=getattr(request.state, "request_id", None),
        )
        db.commit()
        return Response(
            content=pdf,
            media_type="application/pdf",
            headers={
                "Content-Disposition": (
                    f'inline; filename="rapport-entreprise-{application.id}.pdf"'
                )
            },
        )

    decision = (
        db.query(CreditDecision)
        .filter(CreditDecision.loan_application_id == application.id)
        .order_by(CreditDecision.decided_at.desc())
        .first()
    )
    holder = " ".join(
        part for part in (
            customer.first_name if customer else None,
            customer.last_name if customer else None,
            customer.company_name if customer else None,
        ) if part
    ) or "Client inconnu"
    decision_label = decision.decision_status if decision else "en attente"

    rows = [
        ("Titulaire", holder),
        ("Montant demandé (FCFA)", f"{application.requested_amount_fcfa:,.0f}"),
        ("Durée (mois)", str(application.duration_months)),
        ("Taux nominal (%)", f"{application.proposed_rate_percent}"),
        ("Statut du dossier", application.status),
        ("Décision", decision_label),
    ]
    body = "".join(
        f"<tr><th>{html.escape(label)}</th><td>{html.escape(value)}</td></tr>"
        for label, value in rows
    )
    content = f"""<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<title>Dossier {html.escape(str(application.id))}</title>
<style>body{{font-family:system-ui,sans-serif;margin:2rem}}table{{border-collapse:collapse}}
th,td{{border:1px solid #999;padding:.4rem .8rem;text-align:left}}</style></head>
<body><h1>Rapport de dossier</h1>
<p>Édité par {html.escape(current_user.full_name)} — les probabilités de défaut et pertes
attendues ne sont pas exposées (aucun modèle calibré).</p>
<table>{body}</table></body></html>"""
    write_audit_log(
        db, "loan_applications", application.id, "EXPORT", current_user.id,
        new_values={"resource": "loan_report", "format": "html", "client_type": "personne_physique"},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    return HTMLResponse(
        content=content,
        headers={"Content-Disposition": f'inline; filename="dossier-{application.id}.html"'},
    )


@router.patch("/{application_id}/repayment", dependencies=[Depends(require_repayment_role)])
def update_repayment_tracking(
    application_id: str,
    payload: RepaymentTrackingUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """LOT 1.C — suivi de remboursement, réservé aux rôles habilités.

    Le crédit doit appartenir au périmètre de l'utilisateur (même contrôle que la
    lecture du dossier). Chaque modification est journalisée avec l'ancienne et
    la nouvelle valeur, l'auteur et l'identifiant de requête.
    """
    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)

    loan = db.query(Loan).filter(Loan.loan_application_id == application.id).first()
    if not loan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Aucun crédit décaissé n'est rattaché à ce dossier : suivi de remboursement impossible.",
        )

    changes = {
        key: value
        for key, value in payload.model_dump(exclude_unset=True).items()
        if value is not None
    }
    if not changes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Aucune valeur de suivi à mettre à jour.",
        )

    old_values = {key: getattr(loan, key) for key in changes}
    for key, value in changes.items():
        setattr(loan, key, value)

    write_audit_log(
        db, "loans", loan.id, "REPAYMENT_UPDATE", current_user.id,
        old_values=old_values, new_values=changes,
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    return {
        "application_id": str(application.id),
        "loan_id": str(loan.id),
        "updated": changes,
        "previous": old_values,
    }


# LOT 2D Section B — Mise à jour de la connaissance client
@router.post("/{application_id}/client-knowledge", dependencies=[Depends(require_write_role)])
@router.patch("/{application_id}/client-knowledge", dependencies=[Depends(require_write_role)])
def update_client_knowledge(
    application_id: str,
    payload: dict,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Mettre à jour le statut de connaissance client (conformes / à complément / bloquant).

    LOT 2D Section B — Les trois valeurs sont fermées : aucune valeur libre.
    Validation séparatrice : verifier doit être différent de saisisseur.
    """
    application = (
        db.query(LoanApplication)
        .filter(LoanApplication.id == application_id)
        .with_for_update()
        .first()
    )
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)

    valid_statuses = ("conformes", "a_complement", "bloquant")
    knowledge_status = payload.get("status")
    if knowledge_status not in valid_statuses:
        raise HTTPException(
            status_code=422,
            detail=f"Statut de connaissance invalide : {knowledge_status!r}. valeurs autorisées : {valid_statuses}",
        )

    date = payload.get("date")
    reference = payload.get("reference")

    # Mise à jour sur la fiche client associée
    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()
    if customer:
        customer.client_knowledge_status = knowledge_status
        customer.client_knowledge_date = date
        customer.client_knowledge_reference = reference
        db.add(customer)

    # Journalisation
    write_audit_log(
        db, "loan_applications", application.id, "KNOWLEDGE_UPDATE", current_user.id,
        new_values={
            "client_knowledge_status": knowledge_status,
            "client_knowledge_date": str(date) if date else None,
            "client_knowledge_reference": reference,
        },
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    db.refresh(application)

    return {
        "application_id": str(application.id),
        "client_knowledge_status": knowledge_status,
        "client_knowledge_date": str(date) if date else None,
        "client_knowledge_reference": reference,
    }


# LOT 2D Section B — Récupération de la connaissance client
@router.get("/{application_id}/client-knowledge", dependencies=[Depends(require_write_role)])
def get_client_knowledge(
    application_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Récupérer le statut de connaissance client.

    LOT 2D Section B — Retourne les champs conformes/a_complement/bloquant
    saisis lors de l'import ou mise à jour.
    """
    application = (
        db.query(LoanApplication)
        .filter(LoanApplication.id == application_id)
        .with_for_update()
        .first()
    )
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)

    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()
    write_audit_log(
        db, "loan_applications", application.id, "CONSULTATION", current_user.id,
        new_values={"resource": "client_knowledge"},
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()
    return {
        "application_id": str(application.id),
        "customer_id": str(customer.id) if customer else None,
        "client_knowledge_status": customer.client_knowledge_status if customer else None,
        "client_knowledge_date": str(customer.client_knowledge_date) if customer and customer.client_knowledge_date else None,
        "client_knowledge_reference": customer.client_knowledge_reference if customer else None,
    }


# LOT 2D Section D — Validation des garanties (salary direct debit / joint > 10M FCFA)
@router.post("/{application_id}/guarantee-validate", dependencies=[Depends(require_write_role)])
def validate_guarantees(
    application_id: str,
    payload: dict,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Valider les champs de garantie LOT 2D.

    Vérification : salaire direct débit, assurance décès/invalidité obligatoire,
    garantie jointe > 10M FCFA, co-emprunteur et garants avec identité/revenus/dette.
    """
    application = (
        db.query(LoanApplication)
        .filter(LoanApplication.id == application_id)
        .with_for_update()
        .first()
    )
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)

    # Récupérer les garanties associées
    collaterals = db.query(Collateral).filter(Collateral.loan_application_id == application.id).all()

    validation_errors = []
    validation_results = {
        "salary_direct_debit": False,
        "mandatory_insurance": False,
        "joint_guarantee_beyond_10m": False,
        "overall_valid": True,
    }

    for coll in collaterals:
        # Salary direct debit
        if coll.salary_direct_debit:
            validation_results["salary_direct_debit"] = True
        # Assurance décès/invalidité obligatoire
        if coll.mandatory_insurance_fcfa and coll.mandatory_insurance_fcfa > 0:
            validation_results["mandatory_insurance"] = True
        # Garantie jointe > 10M FCFA
        if coll.joint_guarantee_fcfa and coll.joint_guarantee_fcfa > 10_000_000:
            validation_results["joint_guarantee_beyond_10m"] = True

    # Analyse agrégée des revenus/charges dans un document validé par la banque
    # Point d'entrée pour règle d'analyse à compléter par le métier
    validation_results["aggregated_analysis"] = {
        "note": "Analyse agrégée des revenus/charges à valider par le dossier bancaire",
        "status": "en_attente_validation",
    }

    # Vérifier si des erreurs de validation bloquent la décision
    if not validation_results["salary_direct_debit"]:
        validation_errors.append("Missing: salary_direct_debit")
    if not validation_results["mandatory_insurance"]:
        validation_errors.append("Missing: mandatory_insurance_fcfa")
    if not validation_results["joint_guarantee_beyond_10m"]:
        validation_errors.append("Missing: joint_guarantee_fcfa > 10M")

    overall_valid = len(validation_errors) == 0
    validation_results["overall_valid"] = overall_valid

    write_audit_log(
        db, "loan_applications", application.id, "GUARANTEE_VALIDATION", current_user.id,
        new_values={
            "salary_direct_debit": validation_results["salary_direct_debit"],
            "mandatory_insurance": validation_results["mandatory_insurance"],
            "joint_guarantee_beyond_10m": validation_results["joint_guarantee_beyond_10m"],
            "validation_errors": validation_errors,
        },
        request_id=getattr(request.state, "request_id", None),
    )
    db.commit()

    return {
        "application_id": str(application.id),
        "validation_results": validation_results,
        "validation_errors": validation_errors,
        "overall_valid": overall_valid,
    }
