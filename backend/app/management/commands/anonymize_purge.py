# LOT 2D / LOT 4B — Tâche planifiée de purge d'anonymisation
"""Commande de gestion : python -m app.management.commands.anonymize_purge

Effectue une purge périodique des dossiers dont la période de conservation
est écoulée conformément à LOT 2D -- Données personnelles.

Règles de rétention :
- Dossier accordé (approuve) : durée du prêt + 10 ans
- Dossier refusé (refuse) : 5 ans
- Autres statuts : 3 ans par défaut

Dans un environnement de production, cette commande serait exécutée
via cron tous les jours ou via Celery Beat.
"""

from datetime import datetime, timedelta

from sqlalchemy import func

from app.database import SessionLocal, Base, engine
from app.models import LoanApplication, CreditDecision, Customer
from app.services.statuses import calculate_retention_period, should_anonymize


def run_anonymization_purge() -> dict:
    """Exécuter la purge d'anonymisation planifiée."""
    
    db = SessionLocal()
    
    try:
        # Récupérer toutes les décisions de crédit avec leur date de décision
        decisions = (
            db.query(CreditDecision)
            .filter(CreditDecision.decided_at.isnot(None))
            .all()
        )
        
        purged_count = 0
        anonymized_count = 0
        
        for decision in decisions:
            application = decision.loan_application
            customer = decision.customer
            
            # Vérifier si le dossier doit être anonymisé
            if should_anonymize(db, application):
                # Marquer comme anonymisé
                application.is_anonymized = True
                application.anonymization_date = datetime.utcnow()
                
                # Anonymiser les données personnelles du client
                if customer:
                    # Pseudonymiser ou supprimer les données sensibles
                    customer.first_name = None
                    customer.last_name = None
                    customer.email = None
                    customer.phone = None
                    customer.address = None
                    customer.birth_date = None
                    customer.nationality = None
                    customer.employment_status = None
                    customer.income = None
                    customer.social_security_number = None
                
                anonymized_count += 1
                
        # Commit tous les changements
        db.commit()
        
        # Compter le total purgé
        purged_count = db.query(LoanApplication).filter(
            LoanApplication.is_anonymized.is_(True)
        ).count()
        
        result = {
            "purged_applications": purged_count,
            "anonymized_in_this_run": anonymized_count,
            "timestamp": datetime.utcnow().isoformat(),
            "status": "success",
        }
        
        print(f"Purge anonymisation effectuée : {result}")
        return result
        
    except Exception as e:
        db.rollback()
        error_result = {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
        }
        print(f"Erreur during purge: {e}")
        return error_result
    finally:
        db.close()


if __name__ == "__main__":
    run_anonymization_purge()
