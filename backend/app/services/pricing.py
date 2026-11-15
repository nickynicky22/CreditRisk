"""
Pricing Engine (Partie 28) — le TEG est vérifié contre le taux d'usure BCEAO
en vigueur AVANT toute décision d'octroi.

Le plafond d'usure porte sur le taux effectif global, pas sur le taux nominal.
Le calcul actuariel est délégué à ``app.services.teg`` (LOT 2) : frais déduits
du net mis à disposition, assurance intégrée aux échéances, FCFA entiers.

La contrainte est aussi imposée en base (chk_usury_enforced) : ce service
anticipe le refus proprement, avec un message exploitable par l'analyste.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import RegulatoryUsuryRate
from app.services.teg import Schedule, compute_teg


@dataclass
class PricingResult:
    final_taeg_percent: Decimal
    usury_threshold_percent: Decimal
    is_usury_compliant: bool
    pricing_tier: str
    nominal_rate_percent: Decimal = Decimal(0)
    fees_fcfa: Decimal = Decimal(0)
    insurance_fcfa: Decimal = Decimal(0)
    commission_fcfa: Decimal = Decimal(0)
    other_fees_fcfa: Decimal = Decimal(0)
    net_proceeds_fcfa: int = 0
    schedule: Schedule | None = None


def get_usury_threshold(db: Session, institution_category: str = "banque") -> Decimal:
    rate = (
        db.query(RegulatoryUsuryRate)
        .filter(
            RegulatoryUsuryRate.institution_category == institution_category,
            RegulatoryUsuryRate.effective_from <= date.today(),
        )
        .filter((RegulatoryUsuryRate.effective_to.is_(None)) | (RegulatoryUsuryRate.effective_to >= date.today()))
        .order_by(RegulatoryUsuryRate.effective_from.desc())
        .first()
    )
    if not rate:
        raise ValueError("Aucun taux d'usure en vigueur trouvé — vérifier regulatory_usury_rates")
    return Decimal(str(rate.max_taeg_percent))


def monthly_installment(amount_fcfa: Decimal, nominal_rate_percent: Decimal, duration_months: int) -> Decimal:
    """Mensualité constante (amortissement du capital au taux nominal)."""
    amount = Decimal(amount_fcfa)
    duration = Decimal(int(duration_months))
    rate = Decimal(nominal_rate_percent) / Decimal(100) / Decimal(12)
    if rate == 0:
        return (amount / duration).quantize(Decimal("0.01"))
    factor = (Decimal(1) + rate) ** (-int(duration_months))
    return (amount * rate / (Decimal(1) - factor)).quantize(Decimal("0.01"))


def compute_taeg_percent(
    proposed_rate_percent: Decimal,
    fees_fcfa: Decimal,
    insurance_fcfa: Decimal,
    requested_amount_fcfa: Decimal,
    duration_months: int,
    commission_fcfa: Decimal = Decimal(0),
    other_fees_fcfa: Decimal = Decimal(0),
) -> Decimal:
    """TEG annuel effectif (délégué au service ``teg``, voir sa convention)."""
    return compute_teg(
        requested_amount_fcfa=requested_amount_fcfa,
        duration_months=duration_months,
        nominal_rate_percent=proposed_rate_percent,
        fees_fcfa=fees_fcfa,
        insurance_fcfa=insurance_fcfa,
        commission_fcfa=commission_fcfa,
        other_fees_fcfa=other_fees_fcfa,
    ).teg_percent


def compute_pricing(
    db: Session, proposed_rate_percent: Decimal, fees_fcfa: Decimal, insurance_fcfa: Decimal,
    requested_amount_fcfa: Decimal, duration_months: int, risk_level: str,
    commission_fcfa: Decimal = Decimal(0), other_fees_fcfa: Decimal = Decimal(0),
) -> PricingResult:
    teg = compute_teg(
        requested_amount_fcfa=requested_amount_fcfa,
        duration_months=duration_months,
        nominal_rate_percent=proposed_rate_percent,
        fees_fcfa=fees_fcfa or Decimal(0),
        insurance_fcfa=insurance_fcfa or Decimal(0),
        commission_fcfa=commission_fcfa or Decimal(0),
        other_fees_fcfa=other_fees_fcfa or Decimal(0),
    )
    taeg = teg.teg_percent

    threshold = get_usury_threshold(db)
    compliant = taeg <= threshold

    tier_map = {"Faible": "risque_faible", "Modere": "risque_moyen", "Eleve": "risque_eleve", "Tres_eleve": "risque_eleve"}
    tier = tier_map.get(risk_level, "risque_moyen")

    return PricingResult(
        final_taeg_percent=taeg,
        usury_threshold_percent=threshold,
        is_usury_compliant=compliant,
        pricing_tier=tier,
        nominal_rate_percent=Decimal(proposed_rate_percent),
        fees_fcfa=Decimal(fees_fcfa or 0),
        insurance_fcfa=Decimal(insurance_fcfa or 0),
        commission_fcfa=Decimal(commission_fcfa or 0),
        other_fees_fcfa=Decimal(other_fees_fcfa or 0),
        net_proceeds_fcfa=teg.net_proceeds_fcfa,
        schedule=teg.schedule,
    )
