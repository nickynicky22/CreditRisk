"""
LOT 1 — Sécurité et intégrité.

Ces tests décrivent le comportement CIBLE. Avant correction, ils échouent et
prouvent chacun un défaut :

  1. le jeton est renvoyé dans le corps de la réponse (volable par XSS s'il est stocké) ;
  2. l'authentification n'accepte pas un cookie de session ;
  3. il n'existe pas de déconnexion côté serveur ;
  4. un administrateur peut prononcer une décision de crédit ;
  5. une décision concurrente n'attend pas le verrou du dossier (double décision possible) ;
  6. la trace d'audit n'est pas corrélable à la requête HTTP ;
  7. l'application démarre en production avec le secret JWT par défaut.
"""
import threading
import time
import uuid

import pytest

from conftest import login, loan_payload, person_payload

SESSION_COOKIE = "creditrisk_session"


def _new_customer(client):
    response = client.post("/customers", json=person_payload(uuid.uuid4().hex[:8]))
    assert response.status_code == 201, response.text
    return response.json()


def _new_application(client, customer_id):
    response = client.post("/loans", json=loan_payload(customer_id))
    assert response.status_code == 201, response.text
    return response.json()["application"]["id"]


# ---------------------------------------------------------------------------
# 1 à 3 — Transport et cycle de vie de la session
# ---------------------------------------------------------------------------
class TestSessionParCookie:
    def test_le_jeton_n_est_pas_renvoye_dans_le_corps_de_la_reponse(self, client, accounts):
        client.cookies.clear()
        response = client.post(
            "/auth/login",
            data={"username": accounts["analyst_a"], "password": accounts["password"]},
        )
        assert response.status_code == 200, response.text
        assert "access_token" not in response.json(), (
            "Le jeton est encore renvoyé dans le corps : il finira dans un stockage accessible au JavaScript"
        )

    def test_le_cookie_de_session_est_httponly(self, client, accounts):
        client.cookies.clear()
        response = client.post(
            "/auth/login",
            data={"username": accounts["analyst_a"], "password": accounts["password"]},
        )
        set_cookie = response.headers.get("set-cookie", "").lower()
        assert SESSION_COOKIE in set_cookie, f"Cookie de session absent : {set_cookie!r}"
        assert "httponly" in set_cookie
        assert "samesite=strict" in set_cookie

    def test_authentification_par_cookie_seul(self, client, accounts):
        client.cookies.clear()
        login(client, accounts["analyst_a"])  # le cookie est conservé par le client
        response = client.get("/loans")  # aucun en-tête Authorization
        assert response.status_code == 200, response.text

        client.cookies.clear()
        assert client.get("/loans").status_code == 401

    def test_deconnexion_efface_le_cookie(self, client, accounts):
        client.cookies.clear()
        login(client, accounts["analyst_a"])
        assert client.get("/loans").status_code == 200

        response = client.post("/auth/logout")
        assert response.status_code == 200
        assert client.get("/loans").status_code == 401

    def test_me_restitue_le_role_sans_stockage_client(self, client, accounts):
        client.cookies.clear()
        login(client, accounts["auditor"])
        response = client.get("/auth/me")
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["role"] == "auditor"
        assert "password" not in body and "password_hash" not in body

    def test_le_token_endpoint_repond_encore_au_format_oauth2(self, client, accounts):
        """Le formulaire OAuth2 (username/password) reste la seule façon de se connecter."""
        client.cookies.clear()
        response = client.post("/auth/login", json={"username": "x", "password": "y"})
        assert response.status_code in (401, 422)


# ---------------------------------------------------------------------------
# 4 — L'administrateur ne décide pas
# ---------------------------------------------------------------------------
class TestAdminSansDroitDeDecision:
    def test_un_admin_ne_peut_pas_prononcer_une_decision(self, client, accounts):
        client.cookies.clear()
        login(client, accounts["analyst_a"])
        customer = _new_customer(client)
        application_id = _new_application(client, customer["id"])

        login(client, accounts["admin"])
        response = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Validation administrateur"},
        )
        assert response.status_code == 403, (
            f"Un administrateur a pu décider un crédit (statut {response.status_code})"
        )

    def test_un_membre_du_comite_decide_toujours(self, client, accounts):
        client.cookies.clear()
        login(client, accounts["analyst_a"])
        customer = _new_customer(client)
        application_id = _new_application(client, customer["id"])

        login(client, accounts["committee"])
        response = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "declined", "justification": "Endettement trop élevé",
                  "refusal_code": "R06"},
        )
        assert response.status_code == 200, response.text


# ---------------------------------------------------------------------------
# 6 — Traçabilité : un identifiant de requête par appel
# ---------------------------------------------------------------------------
class TestTracabiliteRequete:
    def test_la_reponse_porte_un_request_id(self, client, accounts):
        client.cookies.clear()
        login(client, accounts["analyst_a"])
        response = client.get("/loans")
        assert response.headers.get("x-request-id"), "Aucun X-Request-ID dans la réponse"

    def test_le_request_id_fourni_est_repris(self, client, accounts):
        client.cookies.clear()
        login(client, accounts["analyst_a"])
        response = client.get("/loans", headers={"X-Request-ID": "test-correlation-42"})
        assert response.headers.get("x-request-id") == "test-correlation-42"

    def test_la_decision_est_tracee_avec_le_request_id(self, client, accounts, test_session_factory):
        from app.models import AuditLog

        client.cookies.clear()
        login(client, accounts["analyst_a"])
        customer = _new_customer(client)
        application_id = _new_application(client, customer["id"])

        login(client, accounts["committee"])
        response = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Dossier conforme"},
            headers={"X-Request-ID": "trace-decision-7"},
        )
        assert response.status_code == 200, response.text

        with test_session_factory() as db:
            row = (
                db.query(AuditLog)
                .filter(AuditLog.action == "DECISION", AuditLog.record_id == application_id)
                .order_by(AuditLog.id.desc())
                .first()
            )
            assert row is not None, "Aucune trace d'audit pour la décision"
            assert row.new_values.get("_request_id") == "trace-decision-7", (
                f"La trace d'audit n'est pas corrélée à la requête : {row.new_values}"
            )


# ---------------------------------------------------------------------------
# 5 — Intégrité : pas de double décision concurrente
# ---------------------------------------------------------------------------
class TestVerrouDeDecision:
    def test_la_decision_attend_un_verrou_deja_pose_sur_le_dossier(self, client, accounts, test_session_factory):
        from sqlalchemy import text

        client.cookies.clear()
        login(client, accounts["analyst_a"])
        customer = _new_customer(client)
        application_id = _new_application(client, customer["id"])

        login(client, accounts["committee"])

        # Une transaction concurrente (un autre poste, un import nocturne…) verrouille la ligne.
        locker = test_session_factory()
        outcome: dict = {}

        def _decide():
            try:
                outcome["response"] = client.post(
                    f"/loans/{application_id}/committee-decision",
                    json={"final_decision": "approved", "justification": "Décision concurrente"},
                )
            except Exception as exc:  # conservé pour diagnostic
                outcome["error"] = exc

        worker = None
        try:
            locker.execute(
                text("SELECT id FROM loan_applications WHERE id = :id FOR UPDATE"),
                {"id": application_id},
            )
            worker = threading.Thread(target=_decide, daemon=True)
            worker.start()
            # Si la décision n'attend pas le verrou, elle répond en quelques dizaines
            # de millisecondes ; sinon elle reste bloquée tant que le verrou est tenu.
            time.sleep(1.0)
            blocked = worker.is_alive()
        finally:
            locker.rollback()
            locker.close()

        if worker is not None:
            worker.join(timeout=10)

        assert blocked, (
            "La décision n'a pas attendu le verrou du dossier : deux décisions "
            f"concurrentes peuvent être enregistrées (réponse immédiate : {outcome.get('response')})"
        )


# ---------------------------------------------------------------------------
# 7 — Garde-fous de démarrage
# ---------------------------------------------------------------------------
class TestGardeFousDemarrage:
    @staticmethod
    def _config(**overrides):
        from app.config import Settings

        base = dict(
            app_env="production",
            jwt_secret_key="CHANGE_ME_IN_PRODUCTION",
            ai_enabled=False,
            # Mot de passe de base volontairement robuste : le LOT 1.F contrôle
            # aussi le secret de DATABASE_URL en production.
            database_url="postgresql+psycopg2://u:Q7mVb2Lx9Rt4Kd8Z@localhost:5432/x",
        )
        base.update(overrides)
        return Settings(**base)

    def test_secret_jwt_par_defaut_refuse_en_production(self):
        from app.main import validate_security_configuration

        with pytest.raises(RuntimeError) as exc:
            validate_security_configuration(self._config())
        assert "secret" in str(exc.value).lower()

    def test_secret_trop_court_refuse_en_production(self):
        from app.main import validate_security_configuration

        with pytest.raises(RuntimeError):
            validate_security_configuration(self._config(jwt_secret_key="court"))

    def test_secret_correct_accepte_en_production(self):
        """Un secret long, varié et sans marqueur d'exemple est accepté.

        Adapté au LOT 1.F : « x » * 48 est désormais refusé (trop peu de
        caractères distincts), ce qui était l'objet du durcissement.
        """
        from app.main import validate_security_configuration

        validate_security_configuration(
            self._config(
                jwt_secret_key="Hk8Qw2Lm9Rt4Vx7Zb3Nc6Pa1Sd5Fg0JrT",
                jwt_access_token_expire_minutes=30,
            )
        )

    def test_duree_de_session_absurde_refusee(self):
        from app.main import validate_security_configuration

        with pytest.raises(RuntimeError):
            validate_security_configuration(
                self._config(jwt_secret_key="x" * 48, jwt_access_token_expire_minutes=5000)
            )

    def test_le_secret_par_defaut_reste_tolere_hors_production(self):
        from app.main import validate_security_configuration

        validate_security_configuration(self._config(app_env="development"))
