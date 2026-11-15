"""LOT 3B — ratios et règles pour les personnes morales.

Principes tenus par ce module :

* tous les calculs sont faits en ``Decimal`` et sont déterministes ;
* une donnée absente rend le ratio **non calculable** : elle n'est jamais
  remplacée par zéro ni par une valeur de marché ;
* les seuils sont lus dans le référentiel versionné
  (``app/referentiel/business_rules_pm_2026_1.json``), jamais écrits ici ;
* aucun score unique, aucune note et aucune probabilité de défaut ne sont
  produits : l'analyse rend des ratios, des règles, des alertes, les données
  manquantes et les limites. La décision reste humaine ;
* aucune IA n'intervient pour une personne morale dans ce lot.
"""
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Sequence
from uuid import UUID

from sqlalchemy.orm import Session

from app.models import (
    BusinessFinancials,
    Collateral,
    CompanyCommitment,
    CompanyTopClient,
    Customer,
)
from app.models.collateral import REQUIRED_FINANCIAL_FIELDS
from app.services.affordability import calculate_monthly_payment
from app.services.business import FINANCIAL_LABELS
from app.services.business_referential import BusinessReferential, load_referential

ZERO = Decimal("0")
ONE = Decimal("1")
HUNDRED = Decimal("100")
TWELVE = Decimal("12")

SCORE_NOTICE = (
    "Aucun score unique ni probabilité de défaut n'est calculé pour une personne morale. "
    "Les ratios et les règles sont présentés séparément ; la décision reste humaine."
)

FIELD_IMPACTS = {
    "revenue_fcfa": "croissance du CA, marge d'exploitation, BFR en jours",
    "ebitda_fcfa": "DSCR (convention A : EBE), dette financière nette / EBE",
    "ebit_fcfa": "marge d'exploitation",
    "depreciation_amortization_fcfa": "DSCR (convention B : CAF)",
    "net_income_fcfa": "DSCR (convention B : CAF)",
    "equity_fcfa": "fonds propres / total du bilan",
    "total_assets_fcfa": "fonds propres / total du bilan",
    "financial_debt_fcfa": "dette financière nette / EBE",
    "cash_fcfa": "dette financière nette / EBE, liquidité générale",
    "inventory_fcfa": "BFR, liquidité générale",
    "accounts_receivable_fcfa": "BFR, liquidité générale",
    "supplier_debt_fcfa": "BFR, liquidité générale",
    "financial_charges_fcfa": "aucun ratio de ce lot (information)",
}


# ---------------------------------------------------------------------------
# Helpers Decimal
# ---------------------------------------------------------------------------
def _to_decimal(value: Any) -> Decimal | None:
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    return Decimal(str(value))


def _fmt(value: Decimal | None, quantum: str) -> str | None:
    if value is None:
        return None
    return format(value.quantize(Decimal(quantum), rounding=ROUND_HALF_UP), "f")


def _field(row: Any, name: str) -> Decimal | None:
    if row is None:
        return None
    return _to_decimal(getattr(row, name, None))


def _compare(value: Decimal, operator: str, threshold: Decimal | str) -> bool:
    if isinstance(threshold, str):
        # Seuil textuel (code pays, code produit) : seule l'égalité a un sens.
        return operator == "==" and str(value) == threshold
    if operator == ">=":
        return value >= threshold
    if operator == "<=":
        return value <= threshold
    if operator == ">":
        return value > threshold
    if operator == "<":
        return value < threshold
    if operator == "==":
        return value == threshold
    raise ValueError(f"Opérateur de règle inconnu : {operator!r}")


def _variant(
    value: Decimal | None,
    *,
    quantum: str,
    formula: str,
    status: str | None = None,
    reason: str | None = None,
    components: dict[str, Any] | None = None,
) -> dict:
    effective_status = status or ("calcule" if value is not None else "non_calculable")
    return {
        "value": _fmt(value, quantum) if value is not None else None,
        "status": effective_status,
        "formula": formula,
        "reason": reason,
        "components": {
            key: (
                _fmt(item, "0.01") if isinstance(item, Decimal)
                else item.isoformat() if isinstance(item, (date, datetime))
                else str(item) if isinstance(item, UUID)
                else item
            )
            for key, item in (components or {}).items()
        },
    }


def _ratio(
    label: str,
    unit: str,
    variants: dict[str, dict],
    retained: str,
) -> dict:
    selected = variants[retained]
    return {
        "label": label,
        "unit": unit,
        "convention": retained,
        "value": selected["value"],
        "status": selected["status"],
        "formula": selected["formula"],
        "reason": selected["reason"],
        "variants": variants,
    }


def _months_between(start: date, end: date) -> int:
    months = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day < start.day:
        months -= 1
    return months


# ---------------------------------------------------------------------------
# Calcul pur (sans base de données) — testable entreprise par entreprise
# ---------------------------------------------------------------------------
def compute_business_analysis(
    *,
    customer: Any,
    financials: Sequence[BusinessFinancials],
    commitments: Sequence[CompanyCommitment],
    top_clients: Sequence[CompanyTopClient],
    collaterals: Sequence[Collateral],
    requested_amount_fcfa: Decimal | None,
    duration_months: int | None,
    proposed_rate_percent: Decimal | None,
    insurance_fcfa: Decimal | None,
    analysis_date: date,
    referential: BusinessReferential,
) -> dict:
    """Analyse financière d'une personne morale, sans IA et sans score unique."""
    if getattr(customer, "client_type", None) != "personne_morale":
        raise ValueError("L'analyse financière ne s'applique qu'aux personnes morales.")

    ordered = sorted(financials, key=lambda row: row.fiscal_year, reverse=True)
    by_year: dict[int, BusinessFinancials] = {}
    for row in ordered:
        by_year.setdefault(row.fiscal_year, row)
    latest = ordered[0] if ordered else None
    previous = by_year.get(latest.fiscal_year - 1) if latest else None
    two_years_ago = by_year.get(latest.fiscal_year - 2) if latest else None

    days_basis = Decimal(referential.bfr_days_basis)
    conventions = referential.conventions
    missing_data: list[dict] = []
    limits: list[str] = []
    alerts: list[dict] = []

    def add_missing(code: str, label: str, section: str, impact: str) -> None:
        if any(item["code"] == code for item in missing_data):
            return
        missing_data.append({
            "code": code,
            "label": label,
            "section": section,
            "impact": impact,
        })

    if latest is None:
        add_missing(
            "financials",
            "aucun exercice financier",
            "etats_financiers",
            "tous les ratios sont non calculables",
        )
    else:
        for field in REQUIRED_FINANCIAL_FIELDS:
            if getattr(latest, field, None) is None:
                add_missing(
                    f"financials.{latest.fiscal_year}.{field}",
                    f"exercice {latest.fiscal_year} : {FINANCIAL_LABELS.get(field, field)}",
                    "etats_financiers",
                    FIELD_IMPACTS.get(field, "ratios dépendants non calculables"),
                )
        if two_years_ago is None:
            add_missing(
                f"financials.{latest.fiscal_year - 2}",
                f"exercice {latest.fiscal_year - 2} absent",
                "etats_financiers",
                "croissance du chiffre d'affaires sur deux exercices non calculable",
            )
        if previous is None:
            add_missing(
                f"financials.{latest.fiscal_year - 1}",
                f"exercice {latest.fiscal_year - 1} absent",
                "etats_financiers",
                "variante B du BFR (BFR moyen) non calculable",
            )

    # ----------------------------------------------------------------
    # 1. Couverture du service de la dette (DSCR)
    # ----------------------------------------------------------------
    if commitments:
        installments = [_to_decimal(item.installment_amount_fcfa) for item in commitments]
        existing_annual_service = (
            None if any(value is None for value in installments)
            else sum(installments, ZERO) * TWELVE  # type: ignore[arg-type]
        )
    else:
        existing_annual_service = ZERO
        add_missing(
            "company_commitments",
            "aucun engagement existant enregistré",
            "engagements",
            "annuité existante retenue à 0 ; 0 engagement n'équivaut pas à une absence de dette",
        )

    new_annual_service = ZERO
    if (
        requested_amount_fcfa is not None
        and requested_amount_fcfa > 0
        and duration_months
        and duration_months > 0
        and proposed_rate_percent is not None
    ):
        monthly_payment = calculate_monthly_payment(
            requested_amount_fcfa, proposed_rate_percent, duration_months
        )
        insurance = _to_decimal(insurance_fcfa) or ZERO
        monthly_insurance = (
            insurance / Decimal(duration_months)
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        new_annual_service = (monthly_payment + monthly_insurance) * TWELVE

    total_annual_service = (
        None if existing_annual_service is None
        else existing_annual_service + new_annual_service
    )

    ebitda = _field(latest, "ebitda_fcfa")
    net_income = _field(latest, "net_income_fcfa")
    depreciation = _field(latest, "depreciation_amortization_fcfa")
    caf = net_income + depreciation if net_income is not None and depreciation is not None else None

    dscr_components = {
        "ebitda": ebitda,
        "caf": caf,
        "existing_annual_service": existing_annual_service,
        "new_annual_service": new_annual_service,
        "total_annual_service": total_annual_service,
    }
    if total_annual_service is None:
        dscr_reason = "annuité existante inconnue (une échéance d'engagement est manquante)"
    elif total_annual_service <= 0:
        dscr_reason = "annuité totale nulle : le ratio n'a pas de dénominateur"
    else:
        dscr_reason = None

    dscr_a = dscr_b = None
    dscr_a_reason = dscr_b_reason = dscr_reason
    if dscr_reason is None:
        if ebitda is None:
            dscr_a_reason = "excédent brut d'exploitation non renseigné"
        else:
            dscr_a = ebitda / total_annual_service
        if caf is None:
            dscr_b_reason = "résultat net ou dotations aux amortissements non renseignés"
        else:
            dscr_b = caf / total_annual_service

    dscr_variants = {
        "A": _variant(
            dscr_a,
            quantum="0.0001",
            formula="EBE / (annuité existante + annuité nouvelle)",
            reason=dscr_a_reason,
            components=dscr_components,
        ),
        "B": _variant(
            dscr_b,
            quantum="0.0001",
            formula="CAF (résultat net + dotations) / (annuité existante + annuité nouvelle)",
            reason=dscr_b_reason,
            components=dscr_components,
        ),
    }

    # ----------------------------------------------------------------
    # 2. Dette financière nette / EBE
    # ----------------------------------------------------------------
    financial_debt = _field(latest, "financial_debt_fcfa")
    cash = _field(latest, "cash_fcfa")
    net_debt = (
        financial_debt - cash
        if financial_debt is not None and cash is not None
        else None
    )
    net_debt_ebitda = None
    if net_debt is None:
        net_debt_reason = "dette financière ou trésorerie non renseignée"
    elif ebitda is None:
        net_debt_reason = "excédent brut d'exploitation non renseigné"
    elif ebitda <= 0:
        net_debt_reason = "EBITDA nul ou négatif : le ratio n'a pas de dénominateur pertinent"
    else:
        net_debt_reason = None
        net_debt_ebitda = net_debt / ebitda

    # ----------------------------------------------------------------
    # 3. Fonds propres / total du bilan
    # ----------------------------------------------------------------
    equity = _field(latest, "equity_fcfa")
    total_assets = _field(latest, "total_assets_fcfa")
    equity_ratio = None
    if equity is None or total_assets is None:
        equity_reason = "fonds propres ou total du bilan non renseigné"
    elif total_assets <= 0:
        equity_reason = "total du bilan nul ou négatif : le ratio n'a pas de dénominateur"
    else:
        equity_reason = None
        equity_ratio = equity / total_assets * HUNDRED

    # ----------------------------------------------------------------
    # 4. BFR en jours de chiffre d'affaires
    # ----------------------------------------------------------------
    def _bfr(row: BusinessFinancials | None) -> Decimal | None:
        if row is None:
            return None
        inventory = _field(row, "inventory_fcfa")
        receivables = _field(row, "accounts_receivable_fcfa")
        supplier_debt = _field(row, "supplier_debt_fcfa")
        if inventory is None or receivables is None or supplier_debt is None:
            return None
        return inventory + receivables - supplier_debt

    revenue = _field(latest, "revenue_fcfa")
    bfr_latest = _bfr(latest)
    bfr_previous = _bfr(previous)
    bfr_closing_days = None
    bfr_average_days = None

    if bfr_latest is None:
        bfr_reason_a = "composantes du BFR non renseignées"
    elif revenue is None or revenue <= 0:
        bfr_reason_a = "chiffre d'affaires nul ou non renseigné"
    else:
        bfr_reason_a = None
        bfr_closing_days = bfr_latest / revenue * days_basis

    if bfr_latest is None or bfr_previous is None:
        bfr_reason_b = "exercice N-1 absent ou incomplet : BFR moyen non calculable"
    elif revenue is None or revenue <= 0:
        bfr_reason_b = "chiffre d'affaires nul ou non renseigné"
    else:
        bfr_reason_b = None
        bfr_average_days = ((bfr_latest + bfr_previous) / Decimal(2)) / revenue * days_basis

    bfr_variants = {
        "A": _variant(
            bfr_closing_days,
            quantum="0.01",
            formula=f"BFR de clôture / CA × {referential.bfr_days_basis}",
            reason=bfr_reason_a,
            components={
                "inventory": _field(latest, "inventory_fcfa"),
                "accounts_receivable": _field(latest, "accounts_receivable_fcfa"),
                "supplier_debt": _field(latest, "supplier_debt_fcfa"),
                "working_capital_requirement": bfr_latest,
                "revenue": revenue,
                "days_basis": referential.bfr_days_basis,
            },
        ),
        "B": _variant(
            bfr_average_days,
            quantum="0.01",
            formula=f"BFR moyen (N et N-1) / CA × {referential.bfr_days_basis}",
            reason=bfr_reason_b,
            components={
                "working_capital_requirement": bfr_latest,
                "working_capital_requirement_previous": bfr_previous,
                "revenue": revenue,
                "days_basis": referential.bfr_days_basis,
            },
        ),
    }

    # ----------------------------------------------------------------
    # 5. Croissance du CA sur deux exercices et marge d'exploitation
    # ----------------------------------------------------------------
    revenue_two_years_ago = _field(two_years_ago, "revenue_fcfa")
    growth_cagr = growth_simple = None
    if two_years_ago is None:
        growth_reason = f"exercice {latest.fiscal_year - 2 if latest else 'N-2'} absent"
    elif revenue is None or revenue_two_years_ago is None:
        growth_reason = "chiffre d'affaires non renseigné sur l'un des deux exercices"
    elif revenue_two_years_ago <= 0:
        growth_reason = "chiffre d'affaires N-2 nul ou négatif : la croissance n'est pas calculable"
    else:
        growth_reason = None
        growth_cagr = ((revenue / revenue_two_years_ago).sqrt() - ONE) * HUNDRED
        growth_simple = (revenue - revenue_two_years_ago) / revenue_two_years_ago * HUNDRED

    growth_variants = {
        "A": _variant(
            growth_cagr,
            quantum="0.01",
            formula="((CA_N / CA_N-2)^(1/2) − 1) × 100",
            reason=growth_reason,
            components={
                "revenue_latest": revenue,
                "revenue_two_years_ago": revenue_two_years_ago,
            },
        ),
        "B": _variant(
            growth_simple,
            quantum="0.01",
            formula="((CA_N − CA_N-2) / CA_N-2) × 100",
            reason=growth_reason,
            components={
                "revenue_latest": revenue,
                "revenue_two_years_ago": revenue_two_years_ago,
            },
        ),
    }

    ebit = _field(latest, "ebit_fcfa")
    operating_margin = None
    if ebit is None:
        margin_reason = "résultat d'exploitation non renseigné"
    elif revenue is None or revenue <= 0:
        margin_reason = "chiffre d'affaires nul ou non renseigné"
    else:
        margin_reason = None
        operating_margin = ebit / revenue * HUNDRED

    # ----------------------------------------------------------------
    # 6. Liquidité générale (si les données existent)
    # ----------------------------------------------------------------
    inventory = _field(latest, "inventory_fcfa")
    receivables = _field(latest, "accounts_receivable_fcfa")
    supplier_debt = _field(latest, "supplier_debt_fcfa")
    current_ratio = quick_ratio = None
    if inventory is None or receivables is None or cash is None or supplier_debt is None:
        liquidity_reason = "stocks, créances, trésorerie ou dettes fournisseurs non renseignés"
    elif supplier_debt <= 0:
        liquidity_reason = "dettes fournisseurs nulles : le ratio n'a pas de dénominateur"
    else:
        liquidity_reason = None
        current_ratio = (inventory + receivables + cash) / supplier_debt
        quick_ratio = (receivables + cash) / supplier_debt

    liquidity_variants = {
        "A": _variant(
            current_ratio,
            quantum="0.0001",
            formula="(stocks + créances clients + trésorerie) / dettes fournisseurs",
            reason=liquidity_reason,
            components={
                "inventory": inventory,
                "accounts_receivable": receivables,
                "cash": cash,
                "supplier_debt": supplier_debt,
            },
        ),
        "B": _variant(
            quick_ratio,
            quantum="0.0001",
            formula="(créances clients + trésorerie) / dettes fournisseurs",
            reason=liquidity_reason,
            components={
                "accounts_receivable": receivables,
                "cash": cash,
                "supplier_debt": supplier_debt,
            },
        ),
    }

    # ----------------------------------------------------------------
    # 7. Concentration des clients (trois premiers)
    # ----------------------------------------------------------------
    concentration = None
    concentration_status = None
    concentration_reason = None
    concentration_count = 0
    shares: list[Decimal] = []
    latest_year = latest.fiscal_year if latest else None
    if latest_year is not None:
        year_rows = [row for row in top_clients if row.fiscal_year == latest_year]
        concentration_count = len(year_rows)
        if not year_rows:
            concentration_reason = f"top clients non renseignés pour l'exercice {latest_year}"
        else:
            raw_shares = [_to_decimal(row.revenue_share_percent) for row in year_rows]
            if any(value is None for value in raw_shares):
                concentration_reason = "une part de chiffre d'affaires est manquante"
            else:
                shares = [value for value in raw_shares if value is not None]
                concentration = sum(shares, ZERO)
                if len(year_rows) >= 3:
                    concentration_status = "calcule"
                else:
                    concentration_status = "partiel"
                    add_missing(
                        f"company_top_clients.{latest_year}",
                        f"moins de trois clients principaux pour l'exercice {latest_year}",
                        "concentration_clients",
                        "la concentration est une borne inférieure, la règle ne peut pas conclure",
                    )
    else:
        concentration_reason = "aucun exercice financier"

    # ----------------------------------------------------------------
    # 8. Couverture par les garanties
    # ----------------------------------------------------------------
    requested_amount = _to_decimal(requested_amount_fcfa)

    def _weighted_collateral(rows: Sequence[Collateral]) -> tuple[Decimal, int, int]:
        total = ZERO
        counted = 0
        missing = 0
        for item in rows:
            value = _to_decimal(item.estimated_value_fcfa)
            retention = _to_decimal(item.retention_rate_percent)
            if value is None or retention is None:
                missing += 1
                continue
            total += value * retention / HUNDRED
            counted += 1
        return total, counted, missing

    coverage_a = coverage_b = None
    coverage_reason = None
    weighted_all, counted_all, missing_all = _weighted_collateral(collaterals)
    rank_one = [item for item in collaterals if item.lien_rank == 1]
    weighted_rank_one, counted_rank_one, missing_rank_one = _weighted_collateral(rank_one)

    if requested_amount is None or requested_amount <= 0:
        coverage_reason = "montant demandé absent ou nul"
    elif not collaterals:
        coverage_a = ZERO
        coverage_b = ZERO
    elif counted_all == 0:
        coverage_reason = "aucune garantie ne porte à la fois une valeur estimée et une quotité"
    else:
        coverage_a = weighted_all / requested_amount
        coverage_b = (
            weighted_rank_one / requested_amount if counted_rank_one > 0 else None
        )

    for index, item in enumerate(collaterals):
        identifier = getattr(item, "id", None) or index
        if getattr(item, "estimated_value_fcfa", None) is None:
            add_missing(
                f"collateral.{identifier}.estimated_value_fcfa",
                f"garantie {identifier} : valeur estimée",
                "garanties",
                "exclue de la couverture pondérée",
            )
        if getattr(item, "retention_rate_percent", None) is None:
            add_missing(
                f"collateral.{identifier}.retention_rate_percent",
                f"garantie {identifier} : quotité retenue",
                "garanties",
                "exclue de la couverture pondérée",
            )
        if getattr(item, "lien_rank", None) is None:
            add_missing(
                f"collateral.{identifier}.lien_rank",
                f"garantie {identifier} : rang",
                "garanties",
                "non retenue dans la convention B (rang 1 seulement)",
            )

    coverage_status_a = "calcule"
    coverage_status_b = "calcule"
    if coverage_a is None:
        coverage_status_a = "non_calculable"
    elif missing_all:
        coverage_status_a = "partiel"
    if coverage_b is None:
        coverage_status_b = "non_calculable"
    elif missing_rank_one:
        coverage_status_b = "partiel"

    coverage_variants = {
        "A": _variant(
            coverage_a,
            quantum="0.0001",
            formula="Σ (valeur estimée × quotité) / montant demandé, toutes garanties",
            status=coverage_status_a,
            reason=coverage_reason,
            components={
                "weighted_value": weighted_all,
                "requested_amount": requested_amount,
                "collateral_count": len(collaterals),
                "counted_collateral_count": counted_all,
                "missing_collateral_count": missing_all,
            },
        ),
        "B": _variant(
            coverage_b,
            quantum="0.0001",
            formula="Σ (valeur estimée × quotité) / montant demandé, garanties de rang 1",
            status=coverage_status_b,
            reason=(
                coverage_reason
                or ("aucune garantie de rang 1 valorisée" if coverage_b is None else None)
            ),
            components={
                "weighted_value": weighted_rank_one,
                "requested_amount": requested_amount,
                "collateral_count": len(rank_one),
                "counted_collateral_count": counted_rank_one,
                "missing_collateral_count": missing_rank_one,
            },
        ),
    }

    # ----------------------------------------------------------------
    # 9. Ancienneté de l'entreprise
    # ----------------------------------------------------------------
    incorporation_date = getattr(customer, "incorporation_date", None)
    age_months = None
    if incorporation_date is None:
        age_reason = "date de création non renseignée"
        add_missing(
            "customers.incorporation_date",
            "date de création de l'entreprise",
            "identite",
            "ancienneté et règle d'existence non calculables",
        )
    else:
        age_reason = None
        age_months = _months_between(incorporation_date, analysis_date)

    # ----------------------------------------------------------------
    # Ratios exposés
    # ----------------------------------------------------------------
    ratios = {
        "dscr": _ratio(
            "Couverture du service de la dette",
            "ratio",
            dscr_variants,
            conventions["dscr_flux"],
        ),
        "net_debt_to_ebitda": _ratio(
            "Dette financière nette / excédent brut d'exploitation",
            "ratio",
            {
                "A": _variant(
                    net_debt_ebitda,
                    quantum="0.0001",
                    formula="(dettes financières − trésorerie) / EBE",
                    reason=net_debt_reason,
                    components={
                        "financial_debt": financial_debt,
                        "cash": cash,
                        "net_financial_debt": net_debt,
                        "ebitda": ebitda,
                    },
                ),
            },
            "A",
        ),
        "equity_to_total_assets": _ratio(
            "Fonds propres / total du bilan",
            "pourcent",
            {
                "A": _variant(
                    equity_ratio,
                    quantum="0.01",
                    formula="fonds propres / total du bilan × 100",
                    reason=equity_reason,
                    components={"equity": equity, "total_assets": total_assets},
                ),
            },
            "A",
        ),
        "working_capital_days": _ratio(
            "Besoin en fonds de roulement en jours de chiffre d'affaires",
            "jours",
            bfr_variants,
            conventions["bfr_methode"],
        ),
        "revenue_growth": _ratio(
            "Croissance du chiffre d'affaires sur deux exercices",
            "pourcent",
            growth_variants,
            conventions["croissance_methode"],
        ),
        "operating_margin": _ratio(
            "Marge d'exploitation",
            "pourcent",
            {
                "A": _variant(
                    operating_margin,
                    quantum="0.01",
                    formula="résultat d'exploitation / chiffre d'affaires × 100",
                    reason=margin_reason,
                    components={"ebit": ebit, "revenue": revenue},
                ),
            },
            "A",
        ),
        "current_ratio": _ratio(
            "Liquidité générale",
            "ratio",
            liquidity_variants,
            conventions["liquidite_methode"],
        ),
        "client_concentration": _ratio(
            "Concentration des trois premiers clients",
            "pourcent",
            {
                "A": _variant(
                    concentration,
                    quantum="0.01",
                    formula="somme des parts de CA des trois premiers clients × 100",
                    status=concentration_status,
                    reason=concentration_reason,
                    components={
                        "fiscal_year": latest_year,
                        "client_count": concentration_count,
                        "shares": [str(share) for share in shares],
                    },
                ),
            },
            "A",
        ),
        "collateral_coverage": _ratio(
            "Couverture par les garanties",
            "ratio",
            coverage_variants,
            conventions["garanties_perimetre"],
        ),
        "company_age": _ratio(
            "Ancienneté de l'entreprise",
            "mois",
            {
                "A": _variant(
                    Decimal(age_months) if age_months is not None else None,
                    quantum="1",
                    formula="mois entiers entre la date de création et la date d'analyse",
                    reason=age_reason,
                    components={"incorporation_date": incorporation_date, "analysis_date": analysis_date},
                ),
            },
            "A",
        ),
    }

    # ----------------------------------------------------------------
    # Contrôle des règles — seuils lus dans le référentiel
    # ----------------------------------------------------------------
    metrics = {
        "DSCR": {
            "value": dscr_a,
            "status": dscr_variants["A"]["status"],
            "reason": dscr_a_reason,
            "quantum": "0.0001",
            "partial": False,
        },
        "DETTE_NETTE_EBITDA": {
            "value": net_debt_ebitda,
            "status": "calcule" if net_debt_ebitda is not None else "non_calculable",
            "reason": net_debt_reason,
            "quantum": "0.0001",
            "partial": False,
        },
        "FONDS_PROPRES_BILAN": {
            "value": equity_ratio,
            "status": "calcule" if equity_ratio is not None else "non_calculable",
            "reason": equity_reason,
            "quantum": "0.01",
            "partial": False,
        },
        "CONCENTRATION_CLIENTS": {
            "value": concentration,
            "status": concentration_status or "non_calculable",
            "reason": concentration_reason,
            "quantum": "0.01",
            "partial": concentration_status == "partiel",
        },
        "ANCIENNETE_MOIS": {
            "value": Decimal(age_months) if age_months is not None else None,
            "status": "calcule" if age_months is not None else "non_calculable",
            "reason": age_reason,
            "quantum": "1",
            "partial": False,
        },
    }

    def evaluate(rule) -> tuple[str | None, str | None]:
        metric = metrics.get(rule.ratio_code)
        if metric is None or metric["value"] is None:
            return None, (metric or {}).get("reason") or "ratio non fourni par le moteur"
        value = metric["value"]
        if metric["partial"]:
            # Une borne inférieure déjà au-dessus du seuil suffit à conclure pour
            # une règle « au plus ». En dessous, on ne peut pas conclure.
            if (
                rule.operator == "<="
                and isinstance(rule.threshold, Decimal)
                and value > rule.threshold
            ):
                return value, None
            return value, "donnée partielle : la valeur est une borne inférieure"
        return value, None

    rules: list[dict] = []
    for rule in referential.rules:
        metric = metrics.get(rule.ratio_code)
        value, reason = evaluate(rule)
        if value is None:
            status = "non_evaluable"
        elif metric is not None and metric["partial"]:
            status = "non_satisfaite" if reason is None else "non_evaluable"
        else:
            status = "satisfaite" if _compare(value, rule.operator, rule.threshold) else "non_satisfaite"

        item = {
            "code": rule.code,
            "label": rule.label,
            "ratio": rule.ratio_code,
            "operator": rule.operator,
            "threshold": str(rule.threshold),
            "unit": rule.unit,
            "value": _fmt(value, (metric or {}).get("quantum", "0.01")),
            "status": status,
            "blocking": rule.blocking,
            "justification": rule.justification,
            "referential_version": referential.code,
        }
        if reason:
            item["reason"] = reason

        if rule.ratio_code == "DSCR":
            def _dscr_rule_status(candidate: Decimal | None) -> str:
                if candidate is None:
                    return "non_evaluable"
                return "satisfaite" if _compare(candidate, rule.operator, rule.threshold) else "non_satisfaite"

            item["variants"] = {
                "A": {
                    "label": "Flux = excédent brut d'exploitation (EBE)",
                    "value": _fmt(dscr_a, "0.0001"),
                    "status": _dscr_rule_status(dscr_a),
                },
                "B": {
                    "label": "Flux = capacité d'autofinancement (CAF = résultat net + dotations)",
                    "value": _fmt(dscr_b, "0.0001"),
                    "status": _dscr_rule_status(dscr_b),
                },
            }

        rules.append(item)

    # ----------------------------------------------------------------
    # Signaux d'alerte
    # ----------------------------------------------------------------
    def add_alert(code: str, severity: str, message: str, **extra: Any) -> None:
        if any(alert["code"] == code for alert in alerts):
            return
        alerts.append({"code": code, "severity": severity, "message": message, **extra})

    for item in rules:
        if item["status"] == "non_satisfaite":
            add_alert(
                f"RULE_{item['code']}",
                "critique" if item["blocking"] else "avertissement",
                f"Règle « {item['label']} » non satisfaite : {item['value']} {item['unit']} "
                f"contre un seuil {item['operator']} {item['threshold']} {item['unit']} "
                f"(référentiel {item['referential_version']}).",
                rule_code=item["code"],
            )
        elif item["status"] == "non_evaluable":
            add_alert(
                f"RULE_{item['code']}_NON_EVALUABLE",
                "avertissement",
                f"Règle « {item['label']} » non évaluable : {item.get('reason') or 'donnée manquante'}.",
                rule_code=item["code"],
            )

    if ebitda is not None and ebitda <= 0:
        add_alert(
            "EBITDA_NON_POSITIF",
            "critique",
            f"EBITDA de {_fmt(ebitda, '0.01')} FCFA : l'exploitation ne dégage aucun flux "
            "pour le service de la dette.",
        )
    if net_income is not None and net_income < 0:
        add_alert(
            "RESULTAT_NET_NEGATIF",
            "avertissement",
            f"Résultat net négatif ({_fmt(net_income, '0.01')} FCFA) sur le dernier exercice.",
        )
    if equity is not None and equity < 0:
        add_alert(
            "FONDS_PROPRES_NEGATIFS",
            "critique",
            f"Fonds propres négatifs ({_fmt(equity, '0.01')} FCFA) : le bilan est en cessation de solvabilité.",
        )
    if dscr_a is not None and dscr_a < ONE:
        add_alert(
            "DSCR_INFERIEUR_A_UN",
            "critique",
            f"Le flux disponible ({_fmt(dscr_a, '0.0001')}) ne couvre pas le service de la dette : "
            "le ratio est inférieur à 1.",
        )
    if (
        dscr_a is not None and dscr_b is not None
        and dscr_a >= ONE and dscr_b < ONE
    ):
        add_alert(
            "DSCR_CONVENTIONS_DIVERGENTES",
            "avertissement",
            "Le DSCR est satisfaisant avec l'EBE mais inférieur à 1 avec la CAF : "
            "le choix de la convention de flux change la conclusion.",
        )
    if concentration_status == "partiel":
        add_alert(
            "CONCENTRATION_PARTIELLE",
            "avertissement",
            "Moins de trois clients principaux sont renseignés : la concentration affichée est "
            "une borne inférieure.",
        )
    if collaterals and (missing_all or missing_rank_one):
        add_alert(
            "GARANTIES_PARTIELLES",
            "avertissement",
            "Au moins une garantie est dépourvue de valeur estimée, de quotité ou de rang : "
            "la couverture est calculée sur les seules garanties complètes.",
        )
    if not collaterals:
        add_alert(
            "AUCUNE_GARANTIE",
            "information",
            "Aucune garantie n'est enregistrée sur la fiche : la couverture est nulle.",
        )
    if bfr_latest is not None and bfr_latest < 0:
        add_alert(
            "BFR_NEGATIF",
            "information",
            f"BFR négatif ({_fmt(bfr_latest, '0.01')} FCFA) : le cycle est financé par les "
            "dettes fournisseurs. Ce n'est pas une anomalie en soi.",
        )

    # ----------------------------------------------------------------
    # Limites (méthode et périmètre)
    # ----------------------------------------------------------------
    static_limits = [
        "Analyse déterministe en Decimal, sans IA pour les personnes morales.",
        "Le flux et l'annuité ne portent pas nécessairement sur la même période : flux du dernier "
        "exercice clos, annuité des engagements en cours et de la nouvelle demande.",
        "Les échéances des engagements existants sont supposées mensuelles et annualisées × 12.",
        "L'annuité nouvelle est calculée sur le taux nominal (assurance incluse, frais d'octroi "
        "exclus) ; elle contient déjà les intérêts, qui ne sont donc pas ajoutés une seconde fois "
        "au dénominateur du DSCR.",
        "La CAF est simplifiée (résultat net + dotations aux amortissements) : ni impôt payé ni "
        "variation du besoin en fonds de roulement n'en sont déduits.",
        "La liquidité générale ignore la part à court terme de la dette financière, absente du "
        "modèle ; elle ne vaut que si les dettes fournisseurs représentent le passif court terme.",
        f"Le BFR est calculé au bilan de clôture (stocks + créances clients − dettes fournisseurs) "
        f"et rapporté au chiffre d'affaires de l'exercice sur {referential.bfr_days_basis} jours.",
        "La couverture par les garanties retient la valeur estimée × la quotité ; ni frais de "
        "réalisation ni délai de vente ne sont déduits.",
        "Aucun score unique ni probabilité de défaut n'est calculé : les ratios et les règles "
        "restent séparés et la décision est humaine.",
    ]
    for text in static_limits:
        if text not in limits:
            limits.append(text)

    if referential.status != "approved":
        limits.append(
            f"Référentiel {referential.code} au statut « {referential.status} » : jeu d'hypothèses "
            "non approuvé par le comité de crédit."
        )
    if requested_amount is None or requested_amount <= 0:
        limits.append(
            "Aucune nouvelle annuité n'a été fournie : le DSCR porte sur le seul service de la "
            "dette existante."
        )
    if not commitments:
        limits.append(
            "Aucun engagement existant enregistré : l'annuité existante est retenue à 0 ; "
            "0 engagement n'équivaut pas à une absence de dette."
        )
    if latest is not None:
        limits.append(
            f"Analyse fondée sur l'exercice {latest.fiscal_year} ; les exercices antérieurs ne "
            "servent qu'à la croissance et à la variante BFR moyen."
        )
    limits.append(
        "La couverture par les garanties n'est pas une perte attendue : elle ne remplace ni une "
        "expertise ni une décote prudentielle."
    )

    # ----------------------------------------------------------------
    # 10. Ratios par exercice (trois derniers exercices)
    # ----------------------------------------------------------------
    def _exercise_ratio(
        value: Decimal | None,
        *,
        unit: str,
        quantum: str,
        formula: str,
        reason: str | None = None,
        status: str | None = None,
    ) -> dict:
        item = _variant(
            value, quantum=quantum, formula=formula, reason=reason, status=status
        )
        item["unit"] = unit
        return item

    def _exercise_block(row: BusinessFinancials) -> dict:
        fy = row.fiscal_year
        previous_row = by_year.get(fy - 1)
        two_years_before = by_year.get(fy - 2)

        revenue_row = _field(row, "revenue_fcfa")
        ebitda_row = _field(row, "ebitda_fcfa")
        ebit_row = _field(row, "ebit_fcfa")
        equity_row = _field(row, "equity_fcfa")
        assets_row = _field(row, "total_assets_fcfa")
        debt_row = _field(row, "financial_debt_fcfa")
        cash_row = _field(row, "cash_fcfa")
        inventory_row = _field(row, "inventory_fcfa")
        receivables_row = _field(row, "accounts_receivable_fcfa")
        supplier_row = _field(row, "supplier_debt_fcfa")

        # DSCR de l'exercice : le flux est celui de l'exercice, le service de la
        # dette reste celui du dossier (engagements en cours + nouvelle demande).
        dscr_row = None
        if total_annual_service is None:
            dscr_row_reason = "annuité totale du dossier inconnue (échéance d'engagement manquante)"
        elif total_annual_service <= 0:
            dscr_row_reason = "annuité totale du dossier nulle"
        elif ebitda_row is None:
            dscr_row_reason = "EBE de l'exercice non renseigné"
        else:
            dscr_row_reason = None
            dscr_row = ebitda_row / total_annual_service

        net_debt_row = (
            debt_row - cash_row
            if debt_row is not None and cash_row is not None else None
        )
        net_debt_ebitda_row = None
        if net_debt_row is None:
            net_debt_row_reason = "dette financière ou trésorerie non renseignée"
        elif ebitda_row is None:
            net_debt_row_reason = "EBE de l'exercice non renseigné"
        elif ebitda_row <= 0:
            net_debt_row_reason = "EBE nul ou négatif : ratio sans dénominateur pertinent"
        else:
            net_debt_row_reason = None
            net_debt_ebitda_row = net_debt_row / ebitda_row

        equity_row_ratio = None
        if equity_row is None or assets_row is None:
            equity_row_reason = "fonds propres ou total du bilan non renseigné"
        elif assets_row <= 0:
            equity_row_reason = "total du bilan nul ou négatif"
        else:
            equity_row_reason = None
            equity_row_ratio = equity_row / assets_row * HUNDRED

        bfr_row = (
            inventory_row + receivables_row - supplier_row
            if inventory_row is not None
            and receivables_row is not None
            and supplier_row is not None
            else None
        )
        bfr_days_row = None
        if bfr_row is None:
            bfr_row_reason = "composantes du BFR non renseignées"
        elif revenue_row is None or revenue_row <= 0:
            bfr_row_reason = "chiffre d'affaires nul ou non renseigné"
        else:
            bfr_row_reason = None
            bfr_days_row = bfr_row / revenue_row * days_basis

        two_revenue = _field(two_years_before, "revenue_fcfa")
        growth_row = None
        if two_years_before is None:
            growth_row_reason = f"exercice {fy - 2} absent"
        elif revenue_row is None or two_revenue is None:
            growth_row_reason = "chiffre d'affaires non renseigné sur l'un des deux exercices"
        elif two_revenue <= 0:
            growth_row_reason = "chiffre d'affaires N-2 nul ou négatif"
        else:
            growth_row_reason = None
            growth_row = ((revenue_row / two_revenue).sqrt() - ONE) * HUNDRED

        margin_row = None
        if ebit_row is None:
            margin_row_reason = "résultat d'exploitation non renseigné"
        elif revenue_row is None or revenue_row <= 0:
            margin_row_reason = "chiffre d'affaires nul ou non renseigné"
        else:
            margin_row_reason = None
            margin_row = ebit_row / revenue_row * HUNDRED

        current_row = None
        if (
            inventory_row is None or receivables_row is None
            or cash_row is None or supplier_row is None
        ):
            current_row_reason = "stocks, créances, trésorerie ou dettes fournisseurs non renseignés"
        elif supplier_row <= 0:
            current_row_reason = "dettes fournisseurs nulles : ratio sans dénominateur"
        else:
            current_row_reason = None
            current_row = (inventory_row + receivables_row + cash_row) / supplier_row

        year_clients = [client for client in top_clients if client.fiscal_year == fy]
        concentration_row = None
        concentration_row_status = "non_calculable"
        concentration_row_reason = None
        raw_row_shares = [_to_decimal(client.revenue_share_percent) for client in year_clients]
        if not year_clients:
            concentration_row_reason = f"top clients non renseignés pour l'exercice {fy}"
        elif any(share is None for share in raw_row_shares):
            concentration_row_reason = "une part de chiffre d'affaires est manquante"
        else:
            concentration_row = sum(
                (share for share in raw_row_shares if share is not None), ZERO
            )
            concentration_row_status = "calcule" if len(year_clients) >= 3 else "partiel"

        missing_fields = [
            field for field in REQUIRED_FINANCIAL_FIELDS
            if getattr(row, field, None) is None
        ]

        return {
            "fiscal_year": fy,
            "closing_date": row.closing_date.isoformat() if row.closing_date else None,
            "complete": (
                bool(row.is_complete)
                if getattr(row, "is_complete", None) is not None else None
            ),
            "certification_status": row.certification_status,
            "data_source": row.data_source,
            "missing_fields": missing_fields,
            "ratios": {
                "dscr": _exercise_ratio(
                    dscr_row,
                    unit="ratio",
                    quantum="0.0001",
                    formula=(
                        "EBE de l'exercice / annuité totale du dossier "
                        "(engagements en cours + nouvelle demande)"
                    ),
                    reason=dscr_row_reason,
                ),
                "net_debt_to_ebitda": _exercise_ratio(
                    net_debt_ebitda_row,
                    unit="ratio",
                    quantum="0.0001",
                    formula="(dettes financières − trésorerie) / EBE de l'exercice",
                    reason=net_debt_row_reason,
                ),
                "equity_to_total_assets": _exercise_ratio(
                    equity_row_ratio,
                    unit="pourcent",
                    quantum="0.01",
                    formula="fonds propres / total du bilan × 100",
                    reason=equity_row_reason,
                ),
                "working_capital_days": _exercise_ratio(
                    bfr_days_row,
                    unit="jours",
                    quantum="0.01",
                    formula=f"BFR de clôture / CA × {referential.bfr_days_basis}",
                    reason=bfr_row_reason,
                ),
                "revenue_growth": _exercise_ratio(
                    growth_row,
                    unit="pourcent",
                    quantum="0.01",
                    formula="((CA_N / CA_N-2)^(1/2) − 1) × 100",
                    reason=growth_row_reason,
                ),
                "operating_margin": _exercise_ratio(
                    margin_row,
                    unit="pourcent",
                    quantum="0.01",
                    formula="résultat d'exploitation / chiffre d'affaires × 100",
                    reason=margin_row_reason,
                ),
                "current_ratio": _exercise_ratio(
                    current_row,
                    unit="ratio",
                    quantum="0.0001",
                    formula="(stocks + créances clients + trésorerie) / dettes fournisseurs",
                    reason=current_row_reason,
                ),
                "client_concentration": _exercise_ratio(
                    concentration_row,
                    unit="pourcent",
                    quantum="0.01",
                    formula="somme des parts de CA des trois premiers clients × 100",
                    reason=concentration_row_reason,
                    status=concentration_row_status,
                ),
            },
        }

    exercises = [_exercise_block(row) for row in ordered[:3]]

    blocking_failures = [item for item in rules if item["status"] == "non_satisfaite" and item["blocking"]]
    any_failure = [item for item in rules if item["status"] == "non_satisfaite"]
    any_unknown = [item for item in rules if item["status"] == "non_evaluable"]
    if blocking_failures:
        overall_status = "non_conforme"
    elif any_failure:
        overall_status = "avertissement"
    elif any_unknown:
        overall_status = "non_evaluable"
    else:
        overall_status = "conforme"

    return {
        "customer_id": str(getattr(customer, "id", "")),
        "company_name": getattr(customer, "company_name", None),
        "analysis_date": analysis_date.isoformat(),
        "fiscal_year": latest.fiscal_year if latest else None,
        "referential": {
            "code": referential.code,
            "label": referential.label,
            "status": referential.status,
            "effective_from": referential.effective_from.isoformat(),
            "approval": {
                "reference": referential.approval_reference,
                "approved_by": referential.approved_by,
                "approved_at": referential.approved_at,
            },
            "checksum_sha256": referential.checksum_sha256,
            "source": referential.source,
            "parameters": {
                "bfr_days_basis": referential.bfr_days_basis,
                "retained_conventions": dict(referential.conventions),
            },
        },
        "ratios": ratios,
        "exercises": exercises,
        "rules": rules,
        "overall_status": overall_status,
        "alerts": alerts,
        "missing_data": missing_data,
        "limits": limits,
        "score_notice": SCORE_NOTICE,
    }


# ---------------------------------------------------------------------------
# Chargement depuis la base et appel du calcul pur
# ---------------------------------------------------------------------------
def analyze_business(
    db: Session,
    customer: Customer,
    *,
    application: Any | None = None,
    requested_amount_fcfa: Decimal | None = None,
    duration_months: int | None = None,
    proposed_rate_percent: Decimal | None = None,
    insurance_fcfa: Decimal | None = None,
    analysis_date: date | None = None,
    referential: BusinessReferential | None = None,
) -> dict:
    """Analyse d'une entreprise ; les données absentes restent absentes."""
    if customer.client_type != "personne_morale":
        raise ValueError("L'analyse financière ne s'applique qu'aux personnes morales.")

    financials = (
        db.query(BusinessFinancials)
        .filter(BusinessFinancials.customer_id == customer.id)
        .order_by(BusinessFinancials.fiscal_year.desc())
        .all()
    )
    commitments = (
        db.query(CompanyCommitment)
        .filter(CompanyCommitment.customer_id == customer.id)
        .all()
    )
    top_clients = (
        db.query(CompanyTopClient)
        .filter(CompanyTopClient.customer_id == customer.id)
        .all()
    )

    if application is not None:
        collaterals = (
            db.query(Collateral)
            .filter(
                Collateral.customer_id == customer.id,
                Collateral.loan_application_id == application.id,
            )
            .all()
        )
        requested_amount_fcfa = application.requested_amount_fcfa
        duration_months = application.duration_months
        proposed_rate_percent = application.proposed_rate_percent
        insurance_fcfa = application.insurance_fcfa
    else:
        # Analyse au niveau de la fiche : seules les garanties qui ne sont
        # rattachées à aucun dossier sont retenues.
        collaterals = (
            db.query(Collateral)
            .filter(
                Collateral.customer_id == customer.id,
                Collateral.loan_application_id.is_(None),
            )
            .all()
        )

    return compute_business_analysis(
        customer=customer,
        financials=financials,
        commitments=commitments,
        top_clients=top_clients,
        collaterals=collaterals,
        requested_amount_fcfa=_to_decimal(requested_amount_fcfa),
        duration_months=duration_months,
        proposed_rate_percent=_to_decimal(proposed_rate_percent),
        insurance_fcfa=_to_decimal(insurance_fcfa),
        analysis_date=analysis_date or date.today(),
        referential=referential or load_referential(),
    )
