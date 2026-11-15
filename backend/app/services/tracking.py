"""LOT 4B — concordance analyste/outil et rapport d'équité."""
from __future__ import annotations

from collections import defaultdict

from sqlalchemy.orm import Session

from app.models import CreditDecision, Customer, LoanApplication, LoanType, ObservedResult


def concordance(automatic: str | None, manual: str | None) -> bool | None:
    """Deux libellés de décision concordent s'ils désignent la même issue."""
    if automatic is None or manual is None:
        return None
    return automatic.strip().lower() == manual.strip().lower()


def compute_concordance(db: Session, limit: int = 500) -> dict:
    rows = (
        db.query(CreditDecision)
        .order_by(CreditDecision.decided_at.desc())
        .limit(limit)
        .all()
    )
    by_application: dict = defaultdict(list)
    for row in rows:
        by_application[row.loan_application_id].append(row)

    compared = 0
    matched = 0
    for decisions in by_application.values():
        automatic = next((d for d in decisions if d.is_automatic), None)
        manual = next((d for d in decisions if not d.is_automatic), None)
        if automatic is None or manual is None:
            continue
        result = concordance(automatic.decision_status, manual.decision_status)
        if result is None:
            continue
        compared += 1
        matched += 1 if result else 0

    return {
        "compared": compared,
        "matched": matched,
        "rate_percent": round(matched / compared * 100, 2) if compared else None,
        "min_sample_reached": compared >= 30,
    }


def _refusal_rate(refused: int, total: int) -> float | None:
    return round(refused / total * 100, 2) if total else None


def compute_fairness(db: Session, lookback_days: int = 365) -> dict:
    """Taux de refus par segment et par produit, sans aucune donnée personnelle."""
    from datetime import datetime, timedelta

    since = datetime.utcnow() - timedelta(days=lookback_days)
    rows = (
        db        .query(LoanApplication, Customer.segment, LoanType.label_fr)
        .join(Customer, Customer.id == LoanApplication.customer_id)
        .join(LoanType, LoanType.id == LoanApplication.loan_type_id)
        # LoanType n'a pas de colonne `name` : le libellé exposé est `label_fr`.
        .filter(LoanApplication.submitted_at >= since)
        .all()
    )
    groups: dict[tuple[str, str], dict[str, int]] = defaultdict(lambda: {"total": 0, "refused": 0})
    for application, segment, product in rows:
        key = (segment or "non_renseigne", product or "non_renseigne")
        groups[key]["total"] += 1
        if application.status in ("refuse", "rejete"):
            groups[key]["refused"] += 1

    report = []
    for (segment, product), counts in sorted(groups.items()):
        report.append({
            "segment": segment,
            "product": product,
            "total": counts["total"],
            "refused": counts["refused"],
            "refusal_rate_percent": _refusal_rate(counts["refused"], counts["total"]),
            "reliable_sample": counts["total"] >= 30,
        })
    return {
        "lookback_days": lookback_days,
        "groups": report,
        "min_sample": 30,
        "min_sample_reached": any(g["reliable_sample"] for g in report),
    }


def observed_summary(db: Session, application_id) -> dict:
    rows = (
        db.query(ObservedResult)
        .filter(ObservedResult.loan_application_id == application_id)
        .order_by(ObservedResult.observed_at.desc())
        .all()
    )
    return {
        "application_id": str(application_id),
        "count": len(rows),
        "latest": (
            {
                "observation_type": rows[0].observation_type,
                "outcome": rows[0].outcome,
                "days_late": rows[0].days_late,
            }
            if rows else None
        ),
    }
