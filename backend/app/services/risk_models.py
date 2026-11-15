"""
Credit Risk Engine (Parties 25-26) — rule_based_v1, en attendant l'entraînement
ML réel (Phase 3 de la feuille de route). Chaque estimation reste transparente
et justifiable (Partie 31 — explicabilité), pas une boîte noire.
"""
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


@dataclass
class PdResult:
    pd_estimate: Decimal
    rating_grade: str
    factors: list[str]


@dataclass
class LgdResult:
    lgd_estimate: Decimal
    factors: list[str]


@dataclass
class EadResult:
    ead_estimate_fcfa: Decimal


def estimate_pd(
    dti_ratio: Decimal,
    employment_stability_score: Decimal,
    income_regularity_score: Decimal | None,
    incidents_12m: int,
    bic_score: int | None,
    kyc_verified: bool,
    dti_threshold: Decimal | None = None,
) -> PdResult:
    """PD de base 2%, ajustée par facteurs. Bornée à [0.005, 0.95].

    ``dti_threshold`` vient du référentiel du segment : sans seuil fourni, le
    facteur d'endettement n'est pas appliqué et aucun seuil n'est inventé.
    """
    pd = Decimal("0.02")
    factors = []

    if dti_threshold is not None and dti_ratio > dti_threshold:
        excess = dti_ratio - dti_threshold
        pd += excess * Decimal("0.6")
        factors.append(
            f"Endettement au-delà du seuil de {float(dti_threshold)*100:.0f}% "
            f"({float(dti_ratio)*100:.1f}%)"
        )
    else:
        factors.append(f"Endettement maîtrisé ({float(dti_ratio)*100:.1f}%)")

    if employment_stability_score < 40:
        pd += Decimal("0.05")
        factors.append("Stabilité professionnelle faible")
    elif employment_stability_score >= 80:
        pd -= Decimal("0.005")
        factors.append("Stabilité professionnelle élevée")

    if income_regularity_score is not None and income_regularity_score < 50:
        pd += Decimal("0.02")
        factors.append("Revenus irréguliers")

    if incidents_12m > 0:
        pd += min(Decimal(incidents_12m) * Decimal("0.015"), Decimal("0.10"))
        factors.append(f"{incidents_12m} incident(s) de paiement sur 12 mois")

    if bic_score is not None:
        # Score BIC 0-999 (Partie 9) : sous 400 = dégradation, au-dessus 700 = amélioration
        if bic_score < 400:
            pd += Decimal("0.05")
            factors.append(f"Score BIC faible ({bic_score}/999)")
        elif bic_score > 700:
            pd -= Decimal("0.01")
            factors.append(f"Score BIC favorable ({bic_score}/999)")

    if not kyc_verified:
        pd += Decimal("0.03")
        factors.append("Identité non entièrement vérifiée")

    pd = max(Decimal("0.005"), min(pd, Decimal("0.95")))
    pd = pd.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)

    return PdResult(pd_estimate=pd, rating_grade=_pd_to_grade(pd), factors=factors)


def _pd_to_grade(pd: Decimal) -> str:
    scale = [
        (Decimal("0.0050"), "AAA"), (Decimal("0.0100"), "AA"), (Decimal("0.0200"), "A"),
        (Decimal("0.0400"), "BBB"), (Decimal("0.0700"), "BB"), (Decimal("0.1200"), "B"),
        (Decimal("0.2000"), "CCC"), (Decimal("0.3500"), "CC"), (Decimal("0.6000"), "C"),
    ]
    for threshold, grade in scale:
        if pd <= threshold:
            return grade
    return "D"


def estimate_lgd(exposed_amount_fcfa: Decimal, available_collateral_fcfa: Decimal) -> LgdResult:
    """Sans garantie : LGD de base 70% (proxy dossiers non garantis). Avec garantie :
    réduite proportionnellement à la couverture, plancher 15%."""
    factors = []
    if exposed_amount_fcfa <= 0:
        return LgdResult(lgd_estimate=Decimal("0.70"), factors=["Aucune exposition calculable"])

    coverage = available_collateral_fcfa / exposed_amount_fcfa
    base_lgd = Decimal("0.70")

    if coverage <= 0:
        factors.append("Aucune garantie associée au dossier")
        lgd = base_lgd
    else:
        # Recouvrement estimé à 70% de la valeur de la garantie (coûts/délai de réalisation)
        recovery_rate = min(coverage * Decimal("0.7"), Decimal("0.85"))
        lgd = max(Decimal("1.0") - recovery_rate, Decimal("0.15"))
        factors.append(f"Garantie couvrant {float(coverage)*100:.0f}% de l'exposition")

    return LgdResult(lgd_estimate=lgd.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP), factors=factors)


def estimate_ead(principal_fcfa: Decimal, accrued_interest_fcfa: Decimal = Decimal(0),
                  fees_fcfa: Decimal = Decimal(0)) -> EadResult:
    """Pour un prêt amortissable classique (non renouvelable) : EAD = principal au déblocage."""
    ead = principal_fcfa + accrued_interest_fcfa + fees_fcfa
    return EadResult(ead_estimate_fcfa=ead.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def compute_expected_loss(pd: Decimal, lgd: Decimal, ead: Decimal) -> Decimal:
    """Expected Loss = PD x LGD x EAD (Partie 25.4)."""
    return (pd * lgd * ead).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def compute_risk_index(pd: Decimal, *, score_min: int = 300, score_max: int = 850) -> int:
    """Indice de risque 300-850 issu de règles, et non une probabilité affichée.

    La valeur est une transformation monotone de la PD interne, utilisée
    uniquement pour classer les dossiers. Elle n'est pas calibrée sur des
    défauts observés et ne doit jamais être présentée comme une probabilité de
    défaut. Les bornes sont fournies par le référentiel du dossier.

    Rappel LOT 4B — Section E :
    - Pas de probabilité de défaut affichée dans l'interface.
    - Pas de calcul de perte en cas de défaut.
    - Pas de provisionnement automatique.
    - Tout modèle statistique ultérieur exige des données historiques autorisées,
      une définition du défaut et une validation indépendante.
    """
    import math
    pd_float = max(min(float(pd), 0.95), 0.005)
    log_pd_min, log_pd_max = math.log10(0.005), math.log10(0.95)
    slope = (score_min - score_max) / (log_pd_max - log_pd_min)
    value = score_max + slope * (math.log10(pd_float) - log_pd_min)
    return max(score_min, min(score_max, round(value)))


# Nom historique conservé pour les appels internes existants ; il ne doit plus
# être utilisé dans un libellé destiné à l'utilisateur.
def compute_credit_score(pd: Decimal) -> int:
    return compute_risk_index(pd)


def risk_level_from_pd(pd: Decimal) -> str:
    if pd <= Decimal("0.05"):
        return "Faible"
    if pd <= Decimal("0.12"):
        return "Modere"
    if pd <= Decimal("0.25"):
        return "Eleve"
    return "Tres_eleve"
