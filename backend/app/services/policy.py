"""LOT 3C — évaluation des règles de politique de crédit.

Les seuils et l'activation des règles vivent en base (`decision_rules`), pas dans
le code. Le référentiel JSON sert à l'analyse métier personnes morales ; la
politique de crédit appliquée par le moteur de décision lit la table.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.models import DecisionRule
from app.services.business_referential import ALLOWED_OPERATORS


@dataclass(frozen=True)
class RuleEvaluation:
    rule_code: str
    rule_label: str
    passed: bool
    is_blocking: bool
    actual_value: str
    threshold: str


def comparator(operator: str, actual: Decimal, expected: Decimal) -> bool:
    """Comparer une valeur réelle à un seuil avec l'opérateur du rule_def."""
    if operator not in ALLOWED_OPERATORS:
        raise ValueError(f"Opérateur « {operator} » inconnu")
    match operator:
        case ">=":
            return actual >= expected
        case "<=":
            return actual <= expected
        case ">":
            return actual > expected
        case "<":
            return actual < expected
        case "==":
            return actual == expected
        case _:
            return False


def evaluate_policy(
    db,
    age_years: int | None = None,
    dti_ratio: Decimal | None = None,
    pd_estimate: Decimal | None = None,
    incidents_unresolved: int = 0,
    usury_compliant: bool = True,
    pd_is_calibrated: bool = False,
) -> list[RuleEvaluation]:
    """Évaluer toutes les règles de politique actives pour un dossier.

    La règle PD_MAX n'est jamais évaluée tant qu'aucune PD calibrée n'existe,
    même si elle est active en base : une PD non calibrée ne doit pas décider.
    """
    rules = (
        db.query(DecisionRule)
        .filter(DecisionRule.is_active.is_(True))
        .order_by(DecisionRule.rule_code)
        .all()
    )

    results: list[RuleEvaluation] = []
    for rule in rules:
        actual: Decimal | None
        match rule.rule_code:
            case "AGE_MIN" | "AGE_MAX":
                actual = Decimal(age_years) if age_years is not None else None
            case "DTI_MAX":
                actual = dti_ratio
            case "PD_MAX":
                actual = pd_estimate if pd_is_calibrated else None
            case "INCIDENTS_MAX":
                actual = Decimal(incidents_unresolved)
            case "TAEG_USURY":
                # La règle porte sur la marge au-dessus du plafond d'usure :
                # 0 tant que le TAEG reste conforme, 1 sinon.
                actual = Decimal("0") if usury_compliant else Decimal("1")
            case _:
                # Code de règle inconnu du moteur : ignoré.
                continue

        if actual is None:
            continue

        threshold = (
            Decimal(str(rule.threshold_value))
            if rule.threshold_value is not None
            else Decimal("0")
        )
        passed = comparator(rule.comparison_operator or ">=", actual, threshold)

        results.append(
            RuleEvaluation(
                rule_code=rule.rule_code,
                rule_label=rule.rule_label,
                passed=passed,
                is_blocking=bool(rule.is_blocking),
                actual_value=str(actual),
                threshold=str(threshold),
            )
        )

    return results
