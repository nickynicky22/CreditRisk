"""LOT 2E — export complet du dossier d'une personne.

L'export est en lecture seule. Il ne contient aucun secret d'authentification et
aucun chemin de stockage interne. Les pièces jointes sont décrites par leurs
métadonnées, jamais par leur contenu binaire.
"""
from datetime import date, datetime, timezone
from decimal import Decimal
from uuid import UUID

from app.models import (
    BusinessFinancials,
    BusinessStakeholder,
    CompanyCommitment,
    CompanyTopClient,
    CreditDecision,
    CustomerAddress,
    CustomerAsset,
    CustomerEmployment,
    CustomerExpenses,
    CustomerHousehold,
    CustomerIdentification,
    CustomerIncome,
    CustomerLiability,
    DocumentAttachment,
    LoanApplication,
)


def _value(value):
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def _serialize(row, exclude=()) -> dict:
    return {
        column.name: _value(getattr(row, column.name))
        for column in row.__table__.columns
        if column.name not in exclude
    }


def _rows(query) -> list[dict]:
    return [_serialize(row) for row in query.all()]


def build_customer_export(db, customer) -> dict:
    """Retourne toutes les données rattachées à une personne, en JSON."""
    payload = {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "customer": _serialize(customer),
        "addresses": _rows(db.query(CustomerAddress).filter(CustomerAddress.customer_id == customer.id)),
        "identification": _rows(
            db.query(CustomerIdentification).filter(CustomerIdentification.customer_id == customer.id)
        ),
        "household": _rows(
            db.query(CustomerHousehold).filter(CustomerHousehold.customer_id == customer.id)
        ),
        "employment": _rows(
            db.query(CustomerEmployment).filter(CustomerEmployment.customer_id == customer.id)
        ),
        "income": _rows(db.query(CustomerIncome).filter(CustomerIncome.customer_id == customer.id)),
        "expenses": _rows(
            db.query(CustomerExpenses).filter(CustomerExpenses.customer_id == customer.id)
        ),
        "liabilities": _rows(
            db.query(CustomerLiability).filter(CustomerLiability.customer_id == customer.id)
        ),
        "assets": _rows(db.query(CustomerAsset).filter(CustomerAsset.customer_id == customer.id)),
        "applications": _rows(
            db.query(LoanApplication)
            .filter(LoanApplication.customer_id == customer.id)
            .order_by(LoanApplication.submitted_at.desc())
        ),
        "decisions": _rows(
            db.query(CreditDecision)
            .filter(CreditDecision.customer_id == customer.id)
            .order_by(CreditDecision.decided_at.desc())
        ),
        "documents": [
            _serialize(row, exclude=("file_path",))
            for row in db.query(DocumentAttachment)
            .filter(DocumentAttachment.customer_id == customer.id)
            .order_by(DocumentAttachment.uploaded_at.desc())
            .all()
        ],
    }

    if customer.client_type == "personne_morale":
        payload["stakeholders"] = _rows(
            db.query(BusinessStakeholder).filter(BusinessStakeholder.customer_id == customer.id)
        )
        payload["financials"] = _rows(
            db.query(BusinessFinancials)
            .filter(BusinessFinancials.customer_id == customer.id)
            .order_by(BusinessFinancials.fiscal_year.desc())
        )
        payload["top_clients"] = _rows(
            db.query(CompanyTopClient).filter(CompanyTopClient.customer_id == customer.id)
        )
        payload["commitments"] = _rows(
            db.query(CompanyCommitment).filter(CompanyCommitment.customer_id == customer.id)
        )

    return payload
