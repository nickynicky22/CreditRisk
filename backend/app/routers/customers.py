from datetime import datetime
import re
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.pagination import Page, apply_page, page_params, set_page_headers
from app.models import (
    Customer, CustomerAddress, CustomerIdentification, CustomerHousehold,
    CustomerEmployment, CustomerIncome, CustomerExpenses, CustomerLiability, CustomerAsset, User,
    BusinessStakeholder, BusinessFinancials, CompanyTopClient, CompanyCommitment, DocumentAttachment,
    LoanApplication,
)
from app.schemas.customer import (
    CustomerCreate, CustomerOut,
    BusinessStakeholderIn, BusinessStakeholderOut,
    BusinessFinancialsIn, BusinessFinancialsOut,
    CompanyTopClientIn, CompanyTopClientOut,
    CompanyCommitmentIn, CompanyCommitmentOut,
    DocumentAttachmentIn, DocumentAttachmentOut,
)
from app.auth.dependencies import get_current_user, require_write_role
from app.auth.access import (
    ensure_case_listing_allowed, ensure_customer_access, log_access_denied,
    scope_customers,
)
from app.config import csv_list, settings
from app.services.audit import write_audit_log
from app.services.business import company_completeness
from app.services.business_analysis import analyze_business
from app.services.customer_export import build_customer_export

router = APIRouter(prefix="/customers", tags=["Clients"])


def _request_id(request: Request | None) -> str | None:
    return getattr(request.state, "request_id", None) if request is not None else None


def _get_customer(db: Session, customer_id: str) -> Customer:
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")
    return customer


def _require_personne_morale(customer: Customer) -> None:
    if customer.client_type != "personne_morale":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Les données d'entreprise ne s'appliquent qu'aux personnes morales.",
        )


def _ownership_total(rows) -> Decimal:
    return sum((row.ownership_percent for row in rows if row.ownership_percent is not None), Decimal("0"))


def _document_values(document: DocumentAttachmentIn, user: User) -> dict:
    """Un document marqué vérifié porte toujours son auteur et son horodatage.

    Le statut est une déclaration : on ne l'accepte pas sans trace de contrôle.
    """
    values = document.model_dump()
    if values["status"] == "verifie":
        values["verified_by"] = user.id
        values["verified_at"] = datetime.utcnow()
    return values


def _generate_customer_number(db: Session) -> str:
    year = datetime.utcnow().year
    count = db.query(Customer).filter(Customer.customer_number.like(f"CR-{year}-%")).count()
    return f"CR-{year}-{count + 1:06d}"


def _identity_conflict(existing: Customer, criterion: str) -> HTTPException:
    """Conflit d'identité exploitable par l'interface : la fiche existante est désignée.

    Le corps est structuré (et non une simple chaîne) pour que le frontend puisse
    proposer « utiliser cette fiche » et rattacher la nouvelle demande, sans
    jamais modifier les données du client existant.
    """
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={
            "message": (
                f"Une fiche existe déjà pour ce client ({criterion}) : n° {existing.customer_number}. "
                f"Utilisez la fiche existante ou rattachez la nouvelle demande à celle-ci."
            ),
            "existing_customer_id": str(existing.id),
            "existing_customer_number": existing.customer_number,
            "criterion": criterion,
        },
    )


def _normalize_key(value: str | None) -> str:
    """Normalise un numéro de pièce / RCCM : majuscules, sans espace ni ponctuation."""
    return re.sub(r"[^A-Z0-9]", "", (value or "").upper())


def _find_duplicate(db: Session, payload: CustomerCreate) -> tuple[Customer, str] | None:
    """P0-5 / LOT 2.D — Recherche d'une fiche existante portant la même identité légale.

    Deux clés seulement sont considérées comme bloquantes, car elles sont
    contrôlées par un tiers (administration / greffe) :
      - couple (type de pièce, numéro normalisé) pour une personne physique ;
      - numéro RCCM ou NIF pour une personne morale.
    Les homonymies ne bloquent pas : elles relèvent d'un rapprochement manuel.
    """
    if payload.client_type == "personne_physique":
        for doc in payload.identification:
            key = _normalize_key(doc.document_number)
            if not key:
                continue
            match = (
                db.query(CustomerIdentification)
                .filter(
                    CustomerIdentification.document_type == doc.document_type,
                    CustomerIdentification.document_number_normalized == key,
                )
                .first()
            )
            if match:
                customer = db.query(Customer).filter(Customer.id == match.customer_id).first()
                if customer:
                    return customer, f"pièce d'identité {doc.document_type.upper()} n° {doc.document_number}"
        return None

    key_rccm = _normalize_key(payload.rccm_number)
    if key_rccm:
        match = (
            db.query(Customer)
            .filter(
                Customer.client_type == "personne_morale",
                Customer.rccm_number_normalized == key_rccm,
            )
            .first()
        )
        if match:
            return match, f"RCCM n° {payload.rccm_number}"

    key_nif = _normalize_key(payload.tax_id_dgi)
    if key_nif:
        match_nif = (
            db.query(Customer)
            .filter(
                Customer.client_type == "personne_morale",
                Customer.tax_id_dgi_normalized == key_nif,
            )
            .first()
        )
        if match_nif:
            return match_nif, f"NIF n° {payload.tax_id_dgi}"

    return None


def _check_payload_stakeholder_uniqueness(stakeholders: list[BusinessStakeholderIn]) -> None:
    seen: set[tuple[str, str]] = set()
    for stakeholder in stakeholders:
        key = _normalize_key(stakeholder.id_document_number)
        if not key:
            continue
        identity = (stakeholder.id_document_type, key)
        if identity in seen:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Le même représentant ou bénéficiaire effectif est saisi deux fois.",
            )
        seen.add(identity)


@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_write_role)])
def create_customer(payload: CustomerCreate, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    duplicate = _find_duplicate(db, payload)
    if duplicate:
        raise _identity_conflict(*duplicate)

    _check_payload_stakeholder_uniqueness(payload.stakeholders)

    for attempt in range(3):
        try:
            customer = Customer(
                customer_number=_generate_customer_number(db),
                client_type=payload.client_type,
                segment=payload.segment,
                first_name=payload.first_name,
                last_name=payload.last_name,
                date_of_birth=payload.date_of_birth,
                gender=payload.gender,
                nationality=payload.nationality,
                company_name=payload.company_name,
                rccm_number=payload.rccm_number,
                tax_id_dgi=payload.tax_id_dgi,
                incorporation_date=payload.incorporation_date,
                legal_form=payload.legal_form,
                business_sector=payload.business_sector,
                employee_count=payload.employee_count,
                company_seniority_months=payload.company_seniority_months,
                phone_primary=payload.phone_primary,
                phone_secondary=payload.phone_secondary,
                email=payload.email,
                branch=payload.branch,
                created_by=current_user.id,
                # LOT 1.A — l'agence de la fiche est figée à la création.
                agency=current_user.agency,
            )
            db.add(customer)
            db.flush()

            for addr in payload.addresses:
                db.add(CustomerAddress(customer_id=customer.id, **addr.model_dump()))
            for doc in payload.identification:
                db.add(CustomerIdentification(customer_id=customer.id, **doc.model_dump()))
            if payload.household:
                db.add(CustomerHousehold(customer_id=customer.id, **payload.household.model_dump()))
            if payload.employment:
                db.add(CustomerEmployment(customer_id=customer.id, **payload.employment.model_dump()))
            if payload.income:
                db.add(CustomerIncome(customer_id=customer.id, **payload.income.model_dump()))
            if payload.expenses:
                db.add(CustomerExpenses(customer_id=customer.id, **payload.expenses.model_dump()))
            for liab in payload.liabilities:
                db.add(CustomerLiability(customer_id=customer.id, **liab.model_dump()))
            for asset in payload.assets:
                db.add(CustomerAsset(customer_id=customer.id, **asset.model_dump()))

            # LOT 3A : Personnes morales. Le parcours des particuliers ne crée
            # aucune ligne d'entreprise, même si le client en envoie par erreur.
            if payload.client_type == "personne_morale":
                for st in payload.stakeholders:
                    db.add(BusinessStakeholder(customer_id=customer.id, **st.model_dump()))
                for fin in payload.financials:
                    db.add(BusinessFinancials(customer_id=customer.id, **fin.model_dump()))
                for tc in payload.top_clients:
                    db.add(CompanyTopClient(customer_id=customer.id, **tc.model_dump()))
                for com in payload.commitments:
                    db.add(CompanyCommitment(customer_id=customer.id, **com.model_dump()))
                for doc_att in payload.documents:
                    db.add(DocumentAttachment(
                        customer_id=customer.id,
                        uploaded_by=current_user.id,
                        **_document_values(doc_att, current_user),
                    ))

            write_audit_log(
                db, "customers", customer.id, "INSERT", current_user.id,
                new_values={
                    "customer_number": customer.customer_number,
                    "client_type": customer.client_type,
                    "agency": customer.agency,
                },
                request_id=_request_id(request),
            )

            db.commit()
            db.refresh(customer)
            return customer
        except IntegrityError:
            db.rollback()
            # Deux créations concurrentes de la même pièce : la contrainte d'unicité
            # a joué, on renvoie le conflit structuré plutôt que de réessayer.
            duplicate = _find_duplicate(db, payload)
            if duplicate:
                raise _identity_conflict(*duplicate)
            if attempt == 2:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Conflit d'intégrité : une donnée unique existe déjà pour ce client.",
                )
            continue

    raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Impossible de générer un numéro client unique")


@router.get("", response_model=list[CustomerOut])
def list_customers(
    request: Request,
    response: Response,
    q: str | None = Query(default=None),
    client_type: str | None = Query(default=None, pattern="^(personne_physique|personne_morale)$"),
    page: Page = Depends(page_params),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    ensure_case_listing_allowed(current_user, "customer_list", request)
    query = scope_customers(db.query(Customer), current_user)
    # LOT 3C — le filtre est explicite : particuliers et entreprises ne sont
    # jamais présentés dans un même ensemble non distingué.
    if client_type:
        query = query.filter(Customer.client_type == client_type)
    if q:
        like = f"%{q}%"
        query = query.filter(
            (Customer.first_name.ilike(like)) | (Customer.last_name.ilike(like)) |
            (Customer.company_name.ilike(like)) | (Customer.customer_number.ilike(like))
        )
    query = query.order_by(Customer.created_at.desc(), Customer.id.desc())
    rows, total = apply_page(query, page)
    set_page_headers(response, page, total)
    return rows


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    return customer


@router.get("/{customer_id}/export")
def export_customer_dossier(
    customer_id: str,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """LOT 2E — export complet pour une demande d'accès ou de rectification.

    L'export porte sur une seule personne, il est journalisé et ne recopie
    aucune pièce d'identité dans le journal d'audit.
    """
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    if current_user.role not in csv_list(settings.dsar_export_roles):
        log_access_denied(
            current_user, "customer_export", customer.id, "role_non_autorise", request
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Accès refusé : l'export d'un dossier est réservé aux rôles habilités.",
        )

    payload = build_customer_export(db, customer)
    write_audit_log(
        db, "customers", customer.id, "EXPORT_DOSSIER", current_user.id,
        new_values={
            "customer_id": str(customer.id),
            "sections": sorted(payload.keys()),
            "application_count": len(payload.get("applications", [])),
        },
        request_id=_request_id(request),
    )
    db.commit()
    response.headers["Content-Disposition"] = (
        f'attachment; filename="dossier-{customer.customer_number}.json"'
    )
    return payload


@router.get("/{customer_id}/business-completeness")
def get_business_completeness(customer_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """LOT 3A — état de complétude de la fiche entreprise, champ par champ.

    Aucune valeur n'est complétée : l'API dit ce qui manque, l'utilisateur saisit.
    """
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    return company_completeness(db, customer)


@router.get("/{customer_id}/business-analysis")
def get_business_analysis(
    customer_id: str,
    request: Request,
    loan_application_id: str | None = None,
    requested_amount_fcfa: Decimal | None = None,
    duration_months: int | None = None,
    proposed_rate_percent: Decimal | None = None,
    insurance_fcfa: Decimal | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """LOT 3B — ratios, règles, alertes, données manquantes et limites.

    Aucun score unique n'est produit. Sans nouvelle demande, l'analyse porte sur
    le seul service de la dette existant. Pour intégrer une nouvelle annuité,
    fournir un dossier de crédit (``loan_application_id``) ou le montant, la
    durée et le taux. Toute donnée absente rend le ratio non calculable.
    """
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    _require_personne_morale(customer)

    for label, value in (
        ("requested_amount_fcfa", requested_amount_fcfa),
        ("duration_months", duration_months),
        ("proposed_rate_percent", proposed_rate_percent),
        ("insurance_fcfa", insurance_fcfa),
    ):
        if value is not None and value < 0:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"{label} ne peut pas être négatif.",
            )

    application = None
    if loan_application_id:
        application = (
            db.query(LoanApplication)
            .filter(
                LoanApplication.id == loan_application_id,
                LoanApplication.customer_id == customer.id,
            )
            .first()
        )
        if not application:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Demande de crédit introuvable pour ce client.",
            )
    elif requested_amount_fcfa is not None:
        if duration_months is None or proposed_rate_percent is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=(
                    "duration_months et proposed_rate_percent sont requis avec "
                    "requested_amount_fcfa."
                ),
            )
    else:
        application = (
            db.query(LoanApplication)
            .filter(LoanApplication.customer_id == customer.id)
            .order_by(LoanApplication.submitted_at.desc())
            .first()
        )

    return analyze_business(
        db,
        customer,
        application=application,
        requested_amount_fcfa=requested_amount_fcfa,
        duration_months=duration_months,
        proposed_rate_percent=proposed_rate_percent,
        insurance_fcfa=insurance_fcfa,
    )


@router.get("/{customer_id}/stakeholders", response_model=list[BusinessStakeholderOut])
def list_customer_stakeholders(customer_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    return db.query(BusinessStakeholder).filter(BusinessStakeholder.customer_id == customer_id).all()


@router.post("/{customer_id}/stakeholders", response_model=BusinessStakeholderOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_write_role)])
def add_customer_stakeholder(customer_id: str, payload: BusinessStakeholderIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    _require_personne_morale(customer)

    existing = db.query(BusinessStakeholder).filter(BusinessStakeholder.customer_id == customer.id).all()
    if _ownership_total(existing) + (payload.ownership_percent or Decimal("0")) > Decimal("100"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La somme des parts détenues ne peut excéder 100 %.",
        )
    if not payload.is_legal_representative and not any(s.is_legal_representative for s in existing):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Ajoutez d'abord un représentant légal : l'entreprise ne peut exister sans lui.",
        )

    key = _normalize_key(payload.id_document_number)
    if key:
        duplicate = (
            db.query(BusinessStakeholder)
            .filter(
                BusinessStakeholder.customer_id == customer.id,
                BusinessStakeholder.id_document_type == payload.id_document_type,
                BusinessStakeholder.id_document_number_normalized == key,
            )
            .first()
        )
        if duplicate:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cette personne est déjà enregistrée sur la fiche.")

    stakeholder = BusinessStakeholder(customer_id=customer.id, **payload.model_dump())
    db.add(stakeholder)
    db.flush()
    write_audit_log(
        db, "business_stakeholders", stakeholder.id, "INSERT", current_user.id,
        new_values={"full_name": stakeholder.full_name, "role_title": stakeholder.role_title},
        request_id=_request_id(request),
    )
    db.commit()
    db.refresh(stakeholder)
    return stakeholder


@router.get("/{customer_id}/financials", response_model=list[BusinessFinancialsOut])
def list_customer_financials(customer_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    return (
        db.query(BusinessFinancials)
        .filter(BusinessFinancials.customer_id == customer_id)
        .order_by(BusinessFinancials.fiscal_year.desc())
        .all()
    )


@router.post("/{customer_id}/financials", response_model=BusinessFinancialsOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_write_role)])
def add_customer_financials(customer_id: str, payload: BusinessFinancialsIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    _require_personne_morale(customer)

    exists = (
        db.query(BusinessFinancials)
        .filter(
            BusinessFinancials.customer_id == customer.id,
            BusinessFinancials.fiscal_year == payload.fiscal_year,
        )
        .first()
    )
    if exists:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"L'exercice {payload.fiscal_year} est déjà renseigné pour cette entreprise.",
        )

    financial = BusinessFinancials(customer_id=customer.id, **payload.model_dump())
    db.add(financial)
    db.flush()
    write_audit_log(
        db, "business_financials", financial.id, "INSERT", current_user.id,
        new_values={"fiscal_year": financial.fiscal_year, "is_complete": financial.is_complete},
        request_id=_request_id(request),
    )
    db.commit()
    db.refresh(financial)
    return financial


@router.get("/{customer_id}/top-clients", response_model=list[CompanyTopClientOut])
def list_customer_top_clients(customer_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    return (
        db.query(CompanyTopClient)
        .filter(CompanyTopClient.customer_id == customer_id)
        .order_by(CompanyTopClient.fiscal_year.desc(), CompanyTopClient.client_rank.asc())
        .all()
    )


@router.post("/{customer_id}/top-clients", response_model=CompanyTopClientOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_write_role)])
def add_customer_top_client(customer_id: str, payload: CompanyTopClientIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    _require_personne_morale(customer)

    same_year = (
        db.query(CompanyTopClient)
        .filter(
            CompanyTopClient.customer_id == customer.id,
            CompanyTopClient.fiscal_year == payload.fiscal_year,
        )
        .all()
    )
    if any(client.client_rank == payload.client_rank for client in same_year):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Le rang {payload.client_rank} est déjà occupé pour l'exercice {payload.fiscal_year}.",
        )
    total_share = sum((client.revenue_share_percent for client in same_year), Decimal("0"))
    if total_share + payload.revenue_share_percent > Decimal("100"):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="La somme de la part du CA des trois premiers clients ne peut excéder 100 %.",
        )

    top_client = CompanyTopClient(customer_id=customer.id, **payload.model_dump())
    db.add(top_client)
    db.flush()
    write_audit_log(
        db, "company_top_clients", top_client.id, "INSERT", current_user.id,
        new_values={"fiscal_year": top_client.fiscal_year, "client_rank": top_client.client_rank},
        request_id=_request_id(request),
    )
    db.commit()
    db.refresh(top_client)
    return top_client


@router.get("/{customer_id}/commitments", response_model=list[CompanyCommitmentOut])
def list_customer_commitments(customer_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    return db.query(CompanyCommitment).filter(CompanyCommitment.customer_id == customer_id).all()


@router.post("/{customer_id}/commitments", response_model=CompanyCommitmentOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_write_role)])
def add_customer_commitment(customer_id: str, payload: CompanyCommitmentIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    _require_personne_morale(customer)

    commitment = CompanyCommitment(customer_id=customer.id, **payload.model_dump())
    db.add(commitment)
    db.flush()
    write_audit_log(
        db, "company_commitments", commitment.id, "INSERT", current_user.id,
        new_values={"creditor_name": commitment.creditor_name},
        request_id=_request_id(request),
    )
    db.commit()
    db.refresh(commitment)
    return commitment


@router.get("/{customer_id}/documents", response_model=list[DocumentAttachmentOut])
def list_customer_documents(customer_id: str, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    return (
        db.query(DocumentAttachment)
        .filter(DocumentAttachment.customer_id == customer_id)
        .order_by(DocumentAttachment.uploaded_at.desc())
        .all()
    )


@router.post("/{customer_id}/documents", response_model=DocumentAttachmentOut, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_write_role)])
def add_customer_document(customer_id: str, payload: DocumentAttachmentIn, request: Request, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)

    doc = DocumentAttachment(
        customer_id=customer.id,
        uploaded_by=current_user.id,
        **_document_values(payload, current_user),
    )
    db.add(doc)
    db.flush()
    write_audit_log(
        db, "document_attachments", doc.id, "INSERT", current_user.id,
        new_values={"document_type": doc.document_type, "status": doc.status},
        request_id=_request_id(request),
    )
    db.commit()
    db.refresh(doc)
    return doc


@router.patch("/{customer_id}/documents/{document_id}/status", response_model=DocumentAttachmentOut, dependencies=[Depends(require_write_role)])
def update_document_status(
    customer_id: str,
    document_id: str,
    new_status: str = Query(pattern="^(recu|verifie|rejete|expire)$"),
    notes: str | None = None,
    request: Request = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = _get_customer(db, customer_id)
    ensure_customer_access(current_user, customer, request)
    doc = (
        db.query(DocumentAttachment)
        .filter(DocumentAttachment.id == document_id, DocumentAttachment.customer_id == customer.id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Justificatif introuvable")

    if new_status == "rejete" and not (notes or doc.verification_notes or "").strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Un justificatif rejeté doit porter un motif de rejet.",
        )

    old_status = doc.status
    doc.status = new_status
    if notes is not None:
        doc.verification_notes = notes
    if new_status == "verifie":
        doc.verified_by = current_user.id
        doc.verified_at = datetime.utcnow()

    write_audit_log(
        db, "document_attachments", doc.id, "UPDATE", current_user.id,
        old_values={"status": old_status},
        new_values={"status": doc.status, "verification_notes": doc.verification_notes},
        request_id=_request_id(request),
    )
    db.commit()
    db.refresh(doc)
    return doc
