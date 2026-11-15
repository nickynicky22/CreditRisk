"""
LOT 1.A/B/C — Périmètres, séparation des tâches et suivi de remboursement.

Chaque test correspond à une faille de l'énoncé :
  A. un second chargé de clientèle ne peut pas lire le dossier du premier ;
     un superviseur ne voit que son agence ; l'administrateur ne lit aucun
     dossier ; les listes, le rapport, les statistiques et les refus journalisés
     suivent la même règle ;
  B. le saisisseur (ou l'instructeur) ne peut pas prononcer la décision finale ;
     la décision revient à un superviseur de la même agence ; la règle est
     configurable ;
  C. seul un rôle habilité modifie le suivi de remboursement, dans son périmètre,
     avec une trace avant/après.
"""
import logging
import uuid
from datetime import date

import pytest

from conftest import login, loan_payload, person_payload


def _customer(client, headers):
    response = client.post("/customers", json=person_payload(uuid.uuid4().hex[:8]), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def _application(client, headers, customer_id):
    response = client.post("/loans", json=loan_payload(customer_id), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["application"]["id"]


def _seed_application(test_session_factory, customer_id, submitter_email, agency, status="en_revue"):
    """Dossier saisi directement en base, pour tester un décideur saisi du dossier."""
    from app.models import LoanApplication, User

    with test_session_factory() as db:
        submitter = db.query(User).filter_by(email=submitter_email).one()
        application = LoanApplication(
            customer_id=uuid.UUID(customer_id),
            loan_type_id=1,
            requested_amount_fcfa=1_000_000,
            duration_months=12,
            proposed_rate_percent=12,
            loan_purpose="consommation_courante",
            status=status,
            submitted_by=submitter.id,
            agency=agency,
            usury_rate_compliant=True,
        )
        db.add(application)
        db.commit()
        db.refresh(application)
        return str(application.id)


def _seed_loan(test_session_factory, application_id):
    from app.models import Loan, LoanApplication

    with test_session_factory() as db:
        application = db.query(LoanApplication).filter_by(id=uuid.UUID(application_id)).one()
        loan = Loan(
            customer_id=application.customer_id,
            loan_type_id=1,
            loan_application_id=application.id,
            initial_amount_fcfa=2_000_000,
            duration_months=24,
            rate_percent=12,
            installment_amount_fcfa=100_000,
            grant_date=date.today(),
            remaining_balance_fcfa=2_000_000,
            installments_total=24,
            status="actif",
        )
        db.add(loan)
        db.commit()
        db.refresh(loan)
        return str(loan.id)


# ---------------------------------------------------------------------------
# A — Contrôle d'accès par dossier
# ---------------------------------------------------------------------------
class TestPerimetreDossiers:
    def test_un_second_charge_ne_lit_pas_le_dossier_du_premier(self, client, accounts, caplog):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])

        b = login(client, accounts["analyst_b"])
        caplog.clear()
        with caplog.at_level(logging.WARNING, logger="creditrisk.access"):
            detail = client.get(
                f"/loans/{application_id}",
                headers={**b, "X-Request-ID": "refus-lot1-a"},
            )
        assert detail.status_code == 403, detail.text
        assert client.get(f"/customers/{customer['id']}", headers=b).status_code == 403
        assert "ACCES_REFUSE" in caplog.text, "Le refus d'accès n'est pas journalisé"
        assert "hors_portefeuille" in caplog.text
        assert "refus-lot1-a" in caplog.text, "Le refus n'est pas corrélé à la requête"

    def test_liste_et_statistiques_portent_sur_le_perimetre(self, client, accounts):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])

        b = login(client, accounts["analyst_b"])
        b_ids = [row["id"] for row in client.get("/loans", headers=b).json()]
        assert application_id not in b_ids
        stats_b = client.get("/dashboard/stats", headers=b).json()
        assert stats_b["scope"] == "portefeuille_personnel"
        assert stats_b["total_applications"] == len(b_ids)

        supervisor_a = login(client, accounts["supervisor_a"])
        supervisor_ids = [row["id"] for row in client.get("/loans", headers=supervisor_a).json()]
        assert application_id in supervisor_ids
        assert client.get("/dashboard/stats", headers=supervisor_a).json()["scope"] == "agence"

        supervisor_b = login(client, accounts["supervisor_b"])
        assert application_id not in [row["id"] for row in client.get("/loans", headers=supervisor_b).json()]
        assert client.get(f"/loans/{application_id}", headers=supervisor_b).status_code == 403

    def test_administrateur_ne_lit_aucun_contenu(self, client, accounts, caplog):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])
        admin = login(client, accounts["admin"])

        caplog.clear()
        with caplog.at_level(logging.WARNING, logger="creditrisk.access"):
            assert client.get(f"/loans/{application_id}", headers=admin).status_code == 403
            assert client.get("/loans", headers=admin).status_code == 403
            assert client.get(f"/customers/{customer['id']}", headers=admin).status_code == 403
            assert client.get("/customers", headers=admin).status_code == 403
            assert client.get("/dashboard/stats", headers=admin).status_code == 403
        assert caplog.text.count("administrateur_sans_acces_au_contenu") >= 3
        # Gérer les comptes reste possible.
        assert client.get("/users", headers=admin).status_code == 200

    def test_le_rapport_suit_le_meme_perimetre(self, client, accounts):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])

        own = client.get(f"/loans/{application_id}/report", headers=a)
        assert own.status_code == 200
        assert "text/html" in own.headers["content-type"]
        assert "Rapport de dossier" in own.text

        assert client.get(
            f"/loans/{application_id}/report", headers=login(client, accounts["analyst_b"])
        ).status_code == 403
        assert client.get(
            f"/loans/{application_id}/report", headers=login(client, accounts["supervisor_a"])
        ).status_code == 200
        assert client.get(
            f"/loans/{application_id}/report", headers=login(client, accounts["admin"])
        ).status_code == 403


# ---------------------------------------------------------------------------
# B — Séparation des tâches et décision par le superviseur
# ---------------------------------------------------------------------------
class TestSeparationDesTaches:
    def test_le_charge_de_clientele_ne_decide_pas(self, client, accounts):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])
        response = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Décision du chargé"},
            headers=a,
        )
        assert response.status_code == 403, response.text

    def test_le_superviseur_de_l_agence_decide(self, client, accounts):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])
        supervisor = login(client, accounts["supervisor_a"])
        response = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Dossier conforme, agence A"},
            headers=supervisor,
        )
        assert response.status_code == 200, response.text

    def test_le_superviseur_d_une_autre_agence_est_refuse(self, client, accounts):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])
        response = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "declined", "justification": "Décision hors agence"},
            headers=login(client, accounts["supervisor_b"]),
        )
        assert response.status_code == 403, response.text

    def test_le_saisisseur_superviseur_ne_decide_pas_son_dossier(
        self, client, accounts, test_session_factory
    ):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _seed_application(
            test_session_factory, customer["id"], accounts["supervisor_a"], "AG-A"
        )
        response = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Auto-validation interdite"},
            headers=login(client, accounts["supervisor_a"]),
        )
        assert response.status_code == 403, response.text
        assert "Séparation des tâches" in response.json()["detail"]

    def test_la_separation_des_taches_est_configurable(
        self, client, accounts, test_session_factory, monkeypatch
    ):
        from app.config import settings

        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _seed_application(
            test_session_factory, customer["id"], accounts["supervisor_a"], "AG-A"
        )
        monkeypatch.setattr(settings, "separation_of_duties_enabled", False)
        response = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Dérogation tracée et motivée"},
            headers=login(client, accounts["supervisor_a"]),
        )
        assert response.status_code == 200, response.text

    def test_les_roles_decisionnaires_sont_configurables(self, client, accounts, monkeypatch):
        from app.config import settings

        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])
        monkeypatch.setattr(settings, "decision_roles", "credit_committee")
        response = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Rôle retiré de la configuration"},
            headers=login(client, accounts["supervisor_a"]),
        )
        assert response.status_code == 403, response.text


# ---------------------------------------------------------------------------
# C — Suivi de remboursement
# ---------------------------------------------------------------------------
class TestSuiviRemboursement:
    def test_le_charge_de_clientele_ne_modifie_pas_le_suivi(
        self, client, accounts, test_session_factory
    ):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])
        _seed_loan(test_session_factory, application_id)

        response = client.patch(
            f"/loans/{application_id}/repayment",
            json={"installments_paid": 1},
            headers=a,
        )
        assert response.status_code == 403, response.text

    def test_le_back_office_de_l_agence_modifie_et_journalise(
        self, client, accounts, test_session_factory
    ):
        from app.models import AuditLog, Loan

        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])
        loan_id = _seed_loan(test_session_factory, application_id)

        back_office = login(client, accounts["back_office_a"])
        response = client.patch(
            f"/loans/{application_id}/repayment",
            json={
                "installments_paid": 3,
                "remaining_balance_fcfa": "1700000",
                "days_late_current": 2,
            },
            headers={**back_office, "X-Request-ID": "remboursement-1"},
        )
        assert response.status_code == 200, response.text

        with test_session_factory() as db:
            loan = db.query(Loan).filter_by(id=uuid.UUID(loan_id)).one()
            assert loan.installments_paid == 3
            assert int(loan.remaining_balance_fcfa) == 1_700_000

            audit = (
                db.query(AuditLog)
                .filter(AuditLog.action == "REPAYMENT_UPDATE", AuditLog.record_id == uuid.UUID(loan_id))
                .order_by(AuditLog.id.desc())
                .first()
            )
            assert audit is not None, "Aucune trace d'audit pour le suivi de remboursement"
            assert audit.old_values["installments_paid"] == 0
            assert audit.new_values["installments_paid"] == 3
            assert audit.new_values["_request_id"] == "remboursement-1"

    def test_le_back_office_hors_agence_est_refuse(self, client, accounts, test_session_factory):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])
        _seed_loan(test_session_factory, application_id)

        response = client.patch(
            f"/loans/{application_id}/repayment",
            json={"installments_paid": 1},
            headers=login(client, accounts["back_office_b"]),
        )
        assert response.status_code == 403, response.text

    def test_un_dossier_sans_credit_decaissé_est_refuse(self, client, accounts):
        a = login(client, accounts["analyst_a"])
        customer = _customer(client, a)
        application_id = _application(client, a, customer["id"])
        response = client.patch(
            f"/loans/{application_id}/repayment",
            json={"installments_paid": 1},
            headers=login(client, accounts["back_office_a"]),
        )
        assert response.status_code == 404, response.text
