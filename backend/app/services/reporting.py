"""Lot 5C — reporting et tableaux de bord par profil.

Chaque indicateur expose : valeur, formule, période, population (exigence C).
Les agrégats ne reposent que sur les données réelles du système. La direction
ne reçoit aucun champ nominatif (exigence A).
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from io import BytesIO
from typing import Any

from sqlalchemy import func, case, and_, or_, distinct
from sqlalchemy.orm import Session

from app.auth.access import DIRECTION_ROLES, scope_applications, scope_customers
from app.config import settings
from app.models import (
    AuditLog,
    ApplicationValidation,
    CreditDecision,
    CreditScore,
    Customer,
    CustomerIdentification,
    DecisionReason,
    DocumentAttachment,
    Loan,
    LoanApplication,
    LoanType,
    User,
)


def _synthetic_mode() -> bool:
    # Exigence D/C : données de test identifiées tant qu'on n'est pas en production.
    if bool(getattr(settings, "production_mode", False)):
        return False
    return bool(getattr(settings, "synthetic_data_mode", True))


def _synthetic_notice() -> str | None:
    return "données synthétiques" if _synthetic_mode() else None


def _export_mention() -> str:
    return "" if bool(getattr(settings, "production_mode", False)) else "données synthétiques"


def indicator(*, value, formula: str, period: str, population: str, unit: str | None = None, **extra) -> dict[str, Any]:
    out = {
        "value": value,
        "formula": formula,
        "period": period,
        "population": population,
        "calculable": True,
    }
    if unit:
        out["unit"] = unit
    out.update(extra)
    return out


def _period_month(month: str | None) -> tuple[date, date, str]:
    """month = YYYY-MM ; défaut = mois courant (UTC). Retourne (start, end_excl, label)."""
    if month:
        y, m = month.split("-")
        start = date(int(y), int(m), 1)
    else:
        today = datetime.now(timezone.utc).date()
        start = date(today.year, today.month, 1)
    if start.month == 12:
        end = date(start.year + 1, 1, 1)
    else:
        end = date(start.year, start.month + 1, 1)
    return start, end, f"{start.year}-{start.month:02d}"


def _dt_bounds(start: date, end: date):
    return (
        datetime(start.year, start.month, start.day, tzinfo=timezone.utc),
        datetime(end.year, end.month, end.day, tzinfo=timezone.utc),
    )


def _app_scope(db: Session, user: User):
    return scope_applications(db.query(LoanApplication), user)


def _is_direction(user: User) -> bool:
    return getattr(user, "role", None) in DIRECTION_ROLES


def _population_label(user: User) -> str:
    role = getattr(user, "role", None)
    if role in DIRECTION_ROLES:
        return "ensemble des dossiers (agrégats, sans données nominatives)"
    if role == "analyst":
        return "dossiers soumis par l'utilisateur connecté"
    if role in {"supervisor", "back_office"}:
        return f"dossiers de l'agence {getattr(user, 'agency', None) or '(non rattachée)'}"
    return "ensemble des dossiers du périmètre autorisé"


def _safe_float(v):
    if v is None:
        return None
    if isinstance(v, Decimal):
        return float(v)
    try:
        return float(v)
    except Exception:
        return v


def _delay_days(created, reference=None) -> float | None:
    if not created:
        return None
    ref = reference or datetime.now(timezone.utc)
    if getattr(created, "tzinfo", None) is None:
        created = created.replace(tzinfo=timezone.utc)
    if getattr(ref, "tzinfo", None) is None:
        ref = ref.replace(tzinfo=timezone.utc)
    delta = ref - created
    return round(delta.total_seconds() / 86400, 2)


# ---------------------------------------------------------------------------
# Profils (exigence B)
# ---------------------------------------------------------------------------

def dashboard_analyst(db: Session, user: User) -> dict[str, Any]:
    q = _app_scope(db, user)
    rows = q.order_by(LoanApplication.submitted_at.desc().nullslast(), LoanApplication.id.desc()).all()
    now = datetime.now(timezone.utc)
    dossiers = []
    delays = []
    for a in rows:
        d = _delay_days(a.submitted_at, now)
        if d is not None:
            delays.append(d)
        dossiers.append(
            {
                "id": str(a.id),
                "statut": a.status,
                "montant_fcfa": _safe_float(a.requested_amount_fcfa),
                "soumis_le": a.submitted_at.isoformat() if a.submitted_at else None,
                "delai_jours": d,
            }
        )
    pop = _population_label(user)
    period = "à date (données courantes)"
    avg_delay = round(sum(delays) / len(delays), 2) if delays else None
    return {
        "profile": "analyst",
        "synthetic_data": _synthetic_notice(),
        "indicators": {
            "mes_dossiers": indicator(
                value=len(rows),
                formula="COUNT(loan_applications WHERE submitted_by = utilisateur)",
                period=period,
                population=pop,
                unit="dossiers",
            ),
            "delai_moyen_jours": indicator(
                value=avg_delay,
                formula="AVG(now - submitted_at) en jours sur les dossiers de l'analyste",
                period=period,
                population=pop,
                unit="jours",
            ),
        },
        "dossiers": dossiers,
    }


def dashboard_supervisor(db: Session, user: User) -> dict[str, Any]:
    q = _app_scope(db, user)
    rows = q.all()
    pending_status = {"en_revue", "en_attente_validation"}
    pending = [a for a in rows if a.status in pending_status]
    now = datetime.now(timezone.utc)
    by_status: dict[str, int] = {}
    delays = []
    for a in rows:
        by_status[a.status] = by_status.get(a.status, 0) + 1
        d = _delay_days(a.submitted_at, now)
        if d is not None:
            delays.append(d)
    app_ids = [a.id for a in rows]
    derogations = 0
    if app_ids:
        derogations = (
            db.query(func.count(distinct(ApplicationValidation.id)))
            .filter(
                ApplicationValidation.loan_application_id.in_(app_ids),
                ApplicationValidation.decision == "approved_with_conditions",
            )
            .scalar()
            or 0
        )
        # compléter par décisions avec conditions
        derogations += (
            db.query(func.count(distinct(CreditDecision.id)))
            .filter(
                CreditDecision.loan_application_id.in_(app_ids),
                or_(CreditDecision.decision_status == "approved_with_conditions",
                    and_(CreditDecision.conditions.isnot(None), CreditDecision.conditions != "")),
            )
            .scalar()
            or 0
        )
    pop = _population_label(user)
    period = "à date (données courantes)"
    avg_delay = round(sum(delays) / len(delays), 2) if delays else None
    return {
        "profile": "supervisor",
        "synthetic_data": _synthetic_notice(),
        "indicators": {
            "dossiers_en_attente": indicator(
                value=len(pending),
                formula="COUNT(loan_applications WHERE status IN ('en_revue','en_attente_validation') ET périmètre agence)",
                period=period,
                population=pop,
                unit="dossiers",
            ),
            "repartition_statuts": indicator(
                value=by_status,
                formula="COUNT(*) GROUP BY status sur le périmètre",
                period=period,
                population=pop,
            ),
            "delai_moyen_jours": indicator(
                value=avg_delay,
                formula="AVG(now - submitted_at) en jours",
                period=period,
                population=pop,
                unit="jours",
            ),
            "derogations": indicator(
                value=int(derogations),
                formula="COUNT(ApplicationValidation WHERE decision='approved_with_conditions') + COUNT(CreditDecision avec conditions) sur le périmètre",
                period=period,
                population=pop,
                unit="cas",
            ),
        },
        "dossiers_en_attente": [
            {
                "id": str(a.id),
                "statut": a.status,
                "montant_fcfa": _safe_float(a.requested_amount_fcfa),
                "delai_jours": _delay_days(a.submitted_at, now),
            }
            for a in pending
        ],
    }


def dashboard_risques(db: Session, user: User) -> dict[str, Any]:
    # Agrégats globaux (pas de nominatif rendu pour direction; risques = lecture seule).
    period = "à date (données courantes)"
    pop = "ensemble des dossiers (lecture globale risques/contrôle)"

    risk_dist = dict(
        db.query(CreditScore.overall_risk_label, func.count(CreditScore.id))
        .group_by(CreditScore.overall_risk_label)
        .all()
    )
    # motifs de refus (raisons + décisions refusées)
    refusal_reasons = dict(
        db.query(DecisionReason.factor_label, func.count(DecisionReason.id))
        .join(CreditDecision, CreditDecision.id == DecisionReason.credit_decision_id)
        .filter(CreditDecision.decision_status.in_(["refuse", "declined", "REFUSE"]))
        .group_by(DecisionReason.factor_label)
        .order_by(func.count(DecisionReason.id).desc())
        .limit(20)
        .all()
    )
    # concentration par client (agrégée : distribution du nb de dossiers, sans identifiants nominatifs)
    per_customer = (
        db.query(LoanApplication.customer_id, func.count(LoanApplication.id).label("n"))
        .group_by(LoanApplication.customer_id)
        .subquery()
    )
    max_per_client = db.query(func.max(per_customer.c.n)).scalar() or 0
    avg_per_client = db.query(func.avg(per_customer.c.n)).scalar()
    # concentration par produit
    by_product = dict(
        db.query(func.coalesce(LoanType.name, cast_text(LoanApplication.loan_type_id)), func.count(LoanApplication.id))
        .outerjoin(LoanType, LoanType.id == LoanApplication.loan_type_id)
        .group_by(func.coalesce(LoanType.name, cast_text(LoanApplication.loan_type_id)))
        .all()
    )
    # concentration par secteur
    by_sector = dict(
        db.query(func.coalesce(Customer.business_sector, "non_renseigne"), func.count(distinct(LoanApplication.id)))
        .join(Customer, Customer.id == LoanApplication.customer_id)
        .group_by(func.coalesce(Customer.business_sector, "non_renseigne"))
        .all()
    )
    # concentration par agence
    by_agency = dict(
        db.query(func.coalesce(LoanApplication.agency, "non_renseignee"), func.count(LoanApplication.id))
        .group_by(func.coalesce(LoanApplication.agency, "non_renseignee"))
        .all()
    )
    return {
        "profile": "risques",
        "synthetic_data": _synthetic_notice(),
        "indicators": {
            "repartition_niveaux_risque": indicator(
                value={str(k): int(v) for k, v in risk_dist.items()},
                formula="COUNT(CreditScore) GROUP BY overall_risk_label",
                period=period,
                population=pop,
            ),
            "motifs_refus": indicator(
                value={str(k): int(v) for k, v in refusal_reasons.items()},
                formula="COUNT(DecisionReason) JOIN CreditDecision WHERE decision_status refusé GROUP BY factor_label",
                period=period,
                population=pop,
            ),
            "concentration_client": indicator(
                value={"max_dossiers_par_client": int(max_per_client), "moyenne_dossiers_par_client": _safe_float(round(float(avg_per_client), 2) if avg_per_client is not None else None)},
                formula="MAX(COUNT(loan_applications) GROUP BY customer_id), AVG(...) — sans identifiant nominatif",
                period=period,
                population=pop,
            ),
            "concentration_produit": indicator(
                value={str(k): int(v) for k, v in by_product.items()},
                formula="COUNT(loan_applications) GROUP BY type de prêt/produit",
                period=period,
                population=pop,
            ),
            "concentration_secteur": indicator(
                value={str(k): int(v) for k, v in by_sector.items()},
                formula="COUNT(DISTINCT loan_applications) JOIN customers GROUP BY business_sector",
                period=period,
                population=pop,
            ),
            "concentration_agence": indicator(
                value={str(k): int(v) for k, v in by_agency.items()},
                formula="COUNT(loan_applications) GROUP BY agency",
                period=period,
                population=pop,
            ),
        },
    }


def cast_text(col):
    # compat SQLite/PG pour group by sur id smallint
    try:
        from sqlalchemy import cast, String
        return cast(col, String)
    except Exception:
        return col


def dashboard_direction(db: Session, user: User, month: str | None = None) -> dict[str, Any]:
    start, end, label = _period_month(month)
    dt_start, dt_end = _dt_bounds(start, end)
    q = db.query(LoanApplication).filter(
        LoanApplication.submitted_at >= dt_start,
        LoanApplication.submitted_at < dt_end,
    )
    total = q.with_entities(func.count(LoanApplication.id)).scalar() or 0
    approved = q.filter(LoanApplication.status.in_(["approuve", "approuvé"])).with_entities(func.count(LoanApplication.id)).scalar() or 0
    refused = q.filter(LoanApplication.status.in_(["refuse", "refusé"])).with_entities(func.count(LoanApplication.id)).scalar() or 0
    volume = q.with_entities(func.coalesce(func.sum(LoanApplication.requested_amount_fcfa), 0)).scalar() or 0
    volume_approved = q.filter(LoanApplication.status.in_(["approuve", "approuvé"])).with_entities(func.coalesce(func.sum(LoanApplication.requested_amount_fcfa), 0)).scalar() or 0
    pop = _population_label(user)
    period = f"mois {label} ({start.isoformat()} inclus à {end.isoformat()} exclu)"
    return {
        "profile": "direction",
        "synthetic_data": _synthetic_notice(),
        "nominative_data": False,
        "indicators": {
            "production_dossiers": indicator(
                value=int(total),
                formula="COUNT(loan_applications WHERE submitted_at dans le mois)",
                period=period,
                population=pop,
                unit="dossiers",
            ),
            "dossiers_approuves": indicator(
                value=int(approved),
                formula="COUNT(loan_applications WHERE submitted_at dans le mois ET status approuvé)",
                period=period,
                population=pop,
                unit="dossiers",
            ),
            "dossiers_refuses": indicator(
                value=int(refused),
                formula="COUNT(loan_applications WHERE submitted_at dans le mois ET status refusé)",
                period=period,
                population=pop,
                unit="dossiers",
            ),
            "volume_demande_fcfa": indicator(
                value=_safe_float(volume),
                formula="SUM(requested_amount_fcfa WHERE submitted_at dans le mois)",
                period=period,
                population=pop,
                unit="FCFA",
            ),
            "volume_approuve_fcfa": indicator(
                value=_safe_float(volume_approved),
                formula="SUM(requested_amount_fcfa WHERE submitted_at dans le mois ET status approuvé)",
                period=period,
                population=pop,
                unit="FCFA",
            ),
        },
    }


def dashboard_audit(db: Session, user: User, limit: int = 100) -> dict[str, Any]:
    period = "à date (données courantes)"
    pop = "ensemble du journal d'audit et des validations/décisions (lecture audit)"
    logs = (
        db.query(AuditLog)
        .order_by(AuditLog.id.desc())
        .limit(min(max(int(limit), 1), 500))
        .all()
    )
    journal = [
        {
            "id": row.id,
            "chain_sequence": row.chain_sequence,
            "entry_hash": row.entry_hash,
            "prev_hash": row.prev_hash,
            "table_name": row.table_name,
            "record_id": str(row.record_id),
            "action": row.action,
            "performed_by": str(row.performed_by) if row.performed_by else None,
            "performed_at": row.performed_at.isoformat() if row.performed_at else None,
        }
        for row in logs
    ]
    # rejeu des décisions : dernières décisions avec règles/raisons stockés
    decisions = (
        db.query(CreditDecision)
        .order_by(CreditDecision.decided_at.desc().nullslast(), CreditDecision.id.desc())
        .limit(50)
        .all()
    )
    replay = []
    for d in decisions:
        reasons = (
            db.query(DecisionReason)
            .filter(DecisionReason.credit_decision_id == d.id)
            .order_by(DecisionReason.reason_rank.asc())
            .all()
        )
        replay.append(
            {
                "decision_id": str(d.id),
                "loan_application_id": str(d.loan_application_id),
                "decision_status": d.decision_status,
                "is_automatic": bool(d.is_automatic),
                "decided_at": d.decided_at.isoformat() if d.decided_at else None,
                "rules_snapshot": d.rules_snapshot,
                "applied_rule_codes": d.applied_rule_codes,
                "applied_rule_versions": d.applied_rule_versions,
                "justification": d.justification,
                "reasons": [
                    {"rank": r.reason_rank, "label": r.factor_label, "direction": r.factor_direction}
                    for r in reasons
                ],
            }
        )
    validations = (
        db.query(ApplicationValidation)
        .order_by(ApplicationValidation.created_at.desc().nullslast(), ApplicationValidation.id.desc())
        .limit(100)
        .all()
    )
    double_validation = [
        {
            "id": str(v.id),
            "loan_application_id": str(v.loan_application_id),
            "validator_id": str(v.validator_id),
            "validation_rank": v.validation_rank,
            "decision": v.decision,
            "delegated_amount_fcfa": _safe_float(v.delegated_amount_fcfa),
            "created_at": v.created_at.isoformat() if v.created_at else None,
        }
        for v in validations
    ]
    return {
        "profile": "audit",
        "synthetic_data": _synthetic_notice(),
        "indicators": {
            "entrees_journal": indicator(
                value=len(journal),
                formula="COUNT(audit_logs) limité à l'échantillon retourné (ORDER BY id DESC)",
                period=period,
                population="journal d'audit (échantillon récent)",
                unit="entrées",
            ),
            "decisions_rejouables": indicator(
                value=len(replay),
                formula="COUNT(credit_decisions) avec snapshot règles/raisons (échantillon récent)",
                period=period,
                population="décisions de crédit (échantillon récent)",
                unit="décisions",
            ),
            "validations": indicator(
                value=len(double_validation),
                formula="COUNT(application_validations) (échantillon récent)",
                period=period,
                population="validations / double validation (échantillon récent)",
                unit="validations",
            ),
        },
        "journal": journal,
        "rejeu_decisions": replay,
        "double_validation": double_validation,
    }


# ---------------------------------------------------------------------------
# Qualité des données (exigence E)
# ---------------------------------------------------------------------------

def data_quality(db: Session, user: User) -> dict[str, Any]:
    role = getattr(user, "role", None)
    # direction : agrégats globaux uniquement (sans nominatif) ; autres : sur périmètre
    if role in DIRECTION_ROLES:
        app_q = db.query(LoanApplication)
        cust_q = db.query(Customer)
    else:
        app_q = _app_scope(db, user)
        cust_q = scope_customers(db.query(Customer), user)
    total = app_q.with_entities(func.count(LoanApplication.id)).scalar() or 0
    incomplete = app_q.filter(LoanApplication.status == "incomplet").with_entities(func.count(LoanApplication.id)).scalar() or 0
    share_incomplete = round((incomplete / total) * 100, 2) if total else 0.0

    cust_ids_q = cust_q.with_entities(Customer.id)
    duplicates = (
        db.query(func.count(CustomerIdentification.id))
        .filter(
            CustomerIdentification.customer_id.in_(cust_ids_q.subquery().select()),
            CustomerIdentification.duplicate_identity_detected.is_(True),
        )
        .scalar()
        or 0
    )
    today = date.today()
    expired_docs = (
        db.query(func.count(DocumentAttachment.id))
        .filter(
            DocumentAttachment.customer_id.in_(cust_ids_q.subquery().select()),
            or_(
                DocumentAttachment.status == "expire",
                and_(DocumentAttachment.expiry_date.isnot(None), DocumentAttachment.expiry_date < today),
            ),
        )
        .scalar()
        or 0
    )
    pop = _population_label(user)
    period = "à date (données courantes)"
    return {
        "profile": "qualite_donnees",
        "synthetic_data": _synthetic_notice(),
        "nominative_data": role not in DIRECTION_ROLES,
        "indicators": {
            "part_dossiers_incomplets": indicator(
                value=share_incomplete,
                formula="100 * COUNT(loan_applications WHERE status='incomplet') / COUNT(loan_applications) sur le périmètre",
                period=period,
                population=pop,
                unit="%",
                numerateur=int(incomplete),
                denominateur=int(total),
            ),
            "doublons_detectes": indicator(
                value=int(duplicates),
                formula="COUNT(customer_identification WHERE duplicate_identity_detected=true) sur le périmètre",
                period=period,
                population=pop,
                unit="enregistrements",
            ),
            "justificatifs_expires": indicator(
                value=int(expired_docs),
                formula="COUNT(document_attachments WHERE status='expire' OR expiry_date < date_courante) sur le périmètre",
                period=period,
                population=pop,
                unit="documents",
            ),
        },
    }


# ---------------------------------------------------------------------------
# États mensuels + exports (exigence D)
# ---------------------------------------------------------------------------

def _portfolio_quality_month(db: Session, start: date, end: date, user: User) -> dict[str, Any]:
    role = getattr(user, "role", None)
    if role in DIRECTION_ROLES:
        q = db.query(LoanApplication)
    else:
        q = _app_scope(db, user)
    dt_start, dt_end = _dt_bounds(start, end)
    q = q.filter(LoanApplication.submitted_at >= dt_start, LoanApplication.submitted_at < dt_end)
    total = q.with_entities(func.count(LoanApplication.id)).scalar() or 0
    refused = q.filter(LoanApplication.status.in_(["refuse", "refusé"])).with_entities(func.count(LoanApplication.id)).scalar() or 0
    approved = q.filter(LoanApplication.status.in_(["approuve", "approuvé"])).with_entities(func.count(LoanApplication.id)).scalar() or 0
    in_progress = total - refused - approved
    rate_refusal = round((refused / total) * 100, 2) if total else 0.0
    return {
        "total": int(total),
        "approuves": int(approved),
        "refuses": int(refused),
        "en_cours": int(in_progress),
        "taux_refus_pct": rate_refusal,
    }


def monthly_state(db: Session, user: User, month: str | None = None) -> dict[str, Any]:
    start, end, label = _period_month(month)
    period = f"mois {label}"
    pop = _population_label(user)
    production = dashboard_direction(db, user, month=month)
    quality = _portfolio_quality_month(db, start, end, user)
    # concentration (globale/agrégée, sans nominatif) — filtrée par droits pour non-direction via périmètre implicite global?
    # direction : déjà agrégats globaux. autres rôles habilités : agrégats globaux de leur vue? On reste défensif.
    role = getattr(user, "role", None)
    if role in DIRECTION_ROLES:
        base = db.query(LoanApplication)
    else:
        base = _app_scope(db, user)
    dt_start, dt_end = _dt_bounds(start, end)
    base = base.filter(LoanApplication.submitted_at >= dt_start, LoanApplication.submitted_at < dt_end)
    by_agency = dict(base.with_entities(func.coalesce(LoanApplication.agency, "non_renseignee"), func.count(LoanApplication.id)).group_by(func.coalesce(LoanApplication.agency, "non_renseignee")).all())
    by_status = dict(base.with_entities(func.coalesce(LoanApplication.status, "inconnu"), func.count(LoanApplication.id)).group_by(func.coalesce(LoanApplication.status, "inconnu")).all())
    return {
        "month": label,
        "period": period,
        "synthetic_data": _synthetic_notice(),
        "export_mention": _export_mention(),
        "nominative_data": role not in DIRECTION_ROLES,
        "production_credit": {
            "indicators": production["indicators"],
            "formula": "Agrégats de production sur le mois (dossiers, volumes, statuts finaux).",
            "period": period,
            "population": pop,
        },
        "qualite_portefeuille": {
            "value": quality,
            "formula": "total/approuvés/refusés/en_cours sur le mois ; taux_refus_pct = 100*refusés/total.",
            "period": period,
            "population": pop,
        },
        "concentration": {
            "par_agence": indicator(value={str(k): int(v) for k, v in by_agency.items()}, formula="COUNT(loan_applications) GROUP BY agency sur le mois", period=period, population=pop),
            "par_statut": indicator(value={str(k): int(v) for k, v in by_status.items()}, formula="COUNT(loan_applications) GROUP BY status sur le mois", period=period, population=pop),
        },
        "qualite_donnees": data_quality(db, user)["indicators"],
    }


def build_monthly_state_xlsx(state: dict[str, Any]) -> bytes:
    from openpyxl import Workbook

    wb = Workbook()
    ws = wb.active
    ws.title = "Etat mensuel"
    mention = state.get("export_mention") or ""
    rows = [
        ["État mensuel CreditRisk AI", state.get("month", "")],
        ["Mention", mention or "(production)"],
        ["Période", state.get("period", "")],
        ["Données synthétiques", "oui" if state.get("synthetic_data") else "non"],
        [],
        ["Section", "Indicateur", "Valeur", "Formule", "Période", "Population"],
    ]
    for section_key, section in [
        ("production_credit", state.get("production_credit", {})),
        ("qualite_portefeuille", state.get("qualite_portefeuille", {})),
    ]:
        if "indicators" in section:
            for name, ind in section["indicators"].items():
                rows.append([section_key, name, _flat_value(ind.get("value")), ind.get("formula", ""), ind.get("period", ""), ind.get("population", "")])
        else:
            rows.append([section_key, "valeur", _flat_value(section.get("value")), section.get("formula", ""), section.get("period", ""), section.get("population", "")])
    conc = state.get("concentration", {})
    for name, ind in conc.items():
        if isinstance(ind, dict) and "formula" in ind:
            rows.append(["concentration", name, _flat_value(ind.get("value")), ind.get("formula", ""), ind.get("period", ""), ind.get("population", "")])
    qd = state.get("qualite_donnees", {})
    for name, ind in qd.items():
        rows.append(["qualite_donnees", name, _flat_value(ind.get("value")), ind.get("formula", ""), ind.get("period", ""), ind.get("population", "")])
    for r in rows:
        ws.append(r)
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


def _flat_value(v):
    if isinstance(v, (dict, list)):
        import json
        return json.dumps(v, ensure_ascii=False)
    return v


def build_monthly_state_pdf(state: dict[str, Any]) -> bytes:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"Etat mensuel {state.get('month','')}")
    styles = getSampleStyleSheet()
    story = []
    mention = state.get("export_mention") or ""
    story.append(Paragraph(f"État mensuel CreditRisk AI — {state.get('month','')}", styles["Title"]))
    if mention:
        story.append(Paragraph(f"<b>Mention :</b> {mention}", styles["Heading3"]))
    story.append(Paragraph(f"Période : {state.get('period','')}", styles["Normal"]))
    story.append(Spacer(1, 12))
    data = [["Section", "Indicateur", "Valeur", "Formule"]]
    for section_key in ["production_credit", "qualite_portefeuille"]:
        section = state.get(section_key, {})
        if "indicators" in section:
            for name, ind in section["indicators"].items():
                data.append([section_key, name, str(_flat_value(ind.get("value"))), str(ind.get("formula", ""))[:120]])
        else:
            data.append([section_key, "valeur", str(_flat_value(section.get("value"))), str(section.get("formula", ""))[:120]])
    for name, ind in state.get("concentration", {}).items():
        if isinstance(ind, dict):
            data.append(["concentration", name, str(_flat_value(ind.get("value")))[:120], str(ind.get("formula", ""))[:120]])
    for name, ind in state.get("qualite_donnees", {}).items():
        data.append(["qualite_donnees", name, str(_flat_value(ind.get("value"))), str(ind.get("formula", ""))[:120]])
    t = Table(data, repeatRows=1, colWidths=[90, 110, 120, 200])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey), ("GRID", (0, 0), (-1, -1), 0.25, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 7)]))
    story.append(t)
    doc.build(story)
    return buf.getvalue()
