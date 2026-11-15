"""Capacité de remboursement — moteur déterministe, sans IA.

Tous les seuils viennent du référentiel versionné (``BusinessReferential``) :
endettement maximal du segment, taux de retenue des revenus variables et des
indépendants, reste à vivre de base et par personne à charge. Aucun seuil
n'est écrit dans ce module.

Une donnée nécessaire absente ne produit jamais une conformité par défaut :
le résultat porte ``data_complete = False`` et la liste des manques.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.services.business_referential import SegmentParameters

_CENT = Decimal("0.01")
_RATIO = Decimal("0.0001")


@dataclass
class AffordabilityResult:
    dti_ratio: Decimal
    pti_ratio: Decimal
    lti_ratio: Decimal
    foir_ratio: Decimal
    disposable_income_fcfa: Decimal
    repayment_capacity_fcfa: Decimal
    remaining_living_amount_fcfa: Decimal
    new_installment_fcfa: Decimal
    total_monthly_payments_fcfa: Decimal
    meets_affordability_condition: bool
    max_repayment_capacity_fcfa: Decimal
    max_acceptable_installment_fcfa: Decimal
    max_financeable_amount_fcfa: Decimal
    max_financeable_duration_months: int
    safety_margin_fcfa: Decimal
    regle_revenu_appliquee: str
    segment: str | None
    # LOT 2B — traçabilité du calcul et complétude du dossier.
    revenu_retenu_fcfa: Decimal
    taux_retenue_applique: Decimal | None
    reste_a_vivre_minimum_fcfa: Decimal | None
    dependents_count: int | None
    data_complete: bool
    missing_data: tuple[str, ...]


def calculate_monthly_payment(principal: Decimal, annual_rate_percent: Decimal, duration_months: int) -> Decimal:
    """Mensualité constante hors assurance."""
    if duration_months <= 0:
        raise ValueError("duration_months must be > 0")
    monthly_rate = (annual_rate_percent / Decimal(100)) / Decimal(12)
    if monthly_rate == 0:
        payment = principal / Decimal(duration_months)
    else:
        factor = (1 + monthly_rate) ** duration_months
        payment = principal * monthly_rate * factor / (factor - 1)
    return payment.quantize(_CENT, rounding=ROUND_HALF_UP)


def _decimal(value) -> Decimal:
    try:
        return Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return Decimal(0)


def _quantize(value: Decimal, unit: Decimal = _CENT) -> Decimal:
    return value.quantize(unit, rounding=ROUND_HALF_UP)


def calculate_affordability(
    monthly_income_fcfa: Decimal | None,
    fixed_charges_fcfa: Decimal,
    existing_monthly_debt_fcfa: Decimal,
    requested_amount_fcfa: Decimal,
    proposed_rate_percent: Decimal,
    duration_months: int,
    *,
    rules: SegmentParameters | None,
    dependents_count: int | None,
    insurance_fcfa: Decimal = Decimal(0),
    variable_income_fcfa: Decimal | None = None,
    fixed_income_fcfa: Decimal | None = None,
    is_independent: bool = False,
    average_income_12m_fcfa: Decimal | None = None,
) -> AffordabilityResult:
    """Capacité de remboursement, assurance comprise.

    Le revenu retenu dépend du profil :
    * salarié / convention : partie fixe + 70 % des revenus variables ;
    * indépendant : moyenne des 12 derniers mois × 70 %.

    Le reste à vivre déduit les charges fixes, les dettes existantes et la
    nouvelle mensualité (assurance comprise), puis le compare au minimum du
    segment majoré par personne à charge.
    """
    if duration_months <= 0:
        raise ValueError("duration_months must be > 0")
    if _decimal(insurance_fcfa) < 0:
        raise ValueError("insurance_fcfa cannot be negative")
    if _decimal(requested_amount_fcfa) < 0:
        raise ValueError("requested_amount_fcfa cannot be negative")

    missing: list[str] = []
    income = _decimal(monthly_income_fcfa)
    if monthly_income_fcfa is None or income <= 0:
        missing.append("income.monthly_income_fcfa")
    if dependents_count is None:
        missing.append("household.dependents_count")
    if rules is None:
        missing.append("employment.segment")
    if is_independent and average_income_12m_fcfa is None:
        missing.append("income.income_avg_12m_fcfa")

    # ------------------------------------------------------------------
    # Revenu retenu
    # ------------------------------------------------------------------
    variable_used: Decimal | None = None
    taux_retenue: Decimal | None = None
    if is_independent:
        base = _decimal(average_income_12m_fcfa) if average_income_12m_fcfa is not None else income
        taux_retenue = rules.independent_income_retention if rules else None
        retained_income = _quantize(base * taux_retenue) if taux_retenue is not None else base
        regle = (
            "independant_moyenne_12_mois_70%"
            if average_income_12m_fcfa is not None
            else "independant_donnees_manquantes"
        )
    else:
        variable = _decimal(variable_income_fcfa)
        if variable < 0:
            variable = Decimal(0)
        variable_used = variable
        if fixed_income_fcfa is not None:
            fixed_income = max(_decimal(fixed_income_fcfa), Decimal(0))
        else:
            fixed_income = max(income - variable, Decimal(0))
        taux_retenue = rules.variable_income_retention if rules else None
        retained_income = (
            _quantize(fixed_income + variable * taux_retenue) if taux_retenue is not None else income
        )
        regle = "fixe_plus_70%_variables" if variable > 0 else "revenu_fixe"

    # ------------------------------------------------------------------
    # Mensualité, ratios et capacité
    # ------------------------------------------------------------------
    insurance_monthly = _quantize(_decimal(insurance_fcfa) / Decimal(duration_months))
    new_installment = (
        calculate_monthly_payment(
            _decimal(requested_amount_fcfa), _decimal(proposed_rate_percent), duration_months
        )
        + insurance_monthly
    )
    total_monthly_payments = _decimal(existing_monthly_debt_fcfa) + new_installment

    dti_raw = (
        total_monthly_payments / retained_income if retained_income > 0 else None
    )
    dti = _quantize(dti_raw, _RATIO) if dti_raw is not None else Decimal("0.0000")
    pti = (
        _quantize(new_installment / retained_income, _RATIO)
        if retained_income > 0
        else Decimal("0.0000")
    )
    lti = (
        _quantize(_decimal(requested_amount_fcfa) / (retained_income * 12), _RATIO)
        if retained_income > 0
        else Decimal("0.0000")
    )
    foir = (
        _quantize(_decimal(fixed_charges_fcfa) / retained_income, _RATIO)
        if retained_income > 0
        else Decimal("0.0000")
    )

    disposable_income = _quantize(retained_income - _decimal(fixed_charges_fcfa))
    repayment_capacity = _quantize(disposable_income - _decimal(existing_monthly_debt_fcfa))
    remaining_living = _quantize(
        retained_income
        - _decimal(fixed_charges_fcfa)
        - _decimal(existing_monthly_debt_fcfa)
        - new_installment
    )

    minimum_living = (
        rules.minimum_living_fcfa(dependents_count)
        if rules is not None and dependents_count is not None
        else None
    )

    threshold = rules.dti_max if rules is not None else None
    meets_dti = threshold is not None and dti_raw is not None and dti_raw <= threshold
    meets_living = minimum_living is not None and remaining_living >= minimum_living
    data_complete = not missing

    max_total_debt_allowed = (
        _quantize(retained_income * threshold) if threshold is not None else Decimal(0)
    )
    max_acceptable_installment = max(
        max_total_debt_allowed - _decimal(existing_monthly_debt_fcfa), Decimal(0)
    )
    max_repayment_capacity = max(repayment_capacity, Decimal(0))

    monthly_rate = (_decimal(proposed_rate_percent) / Decimal(100)) / Decimal(12)
    financeable_installment = max(max_acceptable_installment - insurance_monthly, Decimal(0))
    if monthly_rate == 0:
        max_financeable = financeable_installment * duration_months
    else:
        factor = (1 + monthly_rate) ** duration_months
        max_financeable = financeable_installment * (factor - 1) / (monthly_rate * factor)
    max_financeable = max(_quantize(max_financeable), Decimal(0))

    safety_margin = _quantize(max_acceptable_installment - new_installment)

    return AffordabilityResult(
        dti_ratio=dti,
        pti_ratio=pti,
        lti_ratio=lti,
        foir_ratio=foir,
        disposable_income_fcfa=disposable_income,
        repayment_capacity_fcfa=repayment_capacity,
        remaining_living_amount_fcfa=remaining_living,
        new_installment_fcfa=new_installment,
        total_monthly_payments_fcfa=_quantize(total_monthly_payments),
        meets_affordability_condition=data_complete and meets_dti and meets_living,
        max_repayment_capacity_fcfa=max_repayment_capacity,
        max_acceptable_installment_fcfa=_quantize(max_acceptable_installment),
        max_financeable_amount_fcfa=max_financeable,
        max_financeable_duration_months=duration_months,
        safety_margin_fcfa=safety_margin,
        regle_revenu_appliquee=regle,
        segment=rules.code if rules is not None else None,
        revenu_retenu_fcfa=_quantize(retained_income),
        taux_retenue_applique=taux_retenue,
        reste_a_vivre_minimum_fcfa=minimum_living,
        dependents_count=dependents_count,
        data_complete=data_complete,
        missing_data=tuple(missing),
    )


# Scénarios de choc du LOT 2B : information seulement, jamais intégrés à la
# décision tant que la banque n'a pas fixé de règle.
STRESS_SCENARIOS_LOT2B = [
    ("normal", Decimal("1.0"), Decimal("1.0")),
    ("baisse_revenu_10", Decimal("0.90"), Decimal("1.0")),
    ("baisse_revenu_20", Decimal("0.80"), Decimal("1.0")),
    ("hausse_charges_10", Decimal("1.0"), Decimal("1.10")),
]


def run_stress_scenarios(
    retained_income_fcfa: Decimal,
    fixed_charges_fcfa: Decimal,
    existing_monthly_debt_fcfa: Decimal,
    requested_amount_fcfa: Decimal,
    proposed_rate_percent: Decimal,
    duration_months: int,
    *,
    insurance_fcfa: Decimal = Decimal(0),
    rules: SegmentParameters | None,
    dependents_count: int | None,
) -> list[dict]:
    """Rejoue le dossier sous quatre chocs, à titre informatif.

    Le seuil de DTI et le reste à vivre minimum restent ceux du segment ; le
    résultat ne modifie jamais la décision principale.
    """
    insurance_monthly = _quantize(_decimal(insurance_fcfa) / Decimal(duration_months))
    installment = (
        calculate_monthly_payment(
            _decimal(requested_amount_fcfa), _decimal(proposed_rate_percent), duration_months
        )
        + insurance_monthly
    )
    minimum_living = (
        rules.minimum_living_fcfa(dependents_count)
        if rules is not None and dependents_count is not None
        else None
    )

    results: list[dict] = []
    for name, income_factor, charges_factor in STRESS_SCENARIOS_LOT2B:
        stressed_income = _quantize(_decimal(retained_income_fcfa) * income_factor)
        stressed_charges = _quantize(_decimal(fixed_charges_fcfa) * charges_factor)
        stressed_disposable = _quantize(
            stressed_income
            - stressed_charges
            - _decimal(existing_monthly_debt_fcfa)
            - installment
        )
        if stressed_income <= 0:
            stressed_dti_raw = Decimal("9.9999")
        else:
            stressed_dti_raw = (
                _decimal(existing_monthly_debt_fcfa) + installment
            ) / stressed_income
        passes = (
            rules is not None
            and minimum_living is not None
            and stressed_dti_raw <= rules.dti_max
            and stressed_disposable >= minimum_living
        )
        results.append(
            {
                "scenario_type": name,
                "stressed_disposable_income_fcfa": stressed_disposable,
                "stressed_dti_ratio": _quantize(stressed_dti_raw, _RATIO),
                "passes_scenario": passes,
            }
        )
    return results
