"""LOT 3A — complétude d'une fiche entreprise.

Règle centrale : une valeur absente est signalée, jamais remplacée. Ce module ne
calcule aucun ratio et n'écrit aucune valeur financière ; il ne fait que constater
ce qui est présent ou manquant.
"""
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models import (
    BusinessFinancials, BusinessStakeholder, CompanyTopClient, Customer,
    CustomerAddress, DocumentAttachment,
)
from app.models.collateral import REQUIRED_FINANCIAL_FIELDS

MIN_FINANCIAL_YEARS = 3

FINANCIAL_LABELS: dict[str, str] = {
    "revenue_fcfa": "chiffre d'affaires",
    "ebitda_fcfa": "excédent brut d'exploitation",
    "ebit_fcfa": "résultat d'exploitation",
    "depreciation_amortization_fcfa": "dotations aux amortissements",
    "financial_charges_fcfa": "charges financières",
    "net_income_fcfa": "résultat net",
    "equity_fcfa": "fonds propres",
    "total_assets_fcfa": "total du bilan",
    "financial_debt_fcfa": "dettes financières",
    "cash_fcfa": "trésorerie",
    "inventory_fcfa": "stocks",
    "accounts_receivable_fcfa": "créances clients",
    "supplier_debt_fcfa": "dettes fournisseurs",
    "certification_status": "statut de certification",
    "data_source": "source des états financiers",
}

COMPANY_FIELD_LABELS: dict[str, str] = {
    "company_name": "raison sociale",
    "legal_form": "forme juridique",
    "rccm_number": "numéro RCCM",
    "tax_id_dgi": "NIF",
    "incorporation_date": "date de création",
    "business_sector": "secteur d'activité",
    "employee_count": "effectif",
}


def financial_missing_fields(financial: BusinessFinancials) -> list[str]:
    """Champs manquants d'un exercice, dans l'ordre du référentiel."""
    missing = [
        field for field in REQUIRED_FINANCIAL_FIELDS
        if getattr(financial, field, None) is None
    ]
    if not getattr(financial, "certification_status", None):
        missing.append("certification_status")
    if not getattr(financial, "data_source", None):
        missing.append("data_source")
    return missing


def latest_financials(db: Session, customer_id, limit: int = MIN_FINANCIAL_YEARS) -> list[BusinessFinancials]:
    """Les exercices les plus récents : ce sont eux qui fondent la complétude."""
    return (
        db.query(BusinessFinancials)
        .filter(BusinessFinancials.customer_id == customer_id)
        .order_by(BusinessFinancials.fiscal_year.desc())
        .limit(limit)
        .all()
    )


def check_company_financials(db: Session, customer_id) -> tuple[bool, str]:
    """Un dossier entreprise est complet s'il a 3 exercices récents complets."""
    rows = (
        db.query(BusinessFinancials)
        .filter(BusinessFinancials.customer_id == customer_id)
        .order_by(BusinessFinancials.fiscal_year.desc())
        .all()
    )
    if len(rows) < MIN_FINANCIAL_YEARS:
        return False, (
            f"Moins de {MIN_FINANCIAL_YEARS} exercices financiers saisis "
            f"({len(rows)}/{MIN_FINANCIAL_YEARS} requis)"
        )

    for financial in rows[:MIN_FINANCIAL_YEARS]:
        missing = financial_missing_fields(financial)
        if missing:
            labels = ", ".join(FINANCIAL_LABELS.get(field, field) for field in missing)
            return False, f"Exercice {financial.fiscal_year} incomplet : {labels} manquant(s)"
    return True, f"{MIN_FINANCIAL_YEARS} exercices SYSCOHADA complets"


def company_completeness(db: Session, customer: Customer) -> dict:
    """État structuré de la fiche entreprise, pour l'API et l'interface."""
    if customer.client_type != "personne_morale":
        return {
            "customer_id": str(customer.id),
            "client_type": customer.client_type,
            "status": "non_applicable",
            "missing": [],
            "financials": {"required_years": MIN_FINANCIAL_YEARS, "latest_years": []},
            "stakeholders": {"total": 0, "legal_representatives": 0, "beneficial_owners": 0, "ownership_total": "0"},
            "documents": {"total": 0, "verified": 0, "rejected": 0, "expired": 0},
            "top_clients": {"total": 0},
        }

    missing: list[dict] = []

    for field, label in COMPANY_FIELD_LABELS.items():
        if getattr(customer, field, None) in (None, ""):
            missing.append({
                "code": field,
                "label": label,
                "section": "identite",
                "severity": "bloquant",
            })

    has_headquarters = (
        db.query(CustomerAddress)
        .filter(
            CustomerAddress.customer_id == customer.id,
            CustomerAddress.address_type == "siege_social",
        )
        .first()
    )
    if not has_headquarters:
        missing.append({
            "code": "siege_social",
            "label": "adresse du siège social",
            "section": "identite",
            "severity": "bloquant",
        })

    stakeholders = (
        db.query(BusinessStakeholder)
        .filter(BusinessStakeholder.customer_id == customer.id)
        .all()
    )
    legal_representatives = [s for s in stakeholders if s.is_legal_representative]
    beneficial_owners = [s for s in stakeholders if s.is_beneficial_owner]
    if not legal_representatives:
        missing.append({
            "code": "legal_representative",
            "label": "représentant légal",
            "section": "dirigeants",
            "severity": "bloquant",
        })

    for owner in beneficial_owners:
        if owner.ownership_percent is None:
            missing.append({
                "code": f"stakeholder.{owner.id}.ownership",
                "label": f"part détenue par {owner.full_name}",
                "section": "dirigeants",
                "severity": "avertissement",
            })

    ownership_values = [s.ownership_percent for s in stakeholders if s.ownership_percent is not None]
    ownership_total = sum(ownership_values, Decimal("0"))
    if ownership_total > Decimal("100"):
        missing.append({
            "code": "ownership_total",
            "label": f"somme des parts détenues ({ownership_total} %) supérieure à 100 %",
            "section": "dirigeants",
            "severity": "bloquant",
        })

    financials = (
        db.query(BusinessFinancials)
        .filter(BusinessFinancials.customer_id == customer.id)
        .order_by(BusinessFinancials.fiscal_year.desc())
        .all()
    )
    if len(financials) < MIN_FINANCIAL_YEARS:
        missing.append({
            "code": "financials_years",
            "label": f"au moins {MIN_FINANCIAL_YEARS} exercices financiers",
            "section": "etats_financiers",
            "severity": "bloquant",
        })
    for financial in financials[:MIN_FINANCIAL_YEARS]:
        for field in financial_missing_fields(financial):
            missing.append({
                "code": f"financials.{financial.fiscal_year}.{field}",
                "label": f"exercice {financial.fiscal_year} : {FINANCIAL_LABELS.get(field, field)}",
                "section": "etats_financiers",
                "severity": "bloquant",
            })

    documents = (
        db.query(DocumentAttachment)
        .filter(DocumentAttachment.customer_id == customer.id)
        .all()
    )
    rejected = [d for d in documents if d.status == "rejete"]
    expired = [d for d in documents if d.is_expired or d.status == "expire"]
    for document in rejected:
        missing.append({
            "code": f"document.{document.id}.rejete",
            "label": f"justificatif rejeté : {document.document_type}",
            "section": "justificatifs",
            "severity": "avertissement",
        })
    for document in expired:
        missing.append({
            "code": f"document.{document.id}.expire",
            "label": f"justificatif expiré : {document.document_type}",
            "section": "justificatifs",
            "severity": "avertissement",
        })

    top_clients = (
        db.query(CompanyTopClient)
        .filter(CompanyTopClient.customer_id == customer.id)
        .all()
    )

    status = "incomplet" if any(item["severity"] == "bloquant" for item in missing) else "complet"

    return {
        "customer_id": str(customer.id),
        "client_type": customer.client_type,
        "status": status,
        "missing": missing,
        "financials": {
            "required_years": MIN_FINANCIAL_YEARS,
            "latest_years": [
                {
                    "fiscal_year": financial.fiscal_year,
                    "is_complete": bool(financial.is_complete),
                    "missing_fields": financial_missing_fields(financial),
                }
                for financial in financials[:MIN_FINANCIAL_YEARS]
            ],
        },
        "stakeholders": {
            "total": len(stakeholders),
            "legal_representatives": len(legal_representatives),
            "beneficial_owners": len(beneficial_owners),
            "ownership_total": str(ownership_total),
        },
        "documents": {
            "total": len(documents),
            "verified": len([d for d in documents if d.status == "verifie"]),
            "rejected": len(rejected),
            "expired": len(expired),
        },
        "top_clients": {"total": len(top_clients)},
    }
