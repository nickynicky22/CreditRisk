"""LOT 2E — compléments 2C/2D.

Couvre les éléments absents du code malgré la présence des champs :
  * trace persistée de la notification client sous 48 h ;
  * alerte de dépassement du délai de traitement ;
  * restriction d'accès aux personnes liées et interdiction d'auto-décision ;
  * export complet du dossier pour une demande d'accès ;
  * registre des traitements.

Les tests sont écrits avant l'implémentation : ils doivent échouer sur l'état
initial, puis passer après correction.
"""
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from fastapi import HTTPException

from conftest import login, loan_payload, person_payload


def _headers(client, accounts, key="analyst_a"):
    return login(client, accounts[key])


def _create_customer(client, headers, suffix=None):
    suffix = suffix or uuid4().hex[:8]
    response = client.post("/customers", json=person_payload(suffix), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_export_dossier_refuse_a_un_analyste(client, accounts):
    headers = _headers(client, accounts)
    customer = _create_customer(client, headers)

    response = client.get(f"/customers/{customer['id']}/export", headers=headers)
    assert response.status_code == 403, response.text


def test_export_dossier_autorise_auditeur_et_journalise(client, accounts, test_session_factory):
    analyst = _headers(client, accounts, "analyst_a")
    customer = _create_customer(client, analyst)
    auditor = _headers(client, accounts, "auditor")

    response = client.get(f"/customers/{customer['id']}/export", headers=auditor)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["customer"]["customer_number"] == customer["customer_number"]
    assert "applications" in body

    from app.models import AuditLog

    with test_session_factory() as db:
        row = (
            db.query(AuditLog)
            .filter(AuditLog.action == "EXPORT_DOSSIER")
            .order_by(AuditLog.id.desc())
            .first()
        )
        assert row is not None, "l'export doit être journalisé"
        assert "CNI-TEST" not in str(row.new_values), "aucune pièce d'identité en clair dans le journal"


def test_personne_liee_refusee_hors_groupe(client, accounts, test_session_factory):
    analyst = _headers(client, accounts, "analyst_a")
    customer = _create_customer(client, analyst)

    from app.models import Customer

    with test_session_factory() as db:
        row = db.query(Customer).filter(Customer.id == customer["id"]).first()
        row.is_related_party = True
        row.related_party_group = "directeurs_et_administrateurs"
        db.commit()

    denied = client.get(f"/customers/{customer['id']}", headers=analyst)
    assert denied.status_code == 403, denied.text

    auditor = _headers(client, accounts, "auditor")
    allowed = client.get(f"/customers/{customer['id']}", headers=auditor)
    assert allowed.status_code == 200, allowed.text


def test_personne_conceree_ne_peut_pas_decider(client, accounts, test_session_factory):
    analyst = _headers(client, accounts, "analyst_a")
    suffix = uuid4().hex[:8]
    customer = _create_customer(client, analyst, suffix)
    loan = client.post("/loans", json=loan_payload(customer["id"]), headers=analyst)
    assert loan.status_code == 201, loan.text
    application_id = loan.json()["application"]["id"]

    from app.auth.security import hash_password
    from app.models import Customer, LoanApplication, User

    with test_session_factory() as db:
        cust = db.query(Customer).filter(Customer.id == customer["id"]).first()
        cust.is_related_party = True
        cust.related_party_group = "directeurs_et_administrateurs"
        user = User(
            email=cust.email,
            password_hash=hash_password("TestPassword123!"),
            full_name="Personne Concernée",
            role="supervisor",
            agency="AG-A",
            date_effet=date.today(),
            auteur="test-harness",
            version="1.0",
            is_modifiable=False,
            is_active=True,
            mfa_enabled=False,
        )
        db.add(user)
        db.commit()
        user = db.query(User).filter(User.email == cust.email).first()
        application = (
            db.query(LoanApplication)
            .filter(LoanApplication.id == application_id)
            .first()
        )

        from app.auth.access import ensure_decision_perimeter

        with pytest.raises(HTTPException) as exc:
            ensure_decision_perimeter(db, user, application, None)
        assert exc.value.status_code == 403
        assert "concern" in str(exc.value.detail).lower()


def test_alerte_delai_traitement():
    from app.services.lot2c_governance import NotificationDélais

    depasse, jours, texte = NotificationDélais.verifier_delai_traitement(
        "particulier", datetime.utcnow() - timedelta(days=6)
    )
    assert depasse is True
    assert jours >= 6
    assert "5" in texte
    assert "max" not in texte.lower()


def test_alerte_delai_non_dupliquee(client, accounts, test_session_factory):
    analyst = _headers(client, accounts, "analyst_a")
    customer = _create_customer(client, analyst)
    loan = client.post("/loans", json=loan_payload(customer["id"]), headers=analyst)
    assert loan.status_code == 201, loan.text
    application_id = loan.json()["application"]["id"]

    from app.models import AuditLog, LoanApplication, User
    from app.routers.loans import _audit_deadline_if_exceeded

    with test_session_factory() as db:
        application = (
            db.query(LoanApplication)
            .filter(LoanApplication.id == application_id)
            .first()
        )
        application.delai_debut_traitement = (
            datetime.now(timezone.utc) - timedelta(days=10)
        )
        application.delai_segment = "particulier"
        db.commit()
        user = db.query(User).filter(User.email == accounts["analyst_a"]).first()

        _audit_deadline_if_exceeded(db, application, user, None)
        db.commit()
        _audit_deadline_if_exceeded(db, application, user, None)
        db.commit()

        count = (
            db.query(AuditLog)
            .filter(
                AuditLog.table_name == "loan_applications",
                AuditLog.record_id == application.id,
                AuditLog.action == "DELAI_DEPASSE",
            )
            .count()
        )
        assert count == 1, "une consultation répétée ne doit pas réécrire l'alerte"


def test_personne_liee_absente_des_listes(client, accounts, test_session_factory):
    analyst = _headers(client, accounts, "analyst_a")
    customer = _create_customer(client, analyst)
    loan = client.post("/loans", json=loan_payload(customer["id"]), headers=analyst)
    assert loan.status_code == 201, loan.text
    application_id = loan.json()["application"]["id"]

    from app.auth.access import scope_applications, scope_customers
    from app.models import Customer, LoanApplication, User

    with test_session_factory() as db:
        row = db.query(Customer).filter(Customer.id == customer["id"]).first()
        row.is_related_party = True
        row.related_party_group = "directeurs_et_administrateurs"
        db.commit()

        analyst_user = db.query(User).filter(User.email == accounts["analyst_a"]).first()
        auditor_user = db.query(User).filter(User.email == accounts["auditor"]).first()

        assert (
            scope_customers(db.query(Customer), analyst_user)
            .filter(Customer.id == row.id)
            .first()
            is None
        )
        assert (
            scope_customers(db.query(Customer), auditor_user)
            .filter(Customer.id == row.id)
            .first()
            is not None
        )
        assert (
            scope_applications(db.query(LoanApplication), analyst_user)
            .filter(LoanApplication.id == application_id)
            .first()
            is None
        )
        assert (
            scope_applications(db.query(LoanApplication), auditor_user)
            .filter(LoanApplication.id == application_id)
            .first()
            is not None
        )


def test_notification_client_tracee_dans_le_journal(client, accounts, test_session_factory):
    analyst = _headers(client, accounts, "analyst_a")
    customer = _create_customer(client, analyst)
    loan = client.post("/loans", json=loan_payload(customer["id"]), headers=analyst)
    assert loan.status_code == 201, loan.text

    from app.models import AuditLog, LoanApplication, User
    from app.services.client_notifications import record_client_notification

    with test_session_factory() as db:
        application = (
            db.query(LoanApplication)
            .filter(LoanApplication.id == loan.json()["application"]["id"])
            .first()
        )
        user = db.query(User).filter(User.email == accounts["analyst_a"]).first()
        record_client_notification(
            db, application, "decision_prise", "Dossier décidé.", user
        )
        db.commit()
        row = (
            db.query(AuditLog)
            .filter(AuditLog.action == "CLIENT_NOTIFICATION")
            .order_by(AuditLog.id.desc())
            .first()
        )
        assert row is not None
        assert row.new_values["notification_type"] == "decision_prise"
        assert "notification_at" in row.new_values


def test_registre_des_traitements():
    from app.services.processing_register import build_processing_register

    content = build_processing_register()
    for section in (
        "Finalité",
        "Catégories de données",
        "Durée de conservation",
        "Destinataires",
        "Transferts",
    ):
        assert section in content
    assert "hypothèse" in content.lower()
