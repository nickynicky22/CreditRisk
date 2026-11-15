"""Affordability Engine - deterministic, no AI"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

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
    segment: str

def calculate_monthly_payment(principal: Decimal, annual_rate_percent: Decimal, duration_months: int) -> Decimal:
    """Formula for constant annuity, no insurance."""
    if duration_months <= 0:
        raise ValueError("duration_months must be > 0")
    monthly_rate = (annual_rate_percent / Decimal(100)) / Decimal(12)
    if monthly_rate == 0:
        payment = principal / Decimal(duration_months)
    else:
        factor = (1 + monthly_rate) ** duration_months
        payment = principal * monthly_rate * factor / (factor - 1)
    return payment.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

def _calcul_revenu_retrouve(
    monthly_income_fcfa: Decimal,
    client_type: str | None = None,
    revenus_variables_bruts: Decimal | None = None,
    releves_12_mois: list[Decimal] | None = None,
    est_indépendant: bool = False,
) -> dict:
    """Calculate the retained income according to Lot 2B rule B."""
    from decimal import Decimal
    regle_appliquee = "non_applicable"
    revenu_retrouve: Decimal

    if est_indépendant:
        # Independents: average of 12 months of statements x 70%
        if releves_12_mois and len(releves_12_mois) > 0:
            moyenne_12_mois = sum(releves_12_mois) / Decimal(len(releves_12_mois))
            revenu_retrouve = (moyenne_12_mois * Decimal("0.70")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            regle_appliquee = "indépendant_moyenne_12_mois_70%"
        else:
            # No data: we use the provided income as is, but mark it
            revenu_retrouve = monthly_income_fcfa
            regle_appliquee = "indépendant_données_manquantes"
    elif revenus_variables_bruts is not None and revenus_variables_bruts > 0:
        # Variable revenues: we only retain 70%
        revenu_retrouve = (revenus_variables_bruts * Decimal("0.70")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        regle_appliquee = "variables_70%"
    else:
        # Average of the last 3 months (already provided in monthly_income_fcfa)
        revenu_retrouve = monthly_income_fcfa
        regle_appliquee = "mois_3_derniers"

    return {"revenu_retrouve": revenu_retrouve, "regle_appliquee": regle_appliquee}

def _calcul_foir_avec_seuil(
    monthly_income_fcfa: Decimal,
    fixed_charges_fcfa: Decimal,
    reste_a_vivre_min: Decimal | None = None,
) -> dict:
    """Calculate the FOIR and check the minimum living amount according to Lot 2B."""
    disposable_income = monthly_income_fcfa - fixed_charges_fcfa
    foir = (fixed_charges_fcfa / monthly_income_fcfa).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    if reste_a_vivre_min is not None:
        remaining_living = disposable_income - reste_a_vivre_min
        meets_reste_a_vivre = remaining_living >= 0
    else:
        # Without minimum threshold: remaining_living = disposable_income - total_payments
        # We use a default value based on existing calculations
        remaining_living = disposable_income  # simplifié
        meets_reste_a_vivre = True  # À vérifier plus tard

    return {"disposable_income_fcfa": disposable_income, "foir_ratio": foir, "remaining_living_amount_fcfa": remaining_living, "meets_reste_a_vivre": meets_reste_a_vivre}

def calculate_affordability(
    monthly_income_fcfa: Decimal,
    fixed_charges_fcfa: Decimal,
    existing_monthly_debt_fcfa: Decimal,
    requested_amount_fcfa: Decimal,
    proposed_rate_percent: Decimal,
    duration_months: int,
    max_dti: Decimal = Decimal("0.33"),
    insurance_fcfa: Decimal = Decimal(0),
    segment: str | None = None,
    revenus_variables_bruts: Decimal | None = None,
    est_indépendant: bool = False,
    reste_a_vivre_min: Decimal | None = None,
) -> AffordabilityResult:
    """Repayment capacity, with borrower insurance included."""
    if monthly_income_fcfa <= 0:
        raise ValueError("monthly_income_fcfa must be > 0")
    if duration_months <= 0:
        raise ValueError("duration_months must be > 0")
    if Decimal(insurance_fcfa or 0) < 0:
        raise ValueError("insurance_fcfa cannot be negative")

    # Determine the maximum DTI threshold according to the segment
    segment_dti_max = {
        "salarie": Decimal("0.40"),
        "indépendant": Decimal("0.33"),
        "convention_employeur": Decimal("0.45"),
        None: max_dti,  # default value if segment unknown
    }.get(segment, max_dti)

    annual_income = monthly_income_fcfa * 12
    insurance_monthly = (Decimal(insurance_fcfa or 0) / Decimal(duration_months)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    new_installment = calculate_monthly_payment(requested_amount_fcfa, proposed_rate_percent, duration_months) + insurance_monthly
    total_monthly_payments = existing_monthly_debt_fcfa + new_installment

    dti = (total_monthly_payments / monthly_income_fcfa).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    pti = (new_installment / monthly_income_fcfa).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    lti = (requested_amount_fcfa / annual_income).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    foir_info = _calcul_foir_avec_seuil(monthly_income_fcfa, fixed_charges_fcfa, reste_a_vivre_min)
    foir = foir_info.get("foir_ratio", Decimal("0.0001"))

    # Calculate the retained income according to rule B
    revenu_info = _calcul_revenu_retrouve(
        monthly_income_fcfa,
        segment,
        revenus_variables_bruts,
        est_indépendant=est_indépendant,
    )
    revenu_retrouve = revenu_info["revenu_retrouve"]
    regle_appliquee = revenu_info["regle_appliquee"]

    disposable_income = (monthly_income_fcfa - fixed_charges_fcfa).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    repayment_capacity = (disposable_income - existing_monthly_debt_fcfa).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    remaining_living = foir_info.get("remaining_living_amount_fcfa", disposable_income - total_monthly_payments).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    max_total_debt_allowed = (monthly_income_fcfa * segment_dti_max).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    max_acceptable_installment = max(max_total_debt_allowed - existing_monthly_debt_fcfa, Decimal(0))
    max_repayment_capacity = max(repayment_capacity, Decimal(0))

    # Maximum financable amount at the requested duration,
    # from the maximum acceptable installment (inverse of annuity formula)
    monthly_rate = (proposed_rate_percent / Decimal(100)) / Decimal(12)
    # The insurance part consumes some capacity: it does not finance any capital,
    # so it must be removed before inverting the annuity.
    financeable_installment = max(max_acceptable_installment - insurance_monthly, Decimal(0))
    if monthly_rate == 0:
        max_financeable = financeable_installment * duration_months
    else:
        factor = (1 + monthly_rate) ** duration_months
        max_financeable = financeable_installment * (factor - 1) / (monthly_rate * factor)
    max_financeable = max_financeable.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    safety_margin = (max_acceptable_installment - new_installment).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    # Affordability condition: DTI <= segment threshold + minimum living verified
    meets_condition = dti <= segment_dti_max and foir_info.get("meets_reste_a_vivre", False)

    return AffordabilityResult(
        dti_ratio=dti,
        pti_ratio=pti,
        lti_ratio=lti,
        foir_ratio=foir,
        disposable_income_fcfa=disposable_income,
        repayment_capacity_fcfa=repayment_capacity,
        remaining_living_amount_fcfa=remaining_living,
        new_installment_fcfa=new_installment,
        total_monthly_payments_fcfa=total_monthly_payments,
        meets_affordability_condition=meets_condition,
        max_repayment_capacity_fcfa=max_repayment_capacity,
        max_acceptable_installment_fcfa=max_acceptable_installment,
        max_financeable_amount_fcfa=max(max_financeable, Decimal(0)),
        max_financeable_duration_months=duration_months,
        safety_margin_fcfa=safety_margin,
    # Lot 2B information
        regle_revenu_appliquee=regle_appliquee,
        segment=segment,
    )

# Lot 2B stress scenarios
# Income decrease and charge increase factors specific to Lot 2B
STRESS_SCENARIOS_LOT2B = [
    ("normal", Decimal("1.0"), Decimal("1.0")),
    ("baisse_revenu_10", Decimal("0.90"), Decimal("1.0")),
    ("baisse_revenu_20", Decimal("0.80"), Decimal("1.0")),  # Added Decimal('1.0') for charges_factor
    ("hausse_charges_10", Decimal("1.0"), Decimal("1.10")),
]

def run_stress_scenarios_lot2b(
    monthly_income_fcfa: Decimal,
    fixed_charges_fcfa: Decimal,
    existing_monthly_debt_fcfa: Decimal,
    requested_amount_fcfa: Decimal,
    proposed_rate_percent: Decimal,
    duration_months: int,
    max_dti: Decimal = Decimal("0.33"),
) -> list[dict]:
    """Execute Lot 2B stress scenarios:
    - normal: no constraint
    - baisse_revenu_10: income reduced by 10%
    - baisse_revenu_20: income reduced by 20%
    - hausse_charges_10: charges increased by 10%

    Displays the result for information, without integrating it into the
    decision until the bank has set a rule.
    """
    results = []
    for name, income_factor, charges_factor in STRESS_SCENARIOS_LOT2B:
        stressed_income = monthly_income_fcfa * income_factor
        stressed_charges = fixed_charges_fcfa * charges_factor
        # For income decrease, we use the already calculated retained income
        # For charge increase, we add 10% to fixed charges
        stressed_rate = proposed_rate_percent  # No rate change for these scenarios
        stressed_installment = calculate_monthly_payment(requested_amount_fcfa, stressed_rate, duration_months)
        stressed_total_payments = existing_monthly_debt_fcfa + stressed_installment
        if stressed_income <= 0:
            stressed_disposable = -stressed_charges - stressed_total_payments
            stressed_dti = Decimal("9.9999")
        else:
            stressed_disposable = stressed_income - stressed_charges - stressed_total_payments
            stressed_dti = (stressed_total_payments / stressed_income).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
        results.append({
            "scenario_type": name,
            "stressed_disposable_income_fcfa": stressed_disposable.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            "stressed_dti_ratio": stressed_dti,
            "passes_scenario": stressed_dti <= max_dti and stressed_disposable > 0,
        })
    return results