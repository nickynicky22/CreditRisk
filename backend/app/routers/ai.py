"""LOT 4 — explication assistée d'un dossier déjà instruit.

Le résultat des règles (indice, seuils, décision suggérée, règles bloquantes)
est renvoyé séparément du texte d'explication. L'IA ne peut pas modifier la
décision : en cas de contradiction, les règles l'emportent, l'écart est signalé
dans la réponse et journalisé.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.access import ensure_application_access
from app.auth.dependencies import get_current_user
from app.database import get_db
from app.demo.guards import deny_in_demo
from app.models import (
    AffordabilityAssessment, CreditDecision, CreditScore, Customer, DecisionRule,
    LoanApplication, User,
)
from app.services import ai_assistant
from app.services.ai_rate_limit import check_ai_rate_limit
from app.services.audit import write_audit_log
from app.services.rule_referential import load_rule_referential

logger = logging.getLogger("creditrisk.ai")

router = APIRouter(
    prefix="/ai",
    tags=["Assistant IA (hors décision)"],
    dependencies=[Depends(deny_in_demo)],
)


class LoanSummaryOut(BaseModel):
    application_id: str
    mode: str
    provider: str
    model: str
    referential_version: str
    summary: str
    structured: dict
    rules: dict
    alignment: str
    conflict: dict | None = None
    fallback: dict | None = None
    usage: dict[str, int] = Field(default_factory=dict)


def _stored_referential(decision_row: CreditDecision, db: Session) -> dict:
    snapshot = decision_row.rules_snapshot if isinstance(decision_row.rules_snapshot, dict) else {}
    stored = snapshot.get("referential")
    if isinstance(stored, dict) and stored.get("code"):
        return stored
    return load_rule_referential(db).as_dict()


def _rule_results(decision_row: CreditDecision, db: Session) -> list[dict]:
    snapshot = decision_row.rules_snapshot if isinstance(decision_row.rules_snapshot, dict) else {}
    nested = snapshot.get("rules")
    rules_map = nested if isinstance(nested, dict) else snapshot
    codes = list(decision_row.applied_rule_codes or rules_map.keys())
    database_rules = {
        rule.rule_code: rule
        for rule in db.query(DecisionRule).filter(DecisionRule.rule_code.in_(codes)).all()
    }
    results: list[dict] = []
    for code in codes:
        saved = rules_map.get(code) if isinstance(rules_map.get(code), dict) else {}
        rule = database_rules.get(code)
        results.append({
            "code": code,
            "label": rule.rule_label if rule is not None else code,
            "threshold": (
                saved.get("threshold")
                if saved.get("threshold") is not None
                else (str(rule.threshold_value) if rule and rule.threshold_value is not None else None)
            ),
            "passed": bool(saved.get("passed", True)),
            "blocking": bool(
                saved.get("blocking")
                if saved.get("blocking") is not None
                else (rule.is_blocking if rule is not None else False)
            ),
        })
    return results


@router.post("/loans/{application_id}/summary", response_model=LoanSummaryOut)
def summarize_loan_application(
    application_id: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Explication d'un dossier, sans identifiant client et sans pouvoir décider."""
    application = db.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    if not application:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable")
    ensure_application_access(current_user, application, request)

    customer = db.query(Customer).filter(Customer.id == application.customer_id).first()
    if customer is not None and customer.client_type == "personne_morale":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                "L'explication assistée de ce lot porte sur les personnes physiques. "
                "Une personne morale dispose de l'analyse par ratios et du rapport PDF."
            ),
        )

    retry_after = check_ai_rate_limit(current_user.id)
    if retry_after is not None:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Limite de requêtes d'explication atteinte. Réessayez plus tard.",
            headers={"Retry-After": str(retry_after)},
        )

    score_row = db.query(CreditScore).filter(CreditScore.loan_application_id == application.id).first()
    afford_row = (
        db.query(AffordabilityAssessment)
        .filter(AffordabilityAssessment.loan_application_id == application.id)
        .first()
    )
    if not score_row or not afford_row:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Dossier incomplet : le moteur de règles n'a pas produit d'analyse.",
        )

    decision_row = (
        db.query(CreditDecision)
        .filter(CreditDecision.loan_application_id == application.id)
        .order_by(CreditDecision.decided_at.desc())
        .first()
    )
    if not decision_row:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Aucune décision suggérée par les règles : l'explication est indisponible.",
        )

    referential = _stored_referential(decision_row, db)
    rule_results = _rule_results(decision_row, db)
    request_id = getattr(request.state, "request_id", None)

    reply = ai_assistant.explain_loan(
        application,
        score_row,
        afford_row,
        decision_row,
        referential=referential,
        rule_results=rule_results,
    )

    if reply.conflict:
        write_audit_log(
            db,
            "loan_applications",
            application.id,
            "AI_CONTRADICTION",
            current_user.id,
            new_values={
                "referential_version": referential.get("code"),
                "suggested_decision": decision_row.decision_status,
                "rule_codes": reply.conflict.get("rule_codes", []),
                "effective_decision": reply.conflict.get("effective_decision"),
                "ai_provider": reply.provider,
                "ai_model": reply.model,
            },
            request_id=request_id,
        )
        db.commit()
        logger.warning(
            "AI_CONTRADICTION application_id=%s user_id=%s referential=%s rules=%s request_id=%s",
            application.id,
            current_user.id,
            referential.get("code"),
            ",".join(reply.conflict.get("rule_codes") or []),
            request_id,
        )

    logger.info(
        "AI_SUMMARY application_id=%s user_id=%s mode=%s provider=%s model=%s "
        "modele_utilise=%s referential=%s prompt_sha256=%s request_id=%s",
        application.id,
        current_user.id,
        reply.mode,
        reply.provider,
        reply.model,
        reply.fallback_reason or "fournisseur",
        referential.get("code"),
        reply.prompt_sha256,
        request_id,
    )

    blocking_codes = [
        rule["code"] for rule in rule_results if rule["blocking"] and not rule["passed"]
    ]
    return LoanSummaryOut(
        application_id=str(application.id),
        mode=reply.mode,
        provider=reply.provider,
        model=reply.model,
        referential_version=str(referential.get("code") or ""),
        summary=reply.summary,
        structured=reply.structured,
        rules={
            "suggested_decision": decision_row.decision_status,
            "risk_index": score_row.score_final,
            "risk_level": score_row.overall_risk_label,
            "blocking_rule_codes": blocking_codes,
            "referential_version": referential.get("code"),
        },
        alignment=reply.alignment,
        conflict=reply.conflict,
        fallback=(
            {"used": True, "reason": reply.fallback_reason}
            if reply.fallback_used
            else None
        ),
        usage={
            key: int(value)
            for key, value in reply.usage.items()
            if isinstance(value, (int, float))
        },
    )
