"""LOT 4 — instantané versionné du référentiel de règles personnes physiques.

Le moteur de décision lit déjà ``decision_rules`` et ``regulatory_usury_rates``.
Ce module ne remplace pas ces tables : il en prend un instantané, calcule une
empreinte et expose une version stable pour le dossier. Le prompt de l'IA ne
contient aucun seuil écrit en dur : il reçoit cet instantané, et la réponse
d'explication rappelle la version utilisée.

Une modification de seuil, d'activation ou de taux d'usure change l'empreinte
et donc la version. La version est enregistrée avec la décision
(``credit_decisions.rules_snapshot``) et renvoyée dans la réponse de l'API.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import DecisionRule, RegulatoryUsuryRate
from app.services.pricing import get_usury_threshold

# Bornes de l'indice de risque. Elles appartiennent au référentiel, pas au
# prompt : le texte envoyé au fournisseur les reçoit comme des données.
SCORE_MIN = 300
SCORE_MAX = 850


@dataclass(frozen=True)
class RuleSnapshot:
    code: str
    label: str
    threshold: Decimal | None
    operator: str | None
    blocking: bool
    active: bool


@dataclass(frozen=True)
class RuleReferential:
    code: str
    checksum: str
    rules: tuple[RuleSnapshot, ...]
    usury_threshold: Decimal
    usury_effective_from: date | None
    score_min: int = SCORE_MIN
    score_max: int = SCORE_MAX

    def rule(self, code: str) -> RuleSnapshot | None:
        return next((rule for rule in self.rules if rule.code == code), None)

    def active_rules(self) -> tuple[RuleSnapshot, ...]:
        return tuple(rule for rule in self.rules if rule.active)

    def as_dict(self) -> dict:
        """Représentation JSON-safe, sans identifiant de dossier ni de client."""
        return {
            "code": self.code,
            "checksum_sha256": self.checksum,
            "score_min": self.score_min,
            "score_max": self.score_max,
            "usury_threshold": str(self.usury_threshold),
            "usury_effective_from": (
                self.usury_effective_from.isoformat() if self.usury_effective_from else None
            ),
            "rules": [
                {
                    "code": rule.code,
                    "label": rule.label,
                    "threshold": str(rule.threshold) if rule.threshold is not None else None,
                    "operator": rule.operator,
                    "blocking": rule.blocking,
                    "active": rule.active,
                }
                for rule in self.rules
            ],
        }


def _current_usury_rate(db: Session) -> RegulatoryUsuryRate | None:
    today = date.today()
    return (
        db.query(RegulatoryUsuryRate)
        .filter(
            RegulatoryUsuryRate.institution_category == "banque",
            RegulatoryUsuryRate.effective_from <= today,
        )
        .filter(
            (RegulatoryUsuryRate.effective_to.is_(None))
            | (RegulatoryUsuryRate.effective_to >= today)
        )
        .order_by(RegulatoryUsuryRate.effective_from.desc())
        .first()
    )


def load_rule_referential(db: Session) -> RuleReferential:
    """Instantané déterministe des règles actives et du taux d'usure courant.

    La version combine la date de création la plus récente des règles et les
    huit premiers caractères de l'empreinte SHA-256. Deux appels sur le même
    état de base renvoient la même version ; un changement de seuil, de
    blocage, d'activation ou de taux d'usure la change.
    """
    rules = (
        db.query(DecisionRule)
        .order_by(DecisionRule.rule_code.asc())
        .all()
    )
    usury_threshold = get_usury_threshold(db)
    usury_rate = _current_usury_rate(db)

    snapshots = tuple(
        RuleSnapshot(
            code=rule.rule_code,
            label=rule.rule_label,
            threshold=Decimal(str(rule.threshold_value)) if rule.threshold_value is not None else None,
            operator=rule.comparison_operator,
            blocking=bool(rule.is_blocking),
            active=bool(rule.is_active),
        )
        for rule in rules
    )

    fingerprint_payload = {
        "rules": [
            {
                "code": rule.code,
                "threshold": str(rule.threshold) if rule.threshold is not None else None,
                "operator": rule.operator,
                "blocking": rule.blocking,
                "active": rule.active,
            }
            for rule in snapshots
        ],
        "usury_threshold": str(usury_threshold),
        "usury_effective_from": (
            usury_rate.effective_from.isoformat()
            if usury_rate and usury_rate.effective_from
            else None
        ),
        "score_bounds": [SCORE_MIN, SCORE_MAX],
    }
    checksum = hashlib.sha256(
        json.dumps(fingerprint_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()

    created_dates = [rule.created_at.date() for rule in rules if rule.created_at]
    stamp = max(created_dates) if created_dates else date.today()
    code = f"PP-{stamp.isoformat()}-{checksum[:8]}"

    return RuleReferential(
        code=code,
        checksum=checksum,
        rules=snapshots,
        usury_threshold=usury_threshold,
        usury_effective_from=usury_rate.effective_from if usury_rate else None,
    )
