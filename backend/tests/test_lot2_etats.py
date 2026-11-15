"""
LOT 2.E — Machine à états des dossiers.

Comportement cible :
  * neuf statuts canoniques, aucune valeur libre ;
  * seules les transitions de la table sont autorisées, et seulement pour les
    rôles qui y figurent ;
  * toute transition est journalisée (qui, quand, motif) et corrélée à la requête ;
  * aucune modification directe du statut hors de la table : un UPDATE SQL qui
    contourne le service est rejeté par la base ;
  * un dossier approuvé n'est plus modifiable ;
  * un dossier « incomplet » n'est jamais présenté comme analysé de façon fiable.
"""
import uuid

import pytest

from conftest import login, loan_payload, person_payload

STATUTS_ATTENDUS = {
    "brouillon", "incomplet", "en_analyse", "en_revue", "en_attente_validation",
    "approuve", "refuse", "suspendu", "annule",
}


def _headers(client, accounts, key="analyst_a"):
    return login(client, accounts[key])


def _application(client, accounts, headers=None):
    headers = headers or _headers(client, accounts)
    customer = client.post(
        "/customers", json=person_payload(uuid.uuid4().hex[:8]), headers=headers
    ).json()
    response = client.post("/loans", json=loan_payload(customer["id"]), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()["application"]


def _transition(client, application_id, headers, target, reason="Motif de test"):
    return client.post(
        f"/loans/{application_id}/transition",
        json={"target_status": target, "reason": reason},
        headers=headers,
    )


class TestStatutsCanoniques:
    def test_creation_place_le_dossier_en_revue(self, client, accounts):
        application = _application(client, accounts)
        assert application["status"] == "en_revue", (
            f"Statut initial {application['status']!r} hors du vocabulaire retenu"
        )
        assert application["status"] in STATUTS_ATTENDUS

    def test_creation_journalise_l_entree_en_analyse(self, client, accounts, test_session_factory):
        """Même l'état initial passe par la table des transitions, pas par un INSERT direct."""
        from app.models import ApplicationStatusTransition

        application = _application(client, accounts)
        with test_session_factory() as db:
            rows = (
                db.query(ApplicationStatusTransition)
                .filter(ApplicationStatusTransition.loan_application_id == uuid.UUID(application["id"]))
                .order_by(ApplicationStatusTransition.id)
                .all()
            )
        assert [(r.from_status, r.to_status) for r in rows] == [
            ("brouillon", "en_analyse"),
            ("en_analyse", "en_revue"),
        ], "L'entrée en analyse n'est pas journalisée comme une transition"

    def test_statut_inconnu_refuse(self, client, accounts):
        headers = _headers(client, accounts)
        application = _application(client, accounts, headers)
        response = _transition(client, application["id"], headers, "en_cours_d_analyse")
        assert response.status_code == 422, response.text


class TestTableDesTransitions:
    def test_l_analyste_ne_finalise_pas_un_dossier_transmis_au_comite(self, client, accounts):
        """Escalade maker-checker : une fois le dossier transmis, seul le comité tranche."""
        headers = _headers(client, accounts)
        application = _application(client, accounts, headers)
        assert _transition(
            client, application["id"], headers, "en_attente_validation",
            reason="Transmis au comité (montant au-delà de ma délégation)",
        ).status_code == 200

        response = _transition(client, application["id"], headers, "approuve")
        assert response.status_code == 403, (
            f"Un analyste a finalisé un dossier réservé au comité (statut {response.status_code})"
        )

    def test_l_auditeur_ne_transforme_aucun_statut(self, client, accounts):
        analyst = _headers(client, accounts)
        application = _application(client, accounts, analyst)
        auditor = _headers(client, accounts, "auditor")
        response = _transition(client, application["id"], auditor, "annule")
        assert response.status_code == 403, response.text

    def test_le_comite_approuve_et_la_transition_est_journalisee(self, client, accounts, test_session_factory):
        from app.models import ApplicationStatusTransition

        analyst = _headers(client, accounts)
        committee = _headers(client, accounts, "committee")
        application = _application(client, accounts, analyst)

        response = _transition(
            client, application["id"], committee, "approuve", reason="Comité du 12/10 — dossier conforme"
        )
        assert response.status_code == 200, response.text

        relu = client.get(f"/loans/{application['id']}", headers=committee)
        assert relu.json()["application"]["status"] == "approuve"

        with test_session_factory() as db:
            rows = (
                db.query(ApplicationStatusTransition)
                .filter(ApplicationStatusTransition.loan_application_id == uuid.UUID(application["id"]))
                .order_by(ApplicationStatusTransition.id)
                .all()
            )
        assert rows, "Aucune ligne de journal pour la transition"
        last = rows[-1]
        assert last.from_status == "en_revue" and last.to_status == "approuve"
        assert last.actor_id is not None
        assert last.reason and "Comité" in last.reason
        assert last.occurred_at is not None

    def test_transition_non_prevue_refusee(self, client, accounts):
        analyst = _headers(client, accounts)
        committee = _headers(client, accounts, "committee")
        application = _application(client, accounts, analyst)
        # en_revue -> brouillon n'existe dans aucune table de transitions.
        response = _transition(client, application["id"], committee, "brouillon")
        assert response.status_code == 409, (
            f"Transition non autorisée acceptée (statut {response.status_code})"
        )


class TestIntegriteEnBase:
    def test_modification_directe_du_statut_rejetee(self, client, accounts, test_session_factory):
        from sqlalchemy import text

        application = _application(client, accounts)
        with test_session_factory() as db:
            with pytest.raises(Exception) as exc:
                db.execute(text("UPDATE loan_applications SET status = 'approuve' WHERE id = :id"),
                           {"id": application["id"]})
                db.commit()
            db.rollback()
        assert "journalisée" in str(exc.value)

    def test_dossier_approuve_non_modifiable(self, client, accounts, test_session_factory):
        from sqlalchemy import text

        analyst = _headers(client, accounts)
        committee = _headers(client, accounts, "committee")
        application = _application(client, accounts, analyst)
        assert _transition(client, application["id"], committee, "approuve").status_code == 200

        with test_session_factory() as db:
            with pytest.raises(Exception) as exc:
                db.execute(text("UPDATE loan_applications SET requested_amount_fcfa = 1 WHERE id = :id"),
                           {"id": application["id"]})
                db.commit()
            db.rollback()
        assert "ne sont plus modifiables" in str(exc.value).lower()

    def test_dossier_approuve_protege_aussi_les_champs_non_financiers(self, client, accounts, test_session_factory):
        """L'immuabilité ne doit pas se limiter aux montants : destination, garanties, etc."""
        from sqlalchemy import text

        analyst = _headers(client, accounts)
        committee = _headers(client, accounts, "committee")
        application = _application(client, accounts, analyst)
        assert _transition(client, application["id"], committee, "approuve").status_code == 200

        with test_session_factory() as db:
            with pytest.raises(Exception) as exc:
                db.execute(text("UPDATE loan_applications SET loan_purpose = 'logement' WHERE id = :id"),
                           {"id": application["id"]})
                db.commit()
            db.rollback()
        assert "ne sont plus modifiables" in str(exc.value).lower()

    def test_rattachement_initial_d_agence_autorise_sur_un_dossier_clos(
        self, client, accounts, test_session_factory
    ):
        """Un dossier hérité, sans agence, doit pouvoir être rattaché une seule fois.

        Sans cette exception étroite, les dossiers antérieurs au cloisonnement
        ne pourraient jamais devenir visibles d'un superviseur.
        """
        from sqlalchemy import text

        analyst = _headers(client, accounts)
        committee = _headers(client, accounts, "committee")
        application = _application(client, accounts, analyst)

        # Dossier hérité : on simule l'absence d'agence AVANT l'approbation.
        with test_session_factory() as db:
            db.execute(
                text("UPDATE loan_applications SET agency = NULL WHERE id = :id"),
                {"id": application["id"]},
            )
            db.commit()

        assert _transition(client, application["id"], committee, "approuve").status_code == 200

        with test_session_factory() as db:
            db.execute(
                text("UPDATE loan_applications SET agency = 'Agence test' WHERE id = :id"),
                {"id": application["id"]},
            )
            db.commit()
            agence = db.execute(
                text("SELECT agency FROM loan_applications WHERE id = :id"),
                {"id": application["id"]},
            ).scalar()
        assert agence == "Agence test"

    def test_agence_deja_rattachee_non_modifiable_sur_un_dossier_clos(
        self, client, accounts, test_session_factory
    ):
        """Déplacer un dossier approuvé d'une agence à l'autre reste interdit."""
        from sqlalchemy import text

        analyst = _headers(client, accounts)
        committee = _headers(client, accounts, "committee")
        application = _application(client, accounts, analyst)
        assert _transition(client, application["id"], committee, "approuve").status_code == 200

        with test_session_factory() as db:
            # Le dossier est déjà rattaché à AG-A par la saisie : le déplacer doit échouer.
            with pytest.raises(Exception) as exc:
                db.execute(
                    text("UPDATE loan_applications SET agency = 'Agence B' WHERE id = :id"),
                    {"id": application["id"]},
                )
                db.commit()
            db.rollback()
        assert "ne sont plus modifiables" in str(exc.value).lower()


class TestDossierIncomplet:
    def test_dossier_incomplet_non_presente_comme_fiable(self, client, accounts):
        headers = _headers(client, accounts)
        application = _application(client, accounts, headers)

        response = _transition(
            client, application["id"], headers, "incomplet",
            reason="Justificatif de revenu manquant",
        )
        assert response.status_code == 200, response.text

        relu = client.get(f"/loans/{application['id']}", headers=headers).json()
        assert relu["application"]["status"] == "incomplet"
        assert relu["analysis_reliable"] is False, (
            "Un dossier incomplet est présenté comme analysé de façon fiable"
        )
        assert relu.get("reliability_note")
