"""LOT 2D — une pièce facultative invalide ne bloque pas le dossier."""
import uuid
from datetime import date, timedelta

from app.models import (
    Customer, CustomerIdentification, DocumentAttachment, LoanApplication, User,
)
from app.services.statuses_remaining import analysis_reliability


def test_piece_facultative_invalide_non_bloquante_piece_obligatoire_bloquante(db_session):
    suffix = uuid.uuid4().hex[:8]
    user = User(
        email=f"docs.{suffix}@test.local",
        password_hash="x",
        full_name="Test Documents",
        role="analyst",
        date_effet=date.today(),
        auteur="test-docs",
        version="1.0",
        is_modifiable=False,
        is_active=True,
        mfa_enabled=False,
    )
    db_session.add(user)
    db_session.flush()

    customer = Customer(
        customer_number=f"DOC{suffix}"[:20],
        client_type="personne_physique",
        segment="particulier",
        first_name="Awa",
        last_name="Test",
        date_of_birth=date(1990, 1, 1),
        created_by=user.id,
    )
    db_session.add(customer)
    db_session.flush()

    db_session.add(CustomerIdentification(
        customer_id=customer.id,
        document_type="cni",
        document_number=f"CNI-DOC-{suffix}",
        verified=True,
        is_expired=False,
    ))
    application = LoanApplication(
        customer_id=customer.id,
        loan_type_id=1,
        requested_amount_fcfa=1_000_000,
        duration_months=12,
        proposed_rate_percent=12,
        loan_purpose="consommation_courante",
        status="en_revue",
        submitted_by=user.id,
        credit_bureau_consulted=True,
        credit_bureau_service_unavailable=False,
    )
    db_session.add(application)

    # Pièces facultatives invalides : ni l'expiration ni le rejet ne bloquent.
    db_session.add_all([
        DocumentAttachment(
            customer_id=customer.id,
            document_type="bulletin_salaire",
            file_name="bulletin.pdf",
            file_path="/storage/test/bulletin.pdf",
            status="recu",
            expiry_date=date.today() - timedelta(days=1),
            uploaded_by=user.id,
        ),
        DocumentAttachment(
            customer_id=customer.id,
            document_type="releve_bancaire",
            file_name="releve.pdf",
            file_path="/storage/test/releve.pdf",
            status="rejete",
            verification_notes="Document illisible",
            uploaded_by=user.id,
        ),
    ])
    db_session.flush()

    reliable, note = analysis_reliability(db_session, application)
    assert reliable is True
    assert note is None

    # Une pièce obligatoire expirée bloque, même si les facultatives étaient seules.
    db_session.add(DocumentAttachment(
        customer_id=customer.id,
        document_type="justificatif_domicile",
        file_name="domicile.pdf",
        file_path="/storage/test/domicile.pdf",
        status="expire",
        expiry_date=date.today() + timedelta(days=30),
        uploaded_by=user.id,
    ))
    db_session.flush()

    reliable, note = analysis_reliability(db_session, application)
    assert reliable is False
    assert "Pièce obligatoire" in note
    assert "justificatif_domicile" in note
    db_session.rollback()
