"""LOT 3B — chargement du référentiel versionné des ratios personnes morales.

Les seuils ne vivent jamais dans le code : ils sont lus dans un fichier JSON
versionné avec le dépôt, dont l'empreinte SHA-256 est exposée avec chaque
analyse. Modifier un seuil exige donc une nouvelle version du référentiel et
laisse une trace dans l'historique Git.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from functools import lru_cache
from pathlib import Path

DEFAULT_REFERENTIAL_PATH = (
    Path(__file__).resolve().parents[1] / "referentiel" / "business_rules_pm_2026_1.json"
)

# Ratios que le moteur sait alimenter. Un référentiel qui référence un ratio
# inconnu est refusé au chargement plutôt que silencieusement ignoré.
KNOWN_RATIO_CODES = frozenset({
    "DSCR",
    "DETTE_NETTE_EBITDA",
    "FONDS_PROPRES_BILAN",
    "CONCENTRATION_CLIENTS",
    "ANCIENNETE_MOIS",
    "AGE",
    "EMPLOYMENT_STABILITY",
    "CONTRACT_DURATION",
    "RESIDENCE",
    "INCIDENT_PAIEMENT",
    "ENGAGEMENTS_COUNT",
    "PRODUCT",
    "FIRST_ECHEANCE",
    "DTI",
    "INCIDENTS",
    "PD",
    "TAEG",
})

ALLOWED_OPERATORS = frozenset({">=", "<=", ">", "<", "=="})

CONVENTION_KEYS = (
    "dscr_flux",
    "bfr_methode",
    "croissance_methode",
    "liquidite_methode",
    "garanties_perimetre",
)


@dataclass(frozen=True)
class RuleDefinition:
    code: str
    label: str
    ratio_code: str
    operator: str
    threshold: Decimal | str
    unit: str
    segment: str | None
    blocking: bool
    active: bool
    justification: str


@dataclass(frozen=True)
class BusinessReferential:
    code: str
    label: str
    status: str
    effective_from: date
    approval_reference: str | None
    approved_by: str | None
    approved_at: str | None
    bfr_days_basis: int
    conventions: dict[str, str]
    rules: tuple[RuleDefinition, ...]
    checksum_sha256: str
    source: str

    def rule(self, code: str) -> RuleDefinition | None:
        return next((rule for rule in self.rules if rule.code == code), None)


def _require(data: dict, key: str, expected: type) -> object:
    if key not in data:
        raise ValueError(f"Référentiel invalide : clé « {key } » absente.")
    value = data[key]
    if not isinstance(value, expected):
        raise ValueError(
            f"Référentiel invalide : « {key} » doit être de type {expected.__name__}."
        )
    return value


def _parse_referential(raw: bytes, source: str) -> BusinessReferential:
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Référentiel illisible ({source}) : {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Référentiel invalide : la racine doit être un objet JSON.")

    code = str(_require(data, "code", str))
    label = str(_require(data, "libelle", str))
    status = str(_require(data, "statut", str))
    effective_from_raw = str(_require(data, "date_effet", str))
    try:
        effective_from = date.fromisoformat(effective_from_raw)
    except ValueError as exc:
        raise ValueError(
            f"Référentiel invalide : date_effet « {effective_from_raw} » n'est pas une date ISO."
        ) from exc

    approval = data.get("approbation") or {}
    if not isinstance(approval, dict):
        raise ValueError("Référentiel invalide : « approbation » doit être un objet.")

    parameters = data.get("parametres")
    if not isinstance(parameters, dict):
        raise ValueError("Référentiel invalide : « parametres » doit être un objet.")

    try:
        bfr_days_basis = int(parameters.get("base_jours_bfr"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Référentiel invalide : base_jours_bfr doit être un entier.") from exc
    if not 1 <= bfr_days_basis <= 366:
        raise ValueError("Référentiel invalide : base_jours_bfr hors bornes (1 à 366).")

    conventions_raw = parameters.get("conventions_retenues")
    if not isinstance(conventions_raw, dict):
        raise ValueError("Référentiel invalide : conventions_retenues doit être un objet.")
    conventions: dict[str, str] = {}
    for key in CONVENTION_KEYS:
        value = conventions_raw.get(key)
        if value not in ("A", "B"):
            raise ValueError(
                f"Référentiel invalide : convention « {key} » doit valoir A ou B."
            )
        conventions[key] = value

    rules_raw = data.get("regles")
    if not isinstance(rules_raw, list) or not rules_raw:
        raise ValueError("Référentiel invalide : au moins une règle est requise.")

    rules: list[RuleDefinition] = []
    seen: set[str] = set()
    for item in rules_raw:
        if not isinstance(item, dict):
            raise ValueError("Référentiel invalide : chaque règle doit être un objet.")
        rule_code = str(item.get("code") or "").strip()
        if not rule_code:
            raise ValueError("Référentiel invalide : une règle sans code.")
        if rule_code in seen:
            raise ValueError(f"Référentiel invalide : règle « {rule_code} » en double.")
        seen.add(rule_code)

        ratio_code = str(item.get("ratio") or "").strip()
        if ratio_code not in KNOWN_RATIO_CODES:
            raise ValueError(
                f"Référentiel invalide : la règle « {rule_code} » référence un ratio inconnu "
                f"« {ratio_code} »."
            )

        operator = str(item.get("operateur") or "").strip()
        # Le référentiel utilise indifféremment « = » et « == » pour l'égalité.
        if operator == "=":
            operator = "=="
        if operator not in ALLOWED_OPERATORS:
            raise ValueError(
                f"Référentiel invalide : opérateur « {operator} » inconnu pour « {rule_code} »."
            )

        raw_threshold = item.get("seuil")
        if raw_threshold is None or (
            isinstance(raw_threshold, str) and not raw_threshold.strip()
        ):
            raise ValueError(
                f"Référentiel invalide : seuil absent pour « {rule_code} »."
            )
        threshold: Decimal | str
        try:
            threshold = Decimal(str(raw_threshold))
        except (InvalidOperation, TypeError) as exc:
            # Certains seuils sont textuels (code pays, code produit) : le
            # référentiel fait foi, ils sont conservés tels quels et comparés
            # à l'identique par le moteur.
            if not isinstance(raw_threshold, str):
                raise ValueError(
                    f"Référentiel invalide : seuil illisible pour « {rule_code} »."
                ) from exc
            threshold = raw_threshold.strip()
        if isinstance(threshold, Decimal) and not threshold.is_finite():
            raise ValueError(
                f"Référentiel invalide : seuil non fini pour « {rule_code} »."
            )

        rules.append(RuleDefinition(
            code=rule_code,
            label=str(item.get("libelle") or rule_code),
            ratio_code=ratio_code,
            operator=operator,
            threshold=threshold,
            unit=str(item.get("unite") or "ratio"),
            segment=item.get("segment"),
            blocking=bool(item.get("bloquant", True)),
            active=bool(item.get("actif", True)),
            justification=str(item.get("justification") or ""),
        ))

    return BusinessReferential(
        code=code,
        label=label,
        status=status,
        effective_from=effective_from,
        approval_reference=approval.get("reference"),
        approved_by=approval.get("approuve_par"),
        approved_at=approval.get("approuve_le"),
        bfr_days_basis=bfr_days_basis,
        conventions=conventions,
        rules=tuple(rules),
        checksum_sha256=hashlib.sha256(raw).hexdigest(),
        source=source,
    )


@lru_cache(maxsize=8)
def _load_cached(path: str) -> BusinessReferential:
    raw = Path(path).read_bytes()
    return _parse_referential(raw, source=path)


def load_referential(path: str | Path | None = None) -> BusinessReferential:
    """Charge un référentiel versionné (le référentiel PM par défaut)."""
    resolved = Path(path).resolve() if path is not None else DEFAULT_REFERENTIAL_PATH.resolve()
    return _load_cached(str(resolved))