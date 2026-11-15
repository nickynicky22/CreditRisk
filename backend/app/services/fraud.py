"""
Fraud Engine (Partie 20, Partie 36) — moteur de règles séparé du Credit Score,
comme l'exige la séparation des moteurs (Partie 36).
"""
from dataclasses import dataclass
from datetime import date
from sqlalchemy.orm import Session

from app.models import Customer, CustomerIdentification, FraudAlert


@dataclass
class FraudCheckResult:
    alerts_created: list[dict]
    fraud_score_impact: float
    has_critical_alert: bool


def run_fraud_checks(db: Session, customer: Customer, loan_application_id=None) -> FraudCheckResult:
    alerts = []

    # 1. Documents d'identité expirés
    docs = db.query(CustomerIdentification).filter(CustomerIdentification.customer_id == customer.id).all()
    if not docs:
        alerts.append(("identite_incoherente", "elevee", "Aucun document d'identité renseigné"))
    for doc in docs:
        if doc.expiry_date and doc.expiry_date < date.today():
            alerts.append(("document_expire", "moyenne", f"Document {doc.document_type} expiré depuis le {doc.expiry_date}"))
        if doc.has_document_inconsistency:
            alerts.append(("document_incoherent", "elevee", f"Incohérence détectée sur le document {doc.document_type}"))
        if doc.duplicate_identity_detected:
            alerts.append(("identite_dupliquee", "critique", "Identité déjà détectée sur un autre dossier"))

    # 2. Identité dupliquée entre clients (même numéro de document chez un autre customer_id)
    for doc in docs:
        dup = db.query(CustomerIdentification).filter(
            CustomerIdentification.document_number == doc.document_number,
            CustomerIdentification.customer_id != customer.id,
        ).first()
        if dup:
            alerts.append(("identite_dupliquee", "critique", f"Numéro de document {doc.document_number} déjà utilisé par un autre client"))

    # 3. Téléphone utilisé sur plusieurs profils clients
    if customer.phone_primary:
        dup_phone = db.query(Customer).filter(
            Customer.phone_primary == customer.phone_primary, Customer.id != customer.id
        ).first()
        if dup_phone:
            alerts.append(("telephone_multi_profils", "moyenne", f"Numéro de téléphone déjà associé à un autre client"))

    created = []
    for alert_type, severity, description in alerts:
        row = FraudAlert(
            customer_id=customer.id, loan_application_id=loan_application_id,
            alert_type=alert_type, severity=severity, description=description,
        )
        db.add(row)
        created.append({"alert_type": alert_type, "severity": severity, "description": description})

    severity_weight = {"faible": 5, "moyenne": 15, "elevee": 30, "critique": 60}
    fraud_score_impact = sum(severity_weight.get(a["severity"], 0) for a in created)
    has_critical = any(a["severity"] == "critique" for a in created)

    return FraudCheckResult(alerts_created=created, fraud_score_impact=fraud_score_impact, has_critical_alert=has_critical)
