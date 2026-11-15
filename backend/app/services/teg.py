"""
Taux effectif global (TEG) — calcul actuariel, montants en FCFA entiers.

Convention PROVISOIRE, à valider par la banque avant tout usage réel :
  * ``i`` est le taux périodique MENSUEL ;
  * ``TEG = (1 + i)^12 − 1`` (annualisation actuarielle, pas proportionnelle) ;
  * le montant net mis à disposition est le capital diminué des frais payés à
    l'origine : frais de dossier + commissions + autres frais ;
  * chaque échéance comprend l'amortissement du capital au taux nominal ET
    l'assurance périodique (la prime totale est répartie à parts égales sur la
    durée) ;
  * tous les montants sont arrondis au FCFA entier (``ROUND_HALF_UP``) et la
    DERNIÈRE échéance absorbe l'écart d'arrondi, jamais les précédentes.

Cette convention n'est pas une vérité réglementaire : la BCEAO impose que le
plafond d'usure porte sur le taux effectif global, mais laisse à chaque
établissement le soin de documenter sa méthode. Le choix retenu ici doit être
inscrit dans la politique de crédit et validé par la conformité.
"""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext

FCFA = Decimal("1")
_PRECISION = 28
# Sentinelle : aucun taux fini ne peut être trouvé (frais absorbant le capital).
TEG_NON_CALCULABLE = Decimal("999.99")


class TegInputError(ValueError):
    """Entrée invalide pour un calcul de TEG (message destiné à l'analyste)."""


def _fcfa(value) -> int:
    return int(Decimal(str(value)).quantize(FCFA, rounding=ROUND_HALF_UP))


def _decimal(value, label: str, *, default: str | None = None) -> Decimal:
    """Convertit une entrée en Decimal fini, avec un message destiné à l'analyste.

    ``Decimal(str(None))`` lève une ``InvalidOperation`` peu lisible : les valeurs
    manquantes et les nombres non finis (NaN, infini) sont refusés explicitement.
    """
    if value is None:
        if default is None:
            raise TegInputError(f"{label} est obligatoire")
        return Decimal(default)
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise TegInputError(f"{label} doit être un nombre")
    if not result.is_finite():
        raise TegInputError(f"{label} doit être un nombre fini")
    return result


@dataclass(frozen=True)
class Schedule:
    """Échéancier en FCFA entiers (capital + intérêts + assurance)."""

    capital_fcfa: int
    duration_months: int
    installments: tuple[int, ...]
    capital_interest: tuple[int, ...]
    insurance: tuple[int, ...]

    @property
    def total_repayable_fcfa(self) -> int:
        return sum(self.installments)


@dataclass(frozen=True)
class TegResult:
    teg_percent: Decimal
    monthly_rate_percent: Decimal
    net_proceeds_fcfa: int
    schedule: Schedule


def _validate(requested_amount_fcfa, duration_months, nominal_rate_percent,
              fees_fcfa, insurance_fcfa, commission_fcfa, other_fees_fcfa) -> None:
    duration_value = _decimal(duration_months, "La durée")
    if duration_value != duration_value.to_integral_value():
        raise TegInputError("La durée doit être un nombre entier de mois")
    if duration_value <= 0:
        raise TegInputError("La durée doit être strictement positive")

    amount = _decimal(requested_amount_fcfa, "Le montant demandé")
    if amount <= 0:
        raise TegInputError("Le montant demandé doit être strictement positif")

    rate = _decimal(nominal_rate_percent, "Le taux nominal")
    if rate < 0:
        raise TegInputError("Le taux nominal ne peut pas être négatif")

    # Les frais sont facultatifs (0 par défaut) mais, s'ils sont fournis, ils
    # doivent être des montants positifs ou nuls.
    for label, value in (
        ("frais de dossier", fees_fcfa),
        ("assurance", insurance_fcfa),
        ("commissions", commission_fcfa),
        ("autres frais", other_fees_fcfa),
    ):
        if _decimal(value, f"Les {label}", default="0") < 0:
            raise TegInputError(f"Les {label} ne peuvent pas être négatifs")


def build_schedule(requested_amount_fcfa, duration_months: int, nominal_rate_percent,
                   insurance_fcfa=0) -> Schedule:
    """Échéancier à mensualité constante, en FCFA entiers.

    La dernière échéance porte l'écart d'arrondi : la somme des échéances reste
    égale au total théorique arrondi, au FCFA près. Les entrées sont validées
    même lorsque l'appelant n'est pas ``compute_teg``.
    """
    _validate(requested_amount_fcfa, duration_months, nominal_rate_percent,
              0, insurance_fcfa, 0, 0)
    capital = _fcfa(requested_amount_fcfa)
    duration = int(duration_months)
    if duration <= 0:
        raise TegInputError("La durée doit être strictement positive")

    with localcontext() as ctx:
        ctx.prec = _PRECISION
        rate = Decimal(str(nominal_rate_percent)) / Decimal(100) / Decimal(12)
        if rate == 0:
            exact = Decimal(capital) / Decimal(duration)
        else:
            factor = (Decimal(1) + rate) ** duration
            exact = capital * rate * factor / (factor - Decimal(1))
        total_exact = exact * duration

    mensualite = _fcfa(exact)
    derniere = _fcfa(total_exact) - mensualite * (duration - 1)
    capital_interest = [mensualite] * (duration - 1) + [derniere]

    prime_totale = _fcfa(insurance_fcfa or 0)
    if prime_totale:
        prime = _fcfa(Decimal(prime_totale) / Decimal(duration))
        insurance = [prime] * (duration - 1) + [prime_totale - prime * (duration - 1)]
    else:
        insurance = [0] * duration

    flows = [ci + ins for ci, ins in zip(capital_interest, insurance)]
    return Schedule(
        capital_fcfa=capital,
        duration_months=duration,
        installments=tuple(flows),
        capital_interest=tuple(capital_interest),
        insurance=tuple(insurance),
    )


def _npv(monthly_rate: Decimal, flows, net_proceeds: Decimal) -> Decimal:
    total = Decimal(0)
    factor = Decimal(1)
    for flow in flows:
        factor *= (Decimal(1) + monthly_rate)
        total += Decimal(flow) / factor
    return total - net_proceeds


def compute_teg(
    requested_amount_fcfa,
    duration_months: int,
    nominal_rate_percent,
    fees_fcfa=0,
    insurance_fcfa=0,
    commission_fcfa=0,
    other_fees_fcfa=0,
) -> TegResult:
    """TEG annuel actuariel, résolu par dichotomie sur le taux mensuel."""
    _validate(requested_amount_fcfa, duration_months, nominal_rate_percent,
              fees_fcfa, insurance_fcfa, commission_fcfa, other_fees_fcfa)

    schedule = build_schedule(requested_amount_fcfa, int(duration_months),
                              nominal_rate_percent, insurance_fcfa)

    frais_origine = sum(_fcfa(v or 0) for v in (fees_fcfa, commission_fcfa, other_fees_fcfa))
    net_proceeds = schedule.capital_fcfa - frais_origine
    if net_proceeds <= 0:
        raise TegInputError(
            "Les frais payés à l'origine absorbent la totalité du montant prêté : "
            "le TEG n'a pas de sens économique, le dossier ne peut pas être instruit."
        )

    with localcontext() as ctx:
        ctx.prec = _PRECISION
        net = Decimal(net_proceeds)

        if _npv(Decimal(0), schedule.installments, net) <= 0:
            # Aucun coût : le taux effectif est nul (l'écart d'arrondi de la
            # dernière échéance peut rendre la valeur actualisée très légèrement
            # négative, ce n'est pas un coût pour l'emprunteur).
            return TegResult(
                teg_percent=Decimal("0.00"),
                monthly_rate_percent=Decimal("0.00"),
                net_proceeds_fcfa=net_proceeds,
                schedule=schedule,
            )

        if _npv(Decimal(1), schedule.installments, net) > 0:
            # Au-delà de 100 % par mois, le taux n'a plus de sens : refus.
            raise TegInputError(
                "Le coût du crédit est trop élevé pour calculer un TEG exploitable."
            )

        low, high = Decimal(0), Decimal(1)
        for _ in range(300):
            middle = (low + high) / 2
            if _npv(middle, schedule.installments, net) > 0:
                low = middle
            else:
                high = middle
            if high - low < Decimal("1e-16"):
                break
        monthly_rate = (low + high) / 2
        teg = ((Decimal(1) + monthly_rate) ** 12 - 1) * 100

    return TegResult(
        teg_percent=teg.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
        monthly_rate_percent=(monthly_rate * 100).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
        net_proceeds_fcfa=net_proceeds,
        schedule=schedule,
    )
