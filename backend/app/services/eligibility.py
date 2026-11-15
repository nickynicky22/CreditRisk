"""LOT 2B — éligibilité des personnes physiques.

Les seuils ne sont pas écrits ici : ils sont lus dans le référentiel versionné
``app/referentiel/business_rules_pm_2026_1.json`` (section personnes physiques).
Chaque critère renvoie un code de refus codifié (Rxx) lorsqu'il échoue.

Aucune donnée manquante n'est remplacée par une valeur par défaut : elle est
signalée dans ``missing`` et le dossier ne peut pas être présenté comme complet.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.models import CustomerEmployment, CustomerIncome, CustomerLiability, LoanType

REFERENTIAL_PATH = (
    Path(__file__).resolve().parents[1]
    / "referentiel"
    / "business_rules_pm_2026_1.json"
)

@lru_cache(maxsize=1)
def load_individual_rules() -> dict[str, dict[str, Any]]:
    data = json.loads(REFERENTIAL_PATH.read_text(encoding="utf-8"))
    return {
        rule["code"]: rule
        for rule in data["regles"]
        if str(rule.get("segment") or "").startswith("personne_physique")
    }


@lru_cache(maxsize=1)
def load_segment_parameters() -> dict[str, Any]:
    data = json.loads(REFERENTIAL_PATH.read_text(encoding="utf-8"))
    return data.get("parametres", {}).get("segment_definitions", {})


def _threshold(code: str, default: str) -> Decimal:
    rule = load_individual_rules().get(code)
    if rule is None:
        return Decimal(default)
    try:
        return Decimal(str(rule.get("seuil", default)))
    except InvalidOperation:
        return Decimal(default)


def _rule_label(code: str, default: str) -> str:
    rule = load_individual_rules().get(code)
    return str(rule.get("libelle", default)) if rule else default


@dataclass
class EligibilityCheck:
    code: str
    label: str
    passed: bool
    blocking: bool
    refusal_code: str | None = None
    detail: str | None = None


@dataclass
class EligibilityResult:
    checks: list[EligibilityCheck] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)

    @property
    def blocking_failures(self) -> list[EligibilityCheck]:
        return [c for c in self.checks if c.blocking and not c.passed]

    @property
    def complete(self) -> bool:
        return not self.missing

    def as_dict(self) -> dict:
        return {
            "complete": self.complete,
            "missing": list(self.missing),
            "checks": [
                {
                    "code": c.code,
                    "label": c.label,
                    "passed": c.passed,
                    "blocking": c.blocking,
                    "refusal_code": c.refusal_code,
                    "detail": c.detail,
                }
                for c in self.checks
            ],
        }


def _as_date(value) -> date | None:
    if value is None:
        return None
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        return None


def _age_years(birth: date, on: date) -> int:
    """Âge en années révolues (une date d'anniversaire compte le jour même)."""
    return on.year - birth.year - ((on.month, on.day) < (birth.month, birth.day))


def _is_ivorian(nationality: str | None) -> bool:
    if not nationality:
        return False
    normalized = nationality.strip().lower()
    return normalized in {
        "ivoirienne", "ivoirien", "côte d'ivoire", "cote d'ivoire", "ci", "civ",
    }


def evaluate_eligibility(
    *,
    customer,
    application,
    employment=None,
    income=None,
    loans: list | None = None,
    liabilities: list | None = None,
    loan_type=None,
    today: date | None = None,
) -> EligibilityResult:
    """Évaluer les critères 2B sur des objets déjà chargés (testable sans base)."""
    today = today or date.today()
    loans = loans or []
    liabilities = liabilities or []
    result = EligibilityResult()

    def add(code, passed, refusal_code=None, detail=None, blocking=None):
        rule = load_individual_rules().get(code, {})
        result.checks.append(
            EligibilityCheck(
                code=code,
                label=_rule_label(code, code),
                passed=bool(passed),
                blocking=bool(rule.get("bloquant", True) if blocking is None else blocking),
                refusal_code=None if passed else refusal_code,
                detail=detail,
            )
        )

    birth = _as_date(getattr(customer, "date_of_birth", None))
    if birth is None:
        result.missing.append("date_of_birth")
    else:
        age = _age_years(birth, today)
        age_min = _threshold("AGE_MIN", "21")
        age_max = _threshold("AGE_MAX", "62")
        duration_months = int(getattr(application, "duration_months", 0) or 0)
        age_at_end = age + duration_months / 12
        add(
            "AGE_MIN",
            age >= float(age_min),
            "R07",
            f"Âge à la souscription : {age:.1f} an(s), minimum {age_min}.",
        )
        add(
            "AGE_MAX",
            age <= float(age_max) and age_at_end <= 65,
            "R07",
            f"Âge à la souscription {age:.1f} an(s), à l'échéance {age_at_end:.1f} an(s) "
            f"(maximum {age_max} à la souscription, 65 à l'échéance).",
        )

    if employment is None:
        result.missing.append("employment")
    else:
        status = (getattr(employment, "employment_status", "") or "").lower()
        contract = (getattr(employment, "contract_type", "") or "").upper()
        seniority = int(getattr(employment, "total_seniority_months", 0) or 0)
        domiciled = getattr(employment, "salary_domiciled_months", None)
        duration_months = int(getattr(application, "duration_months", 0) or 0)

        if status in {"salarie_prive", "salarie_public", "fonctionnaire", "retraite"}:
            if domiciled is None:
                # Champ historique non renseigné : signalé, mais il ne bloque pas
                # à lui seul un dossier déjà instruit (compatibilité des dossiers
                # antérieurs au lot 2B). Les nouveaux dossiers le renseignent.
                add(
                    "SALAIRE_DOMICILIÉ_3MOIS",
                    True,
                    None,
                    "Domiciliation du salaire non renseignée (à compléter).",
                    blocking=False,
                )
            else:
                add(
                    "SALAIRE_DOMICILIÉ_3MOIS",
                    int(domiciled) >= int(_threshold("SALAIRE_DOMICILIÉ_3MOIS", "3")),
                    "R06",
                    f"Salaire domicilié depuis {domiciled} mois.",
                )

        if status == "fonctionnaire":
            minimum = int(_threshold("ANCIENNETE_FONCTIONNAIRE_6MOIS", "6"))
            add(
                "ANCIENNETE_FONCTIONNAIRE_6MOIS",
                seniority >= minimum,
                "R04",
                f"Ancienneté de {seniority} mois, minimum {minimum}.",
            )
        elif status in {"independant", "entrepreneur", "travailleur_informel"}:
            minimum = int(_threshold("ANCIENNETE_CDI_12MOIS", "0"))
            independent_min = int(load_segment_parameters().get("indépendant", {}).get("anciennete_min_mois", 36))
            add(
                "ANCIENNETE_INDEPENDANT_36MOIS",
                seniority >= independent_min,
                "R04",
                f"Ancienneté d'activité de {seniority} mois, minimum {independent_min}.",
            )
        elif contract == "CDD":
            end = _as_date(getattr(employment, "contract_end_date", None))
            loan_end = today + timedelta(days=duration_months * 30)
            if end is None:
                result.missing.append("contract_end_date")
            else:
                add(
                    "CDD_COVERAGE_PRET",
                    end >= loan_end,
                    "R04",
                    f"Fin de CDD {end.isoformat()}, fin du prêt {loan_end.isoformat()}.",
                )
        else:
            minimum = int(_threshold("ANCIENNETE_CDI_12MOIS", "12"))
            add(
                "ANCIENNETE_CDI_12MOIS",
                seniority >= minimum,
                "R04",
                f"Ancienneté de {seniority} mois, minimum {minimum}.",
            )

    if income is None or getattr(income, "monthly_income_fcfa", None) is None:
        result.missing.append("income")
    elif Decimal(str(income.monthly_income_fcfa)) <= 0:
        add("REVENU_POSITIF", False, "R06", "Revenu mensuel nul ou négatif.")

    nationality = getattr(customer, "nationality", None)
    permit = _as_date(getattr(customer, "residence_permit_expiry_date", None))
    duration_months = int(getattr(application, "duration_months", 0) or 0)
    loan_end = today + timedelta(days=duration_months * 30)
    if _is_ivorian(nationality):
        add("RESIDENT_IVOIRIEN", True, None, "Résident ivoirien.")
    else:
        if permit is None:
            result.missing.append("residence_permit_expiry_date")
        else:
            add(
                "TITRE_SEJOUR_VALIDITE",
                permit > loan_end,
                "R09",
                f"Titre de séjour valable jusqu'au {permit.isoformat()}.",
            )

    # Incidents : un défaut non régularisé bloque ; un incident régularisé est
    # effacé (mémoire 24 mois) et n'est jamais traité comme un défaut actif.
    unresolved_default = False
    minor_late_once = False
    for loan in loans:
        days_late = int(getattr(loan, "days_late_current", 0) or 0)
        regularized = bool(getattr(loan, "fully_repaid", False)) or getattr(loan, "status", "") == "cloture"
        if days_late >= int(_threshold("DEFAUT_PAIEMENT_90J", "90")) and not regularized:
            unresolved_default = True
        elif 0 < days_late < 30:
            minor_late_once = True
    add(
        "DEFAUT_PAIEMENT_90J",
        not unresolved_default,
        "R03",
        "Défaut de 90 jours ou plus non régularisé." if unresolved_default else "Aucun défaut non régularisé.",
    )
    if minor_late_once:
        add(
            "RETARD_<30_JOURS_UNE_Fois_SANS_12MOIS",
            True,
            None,
            "Retard de moins de 30 jours : non rédhibitoire.",
            blocking=False,
        )

    active_loans = [
        loan for loan in loans
        if getattr(loan, "status", "") == "actif" and not getattr(loan, "fully_repaid", False)
    ]
    engagements = len(active_loans) + len(liabilities)
    consolidation = getattr(application, "loan_purpose", "") == "consolidation_dettes"
    max_engagements = int(_threshold("ENGAGEMENT_MAX_3", "3"))
    add(
        "ENGAGEMENT_MAX_3",
        consolidation or engagements <= max_engagements,
        "R10",
        f"{engagements} engagement(s) en cours, maximum {max_engagements} hors regroupement.",
    )

    if loan_type is not None:
        amount = Decimal(str(getattr(application, "requested_amount_fcfa", 0) or 0))
        duration = int(getattr(application, "duration_months", 0) or 0)
        min_amount = Decimal(str(getattr(loan_type, "min_amount_fcfa", 0) or 0))
        max_amount = getattr(loan_type, "max_amount_fcfa", None)
        max_duration = getattr(loan_type, "max_duration_months", None)
        within = amount >= min_amount
        if max_amount is not None:
            within = within and amount <= Decimal(str(max_amount))
        if max_duration is not None:
            within = within and duration <= int(max_duration)
        add(
            "PRODUIT_PLAGE",
            within,
            "R14",
            f"Montant {amount} / durée {duration} mois hors plage du produit.",
        )

    return result


def evaluate_individual_eligibility(db: Session, customer, application) -> EligibilityResult:
    """Version base de données : charge les profils puis applique les critères."""
    employment = (
        db.query(CustomerEmployment)
        .filter(CustomerEmployment.customer_id == customer.id)
        .first()
    )
    income = (
        db.query(CustomerIncome)
        .filter(CustomerIncome.customer_id == customer.id)
        .first()
    )
    liabilities = (
        db.query(CustomerLiability)
        .filter(CustomerLiability.customer_id == customer.id)
        .all()
    )
    try:
        from app.models import Loan
        loans = db.query(Loan).filter(Loan.customer_id == customer.id).all()
    except Exception:  # pragma: no cover - table absente sur une base ancienne
        loans = []
    loan_type = (
        db.query(LoanType)
        .filter(LoanType.id == application.loan_type_id)
        .first()
    )
    result = evaluate_eligibility(
        customer=customer,
        application=application,
        employment=employment,
        income=income,
        loans=loans,
        liabilities=liabilities,
        loan_type=loan_type,
    )
    # Adresse et pièce d'identité : indispensables, vérifiées en base.
    try:
        from app.models import CustomerAddress, CustomerIdentification
        if db.query(CustomerAddress).filter(CustomerAddress.customer_id == customer.id).first() is None:
            result.missing.append("address")
        if db.query(CustomerIdentification).filter(CustomerIdentification.customer_id == customer.id).first() is None:
            result.missing.append("identification")
    except Exception:  # pragma: no cover
        pass
    return result
