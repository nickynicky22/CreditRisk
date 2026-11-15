"""
Interrogation du Bureau d'Information sur le Crédit (Partie 9).

⚠️ SIMULATION : ce projet n'a pas d'accès à l'API réelle du BIC agréé UMOA
(Creditinfo VoLo, relayé via le dispositif indirect BCEAO — Instruction
n°002-01-2015). Le score et les indicateurs renvoyés ici sont dérivés de
l'historique de crédit INTERNE du client quand il existe, ou d'une valeur
neutre par défaut sinon. Toute intégration réelle nécessite un accès agréé
par la BCEAO et le consentement explicite du client à chaque interrogation.
"""
import uuid
from dataclasses import dataclass
from datetime import date
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models import Customer, Loan, CreditBureauReport


@dataclass
class BicResult:
    bic_score: int
    active_credits_count: int
    defaulted_credits_count: int
    total_outstanding_fcfa: float
    arrears_count: int
    is_simulated: bool = True
    report_id: uuid.UUID | None = None


def pull_bic_report(db: Session, customer: Customer, requested_by) -> BicResult:
    internal_loans = db.query(Loan).filter(Loan.customer_id == customer.id).all()

    active = [l for l in internal_loans if l.status == "actif"]
    defaulted = [l for l in internal_loans if l.defaulted]
    total_outstanding = sum(float(l.remaining_balance_fcfa) for l in active)
    arrears = sum(1 for l in internal_loans if l.days_late_current and l.days_late_current > 0)

    if not internal_loans:
        # Client sans historique connu -> score neutre (ni pénalisant ni favorable)
        bic_score = 500
    else:
        # Dérivation simple à partir du comportement interne connu
        bic_score = 600
        bic_score -= min(len(defaulted) * 150, 400)
        bic_score -= min(arrears * 40, 200)
        bic_score += min(len([l for l in internal_loans if l.fully_repaid]) * 30, 150)
        bic_score = max(0, min(999, bic_score))

    report = CreditBureauReport(
        customer_id=customer.id,
        report_date=date.today(),
        bic_score=bic_score,
        active_credits_count=len(active),
        closed_credits_count=len([l for l in internal_loans if l.status == "cloture"]),
        defaulted_credits_count=len(defaulted),
        total_outstanding_fcfa=total_outstanding,
        total_debt_fcfa=total_outstanding,
        total_monthly_payments_fcfa=sum(float(l.installment_amount_fcfa) for l in active),
        creditor_institutions_count=1 if internal_loans else 0,
        arrears_count=arrears,
        history_depth_months=None,
        consent_obtained=True,
        consent_date=date.today(),
        consent_reference="Consentement recueilli au dépôt de la demande",
        raw_report_data={"note": "SIMULATION — dérivé de l'historique interne, pas un vrai tirage Creditinfo VoLo"},
        requested_by=requested_by,
    )
    db.add(report)
    db.flush()

    return BicResult(
        bic_score=bic_score, active_credits_count=len(active), defaulted_credits_count=len(defaulted),
        total_outstanding_fcfa=total_outstanding, arrears_count=arrears,
        report_id=report.id,
    )
