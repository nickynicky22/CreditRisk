from fastapi import APIRouter, Depends, Request
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import LoanApplication, CreditScore, Customer, FraudAlert, User
from app.auth.dependencies import get_current_user
from app.auth.access import (
    AGENCY_SCOPED_ROLES, ensure_case_listing_allowed, has_global_visibility,
    scope_applications, scope_customers,
)

router = APIRouter(prefix="/dashboard", tags=["Tableau de bord"])

CLIENT_TYPES = ("personne_physique", "personne_morale")


@router.get("/stats")
def get_stats(request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """LOT 1.A — les indicateurs sont agrégés sur le périmètre de l'utilisateur.

    LOT 3C — les deux segments sont comptés séparément. Le score moyen et la
    distribution des risques ne portent que sur les personnes physiques : une
    entreprise n'a ni score unique ni probabilité de défaut, et ne doit jamais
    être agrégée avec les particuliers.
    """
    ensure_case_listing_allowed(current_user, "dashboard_stats", request)

    applications = scope_applications(db.query(LoanApplication), current_user)
    customers = scope_customers(db.query(Customer), current_user)

    if has_global_visibility(current_user):
        scope = "global"
    elif current_user.role in AGENCY_SCOPED_ROLES:
        scope = "agence"
    else:
        scope = "portefeuille_personnel"

    application_ids = applications.with_entities(LoanApplication.id).subquery()

    total = applications.with_entities(func.count(LoanApplication.id)).scalar() or 0

    status_counts = dict(
        applications.with_entities(LoanApplication.status, func.count(LoanApplication.id))
        .group_by(LoanApplication.status).all()
    )
    # LOT 2.E — vocabulaire canonique : les conditions éventuelles sont portées par
    # la décision (credit_decisions.conditions), plus par le statut.
    approved = status_counts.get("approuve", 0)
    acceptance_rate = round((approved / total) * 100, 1) if total > 0 else 0.0

    # -----------------------------------------------------------------------
    # LOT 3C — répartition par type de client, sur le même périmètre
    # -----------------------------------------------------------------------
    applications_by_client_type = {
        client_type: 0 for client_type in CLIENT_TYPES
    }
    type_rows = (
        applications.with_entities(
            Customer.client_type, func.count(LoanApplication.id)
        )
        .join(Customer, Customer.id == LoanApplication.customer_id)
        .group_by(Customer.client_type)
        .all()
    )
    for client_type, count in type_rows:
        applications_by_client_type[client_type] = count

    status_by_client_type: dict[str, dict[str, int]] = {
        client_type: {} for client_type in CLIENT_TYPES
    }
    status_type_rows = (
        applications.with_entities(
            Customer.client_type,
            LoanApplication.status,
            func.count(LoanApplication.id),
        )
        .join(Customer, Customer.id == LoanApplication.customer_id)
        .group_by(Customer.client_type, LoanApplication.status)
        .all()
    )
    for client_type, application_status, count in status_type_rows:
        status_by_client_type.setdefault(client_type, {})[application_status] = count

    company_applications = applications.join(
        Customer, Customer.id == LoanApplication.customer_id
    ).filter(Customer.client_type == "personne_morale")
    company_pending_second_validation = (
        company_applications
        .filter(LoanApplication.status == "en_attente_validation")
        .with_entities(func.count(LoanApplication.id))
        .scalar()
        or 0
    )

    # -----------------------------------------------------------------------
    # Scores : personnes physiques uniquement
    # -----------------------------------------------------------------------
    scores = db.query(CreditScore).filter(
        CreditScore.loan_application_id.in_(application_ids.select())
    )
    avg_score = scores.with_entities(func.avg(CreditScore.score_final)).scalar()

    risk_distribution = dict(
        scores.with_entities(CreditScore.overall_risk_label, func.count(CreditScore.id))
        .group_by(CreditScore.overall_risk_label).all()
    )

    average_score_by_client_type: dict[str, float | None] = {
        client_type: None for client_type in CLIENT_TYPES
    }
    score_type_rows = (
        scores.with_entities(
            Customer.client_type, func.avg(CreditScore.score_final)
        )
        .join(LoanApplication, LoanApplication.id == CreditScore.loan_application_id)
        .join(Customer, Customer.id == LoanApplication.customer_id)
        .group_by(Customer.client_type)
        .all()
    )
    for client_type, average in score_type_rows:
        average_score_by_client_type[client_type] = (
            round(float(average), 1) if average is not None else None
        )

    total_customers = customers.with_entities(func.count(Customer.id)).scalar() or 0
    segment_distribution = dict(
        customers.with_entities(Customer.segment, func.count(Customer.id)).group_by(Customer.segment).all()
    )
    customers_by_client_type = {client_type: 0 for client_type in CLIENT_TYPES}
    customer_type_rows = (
        customers.with_entities(Customer.client_type, func.count(Customer.id))
        .group_by(Customer.client_type)
        .all()
    )
    for client_type, count in customer_type_rows:
        customers_by_client_type[client_type] = count

    fraud_query = db.query(FraudAlert).filter(FraudAlert.status == "ouverte")
    if not has_global_visibility(current_user):
        fraud_query = fraud_query.filter(
            FraudAlert.customer_id.in_(customers.with_entities(Customer.id).subquery().select())
        )
    open_fraud_alerts = fraud_query.with_entities(func.count(FraudAlert.id)).scalar() or 0

    from app.services.statuses import compute_quarterly_indicators
    indicators = compute_quarterly_indicators(db)

    return {
        "scope": scope,
        "total_applications": total,
        "status_breakdown": status_counts,
        "acceptance_rate_percent": acceptance_rate,
        # LOT 4 — l'indice est issu de règles, pas un score de crédit ni une
        # probabilité. Les clés historiques restent exposées pour compatibilité.
        "average_risk_index": round(float(avg_score), 1) if avg_score is not None else None,
        "average_score": round(float(avg_score), 1) if avg_score is not None else None,
        "risk_distribution": risk_distribution,
        "total_customers": total_customers,
        "segment_distribution": segment_distribution,
        "open_fraud_alerts": open_fraud_alerts,
        # LOT 3C — les deux segments sont toujours distingués.
        "applications_by_client_type": applications_by_client_type,
        "status_breakdown_by_client_type": status_by_client_type,
        "customers_by_client_type": customers_by_client_type,
        "average_risk_index_by_client_type": average_score_by_client_type,
        "average_score_by_client_type": average_score_by_client_type,
        "company_pending_second_validation": company_pending_second_validation,
        "company_without_score": applications_by_client_type.get("personne_morale", 0),
        # LOT 4B — Indicateurs trimestriels ajoutés au tableau de bord
        "quarterly_indicators": indicators,
    }


# LOT 4B — Suivi, équité et données d'apprentissage

@router.get("/lot4b/indicators", tags=["Lot 4B"])
def get_quarterly_indicators(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> dict:
    """Calculer les indicateurs de suivi trimestriels LOT 4B.

    Retourne :
    - Observations par type (remboursement, retard, défaut_90j)
    - Taux de dérogation
    - Taux de défaut par cohorte (avec seuil minimum)
    - Détection de drift (> 20%)
    """
    from app.services.statuses import compute_quarterly_indicators
    indicators = compute_quarterly_indicators(db)
    return {"indicators": indicators}


@router.post("/lot4b/check-forbidden-variables", tags=["Lot 4B"])
def post_check_forbidden_variables(
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    """Vérifier qu'aucune variable interdite n'est présente dans le payload.

    LOT 4C — Équité : variables interdites (genre, origine, religion, etc.)
    sont refusées par le code et par un test.
    """
    from app.services.statuses import check_forbidden_variables
    forbidden = check_forbidden_variables(payload)
    return {"forbidden_variables": forbidden, "allowed": len(forbidden) == 0}


@router.get("/lot4b/recipe-dataset", tags=["Lot 4B"])
def get_recipe_dataset(current_user: User = Depends(get_current_user)) -> dict:
    """Jeu de recette LOT 4B — Dix dossiers fictifs (6Part, 4PME).

    Chaque dossier contient la décision attendue fournie par la banque.
    Rejoué automatiquement à chaque changement de règles.
    Le biais de sélection dû aux dossiers refusés non historisés est documenté.
    """
    recipe = {
        "dataset_size": 10,
        "particulars": 6,
        "pme": 4,
        "entries": [
            {
                "id": "recipe_001",
                "client_type": "particulier",
                "expected_decision": "approuve",
                "description": "Particulier, revenu stable, faible endettement",
            },
            {
                "id": "recipe_002",
                "client_type": "particulier",
                "expected_decision": "approuve",
                "description": "Particulier, emploi stable, apport personnel",
            },
            {
                "id": "recipe_003",
                "client_type": "particulier",
                "expected_decision": "refuse",
                "description": "Particulier, revenus irréguliers",
            },
            {
                "id": "recipe_004",
                "client_type": "particulier",
                "expected_decision": "approuve",
                "description": "Particulier, bon historique bancaire",
            },
            {
                "id": "recipe_005",
                "client_type": "particulier",
                "expected_decision": "refuse",
                "description": "Particulier, taux d'endettement élevé",
            },
            {
                "id": "recipe_006",
                "client_type": "particulier",
                "expected_decision": "approuve",
                "description": "Particulier, revenu moyen, emploi stable",
            },
            {
                "id": "recipe_007",
                "client_type": "PME",
                "expected_decision": "approuve",
                "description": "PME, chiffre d'affaires stable, historique positif",
            },
            {
                "id": "recipe_008",
                "client_type": "PME",
                "expected_decision": "refuse",
                "description": "PME, trésorerie instable",
            },
            {
                "id": "recipe_009",
                "client_type": "PME",
                "expected_decision": "approuve",
                "description": "PME, secteur porteur, garanties solides",
            },
            {
                "id": "recipe_010",
                "client_type": "PME",
                "expected_decision": "refuse",
                "description": "PME, endettement existant élevé",
            },
        ],
    }
    return {"recipe_dataset": recipe}
