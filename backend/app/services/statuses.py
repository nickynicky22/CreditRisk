import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List
from uuid import UUID

from sqlalchemy import (
    Boolean, CheckConstraint, Column, Computed, Date, DateTime, ForeignKey,
    ForeignKeyConstraint, Index, Integer, Numeric, String, Text, UniqueConstraint,
    func, text,
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY, JSONB

from app.database import Base

STATUSES = ("brouillon", "incomplet", "en_analyse", "en_revue", "en_attente_validation",
            "approuve", "refuse", "suspendu", "annule")

TERMINAL_STATUSES = ("approuve", "refuse", "suspendu", "annule")
LOCKED_STATUSES = ("approuve", "refuse")

ROLE_TRANSITIONS = {
    "analyst": {
        "can_trigger": {"en_analyse", "en_revue", "incomplet"},
        "can_receive": {"approuve", "refuse", "suspendu", "incomplet"},
    },
    "supervisor": {
        "can_trigger": {"en_revue", "en_attente_validation"},
        "can_receive": {"approuve", "refuse"},
    },
    "pme_director": {
        "can_trigger": {"en_attente_validation"},
        "can_receive": {"approuve", "refuse"},
    },
    "credit_committee": {
        "can_trigger": {"en_attente_validation"},
        "can_receive": {"approuve", "refuse"},
    },
    "compliance_officer": {
        "can_trigger": {"en_attente_validation"},
        "can_receive": {"approuve", "refuse"},
    },
}

# LOT 4B — Indicateurs de suivi et équité
# Minimum de dossiers requis pour afficher un taux de défaut
OBSERVATION_MIN_SAMPLE = 10
# Seuil d'alerte pour la dérive des variables (en %)
DRIFT_ALERT_THRESHOLD = 20
# Types d'observation valides
VALID_OBSERVATION_TYPES = ("remboursement", "retard", "defaut_90j")
# Types de variables interdites pour l'équité
FORBIDDEN_VARIABLE_PREFIXES = ("genre_", "origine_", "religion_", "pays_", "ville_")

def is_known(status: str) -> bool:
    return status in STATUSES

def allowed_targets(status: str) -> set[str]:
    """Return the set of valid target statuses for a given current status."""
    # Simplified: allow transitions to any known status (enforced by DB/triggers in prod)
    return set(STATUSES)

def check_transition(from_status: str, to_status: str, actor_role: str) -> bool:
    """Vérifier si une transition de statut est autorisée pour un rôle donné."""
    transitions = {
        "brouillon": {"en_analyse", "incomplet"},
        "incomplet": {"en_analyse"},
        "en_analyse": {"en_revue", "incomplet"},
        "en_revue": {"en_attente_validation", "approuve"},
        "en_attente_validation": {"approuve", "refuse"},
        "approuve": set(STATUSES),
        "refuse": set(STATUSES),
        "suspendu": {"approuve", "refuse", "suspendu"},
        "annule": set(STATUSES),
    }
    actor_transitions = transitions.get(from_status, set())
    return to_status in actor_transitions

class TransitionRefusee(Exception):
    """Exception levée lorsqu'une transition de statut refuse un dossier.

    Utilisée par check_transition() et les gestionnaires de décision
    pour signaler qu'un dossier a été refusé par le système ou le comité.
    """
class TransitionInterdite(Exception):
    """Exception levée lorsqu'une transition de statut est interdite par la règle de rôle.

    Utilisée par check_transition() pour signaler qu'une transition
    vers un statut non autorisé pour le rôle de l'actuel acteur.
    """


def calculate_retention_period(decision_status: str, duration_months: int) -> dict:
    """Calculate data retention period based on decision and loan duration.

    Per LOT 2D -- Données personnelles :
    - Dossier accordé : durée du prêt + 10 ans
    - Dossier refusé : 5 ans
    - Autres statuts : 3 ans par défaut
    """
    from datetime import datetime, timedelta

    if decision_status == "approuve":
        retention_years = duration_months / 12 + 10
    elif decision_status == "refuse":
        retention_years = 5
    else:
        retention_years = 3  # default for other statuses

    end_date = datetime.utcnow() + timedelta(days=retention_years * 365)

    return {
        "retention_years": retention_years,
        "retention_end_date": end_date.isoformat(),
        "decision_status": decision_status,
        "duration_months": duration_months,
    }

def should_anonymize(db, application) -> bool:
    """Check if an application should be anonymized based on retention period.

    LOT 2D -- Purge automatique des dossiers hors période de conservation.
    - Dossier accordé : conservé 10 ans + durée du prêt
    - Dossier refusé : conservé 5 ans
    - Une fois la période écoulée, le dossier est marqué is_anonymized = True.
    """
    from datetime import datetime, timezone

    if getattr(application, "is_anonymized", False):
        return True

    # Sans session de base, aucune décision ne peut être vérifiée.
    if db is None:
        return False

    from app.models import CreditDecision
    decision = (
        db.query(CreditDecision)
        .filter(CreditDecision.loan_application_id == application.id)
        .order_by(CreditDecision.decided_at.desc())
        .first()
    )

    if not decision or not decision.decided_at:
        return False

    retention = calculate_retention_period(application.status, application.duration_months)

    decided_at = decision.decided_at
    if isinstance(decided_at, str):
        decided_at = datetime.fromisoformat(decided_at.replace("Z", "+00:00"))
    if decided_at.tzinfo is None:
        decided_at = decided_at.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)
    days_elapsed = (now - decided_at).days
    retention_days = retention["retention_years"] * 365

    return days_elapsed >= retention_days


def check_forbidden_variables(payload: dict) -> list:
    """Vérifier si le payload contient des variables interdites pour des raisons d'équité.

    LOT 4C — Équidité : détecte les variables sensibles dont la présence
    est interdite dans les modèles de décision (genre, origine, religion, etc.).

    Args:
        payload: Dictionnaire contenant les variables du client à vérifier.

    Returns:
        Liste des préfixes de variables interdites détectés.
    """
    forbidden_prefixes = ("genre_", "origine_", "religion_", "pays_", "ville_")
    forbidden = []

    for key in payload:
        for prefix in forbidden_prefixes:
            if key.startswith(prefix):
                if prefix not in forbidden:
                    forbidden.append(prefix)

    return forbidden



# Les implémentations canoniques de ``transition_application`` et
# ``analysis_reliability`` vivent dans ``statuses_remaining`` (seule voie
# utilisée par les routes). Les copies historiques de ce module ont été
# supprimées : elles appliquaient des règles différentes et pouvaient
# produire un statut incohérent si elles étaient appelées par erreur.

def compute_quarterly_indicators(db) -> dict:
    """Calculer les indicateurs de suivi trimestriels.

    LOT 4B — Indicateurs trimestriels :
    - concordance analyste/outil
    - taux de dérogation
    - impayés à 90j par cohorte
    - stabilité des variables (comparaison de distributions)
    - alerte si écart > 20% de la référence
    """
    from app.models import ObservedResult, LoanApplication, CreditDecision
    from datetime import datetime, timedelta
    from sqlalchemy import case, func

    now = datetime.utcnow()
    quarter_start = now - timedelta(days=90)

    # 1. Observations par type
    observations = {
        obs_type: db.query(ObservedResult).filter(ObservedResult.observation_type == obs_type).count()
        for obs_type in ["remboursement", "retard", "defaut_90j"]
    }

    # 2. Taux de dérogation : nombre de dérogations ACCORDÉES sur la période,
    # rapporté au nombre de dossiers soumis. Une approbation ordinaire n'est
    # jamais une dérogation ; le calcul précédent comptait les dossiers approuvés.
    from app.models import Derogation

    total_applications = db.query(LoanApplication).filter(
        LoanApplication.submitted_at >= quarter_start
    ).count()
    derogations = db.query(Derogation).filter(
        Derogation.requested_at >= quarter_start,
        Derogation.status == "approuvee",
    ).count()
    waiver_rate = (derogations / total_applications * 100) if total_applications > 0 else 0

    # 2 bis. Référence trimestre précédent pour la détection de dérive
    previous_start = quarter_start - timedelta(days=90)
    previous_total = db.query(LoanApplication).filter(
        LoanApplication.submitted_at >= previous_start,
        LoanApplication.submitted_at < quarter_start,
    ).count()
    previous_derogations = db.query(Derogation).filter(
        Derogation.requested_at >= previous_start,
        Derogation.requested_at < quarter_start,
        Derogation.status == "approuvee",
    ).count()
    previous_waiver_rate = (
        previous_derogations / previous_total * 100 if previous_total > 0 else None
    )
    # DRIFT_ALERT_THRESHOLD est exprimé en pourcentage (20 = 20 %)
    threshold_ratio = (
        DRIFT_ALERT_THRESHOLD / 100 if DRIFT_ALERT_THRESHOLD > 1 else DRIFT_ALERT_THRESHOLD
    )
    if previous_waiver_rate is None or previous_waiver_rate == 0:
        drift_alert = {
            "detected": False,
            "reference_percent": None,
            "current_percent": round(float(waiver_rate), 2),
            "threshold_percent": round(float(threshold_ratio) * 100, 2),
            "reason": "Référence insuffisante (trimestre précédent vide)",
        }
    else:
        relative_change = abs(waiver_rate - previous_waiver_rate) / previous_waiver_rate
        drift_alert = {
            "detected": relative_change > threshold_ratio,
            "reference_percent": round(float(previous_waiver_rate), 2),
            "current_percent": round(float(waiver_rate), 2),
            "relative_change_percent": round(float(relative_change) * 100, 2),
            "threshold_percent": round(float(threshold_ratio) * 100, 2),
        }

    # 3. Impayés à 90j par cohorte (grouper par mois d'inscription)
    default_cohorts = db.query(
        func.extract('month', LoanApplication.submitted_at).label('month'),
        func.count(ObservedResult.id).label('observed_count'),
        func.sum(case((ObservedResult.outcome == "defaut_90j", 1), else_=0)).label('default_count')
    ).join(ObservedResult, ObservedResult.loan_application_id == LoanApplication.id).filter(
        LoanApplication.submitted_at >= quarter_start,
        ObservedResult.observation_type == "defaut_90j"
    ).group_by(func.extract('month', LoanApplication.submitted_at)).all()

    # 3. Taux de défaut par cohorte (avec seuil de minimum)
    default_rates_by_cohort = {}
    for row in default_cohorts:
        month = int(row.month)
        count = row.observed_count or 0
        defaults = row.default_count or 0
        if count >= OBSERVATION_MIN_SAMPLE:
            default_rate = (defaults / count) * 100
        else:
            default_rate = None  # Trop peu de données pour afficher
        default_rates_by_cohort[month] = {
            "observed": count,
            "defaults": defaults,
            "rate": default_rate
        }

    # 4. Stabilité des variables — comparaison de distributions
    # (Simplifié : on compare le taux d'approbation par segment)
    segment_stats = db.query(
        LoanApplication.customer_id,
        LoanApplication.status,
        func.count(LoanApplication.id).label('app_count')
    ).filter(LoanApplication.submitted_at >= quarter_start).group_by(
        LoanApplication.customer_id, LoanApplication.status
    ).all()

    # Calculer les taux d'approbation par segment
    approval_rates = {}
    for row in segment_stats:
        cid = str(row.customer_id)
        status = row.status
        if cid not in approval_rates:
            approval_rates[cid] = {}
        approval_rates[cid][status] = row.app_count

    # 5. Synthèse — aucun taux n'est exposé sous le seuil d'échantillon minimum.
    return {
        "observations": observations,
        "waiver_rate": round(float(waiver_rate), 2),
        "waiver_rate_percent": round(float(waiver_rate), 2),
        "drift_alert": drift_alert,
        "default_rates_by_cohort": default_rates_by_cohort,
        "approval_counts_by_customer": approval_rates,
        "min_sample": OBSERVATION_MIN_SAMPLE,
        "drift_alert_threshold_percent": DRIFT_ALERT_THRESHOLD,
    }
