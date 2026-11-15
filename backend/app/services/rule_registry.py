"""Source unique des seuils de règles.

Le référentiel JSON est la référence. Ce registre :

* crée une ``RuleVersion`` de référence approuvée pour chaque règle numérique ;
* synchronise ``decision_rules`` depuis ce référentiel ;
* préserve une version approuvée manuellement (override) au lieu de l'écraser ;
* fournit les identifiants de versions appliquées à une décision.

Les seuils textuels (codes pays/produits) restent dans le JSON : la colonne
``decision_rules.threshold_value`` est numérique et ne peut pas les porter.
"""
from __future__ import annotations

from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import DecisionRule, RuleVersion
from app.services.business_referential import BusinessReferential, load_referential


class RuleSourceDivergence(RuntimeError):
    """Le JSON a changé sans nouvelle version de référentiel."""


# La contrainte SQL de decision_rules n'accepte qu'un vocabulaire fermé.
CATEGORY_BY_RATIO = {
    "AGE": "age",
    "EMPLOYMENT_STABILITY": "anciennete",
    "CONTRACT_DURATION": "duree",
    "RESIDENCE": "sectorielle",
    "INCIDENT_PAIEMENT": "incidents",
    "ENGAGEMENTS_COUNT": "credits_actifs",
    "PRODUCT": "produit",
    "FIRST_ECHEANCE": "duree",
    "DSCR": "portefeuille",
    "DETTE_NETTE_EBITDA": "portefeuille",
    "FONDS_PROPRES_BILAN": "portefeuille",
    "CONCENTRATION_CLIENTS": "sectorielle",
    "ANCIENNETE_MOIS": "anciennete",
    "DTI": "dti",
    "INCIDENTS": "incidents",
    "PD": "pd",
    "TAEG": "taeg",
}


def _baseline_version(
    db: Session, referential: BusinessReferential, rule
) -> RuleVersion:
    existing = (
        db.query(RuleVersion)
        .filter(
            RuleVersion.rule_code == rule.code,
            RuleVersion.version == referential.code,
        )
        .first()
    )
    if existing is not None:
        if Decimal(str(existing.threshold_value)) != Decimal(str(rule.threshold)):
            raise RuleSourceDivergence(
                f"Le seuil de {rule.code} a changé dans {referential.code} sans "
                "nouvelle version de référentiel."
            )
        return existing

    row = RuleVersion(
        rule_code=rule.code,
        version=referential.code,
        parent_version=None,
        label=rule.label,
        threshold_value=str(rule.threshold),
        comparison_operator=rule.operator,
        is_blocking=rule.blocking,
        status="approuvee",
        author=f"référentiel {referential.code}",
        approver=f"référentiel {referential.code}",
        effective_date=referential.effective_from,
    )
    db.add(row)
    db.flush()
    return row


def _approved_override(db: Session, rule: DecisionRule, ref_code: str) -> bool:
    """Une version approuvée hors référentiel doit survivre à la synchronisation."""
    if rule.rule_version_id is None:
        return False
    version = db.query(RuleVersion).filter(RuleVersion.id == rule.rule_version_id).first()
    if version is None or version.status != "approuvee":
        return False
    return version.version != ref_code and not version.author.startswith("référentiel ")


def sync_decision_rules(db: Session) -> dict:
    """Aligner ``decision_rules`` sur le JSON, sans écraser un override approuvé."""
    referential = load_referential()
    created = updated = preserved = skipped_text = 0

    for rule in referential.rules:
        if not isinstance(rule.threshold, Decimal):
            skipped_text += 1
            continue

        baseline = _baseline_version(db, referential, rule)
        current = (
            db.query(DecisionRule)
            .filter(DecisionRule.rule_code == rule.code)
            .first()
        )
        if current is not None and _approved_override(db, current, referential.code):
            preserved += 1
            continue
        if current is None:
            segment = rule.segment or None
            if segment and len(segment) > 20:
                segment = "personne_physique"
            current = DecisionRule(
                rule_code=rule.code,
                rule_label=rule.label,
                rule_category=CATEGORY_BY_RATIO.get(rule.ratio_code, "portefeuille"),
                segment=segment,
            )
            db.add(current)
            created += 1

        current.rule_label = rule.label
        current.threshold_value = rule.threshold
        # La table utilise `=` là où le référentiel emploie `==`.
        current.comparison_operator = "=" if rule.operator == "==" else rule.operator
        current.is_blocking = rule.blocking
        current.is_active = rule.active
        current.version = referential.code
        current.date_effet = referential.effective_from
        current.auteur = f"référentiel {referential.code}"
        current.approbateur = f"référentiel {referential.code}"
        current.rule_version_id = baseline.id
        updated += 1

    db.commit()
    return {
        "referential": referential.code,
        "created": created,
        "updated": updated,
        "preserved_overrides": preserved,
        "skipped_text_rules": skipped_text,
    }


def rule_version_ids_for_codes(db: Session, codes: list[str] | set[str]) -> dict[str, str]:
    """Carte ``rule_code → RuleVersion.id`` pour les règles appliquées."""
    if not codes:
        return {}
    rows = (
        db.query(DecisionRule)
        .filter(DecisionRule.rule_code.in_(list(codes)))
        .all()
    )
    return {
        row.rule_code: str(row.rule_version_id)
        for row in rows
        if row.rule_version_id is not None
    }
