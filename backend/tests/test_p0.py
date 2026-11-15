"""
Tests P0 — comportements attendus d'un outil examinable par une banque.

Ces tests sont écrits contre le comportement CIBLE (état « après correction »).
Avant correction, ils échouent et prouvent chaque faille listée dans l'audit.
"""
import uuid

from conftest import login, person_payload, loan_payload

from app.models import CreditDecision


def _uniq() -> str:
    return uuid.uuid4().hex[:8]


def _new_customer(client, headers, **kwargs):
    suffix = _uniq()
    payload = person_payload(suffix, **kwargs)
    response = client.post("/customers", json=payload, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def _new_loan(client, headers, customer_id, **kwargs):
    return client.post("/loans", json=loan_payload(customer_id, **kwargs), headers=headers)


# ---------------------------------------------------------------------------
# P0-1 — Verrouillage de connexion face au force brute
# ---------------------------------------------------------------------------
class TestLoginLockout:
    def test_correct_password_rejected_after_five_failures(self, client, accounts):
        """Après 5 échecs consécutifs, même le bon mot de passe doit être refusé."""
        email = accounts["locked"]
        for _ in range(5):
            bad = client.post("/auth/login", data={"username": email, "password": "MauvaisMotDePasse"})
            assert bad.status_code == 401, bad.text
        good = client.post("/auth/login", data={"username": email, "password": accounts["password"]})
        assert good.status_code == 429, (
            f"Le compte aurait dû être verrouillé, statut retourné : {good.status_code}"
        )
        assert "Retry-After" in good.headers

    def test_message_indifferentiel_en_echec(self, client, accounts):
        """Le message d'erreur ne doit pas révéler l'existence du compte."""
        inconnu = client.post("/auth/login", data={"username": "absent@test.local", "password": "x"})
        connu = client.post("/auth/login", data={"username": accounts["analyst_a"], "password": "x"})
        assert inconnu.status_code == 401 and connu.status_code == 401
        assert inconnu.json()["detail"] == connu.json()["detail"]


# ---------------------------------------------------------------------------
# P0-2 — En-têtes de sécurité HTTP + documentation API non exposée
# ---------------------------------------------------------------------------
class TestSecurityHeaders:
    def test_en_tetes_de_securite_presents(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.headers.get("X-Content-Type-Options") == "nosniff"
        assert response.headers.get("X-Frame-Options") == "DENY"
        assert response.headers.get("Referrer-Policy")
        assert "no-store" in response.headers.get("Cache-Control", "")

    def test_documentation_openapi_non_exposee(self, client):
        """La documentation publique de l'API doit être désactivée en dehors du développement."""
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404


# ---------------------------------------------------------------------------
# P0-3 — Contrôle d'accès par dossier
# ---------------------------------------------------------------------------
class TestPerFileAccessControl:
    def test_analyste_ne_peut_pas_lire_le_dossier_dun_autre(self, client, accounts):
        a_headers = login(client, accounts["analyst_a"])
        b_headers = login(client, accounts["analyst_b"])

        customer = _new_customer(client, a_headers)
        loan = _new_loan(client, a_headers, customer["id"])
        assert loan.status_code == 201, loan.text
        application_id = loan.json()["application"]["id"]

        detail = client.get(f"/loans/{application_id}", headers=b_headers)
        assert detail.status_code == 403, (
            f"Un analyste étranger au dossier a pu le lire (statut {detail.status_code})"
        )

        customer_detail = client.get(f"/customers/{customer['id']}", headers=b_headers)
        assert customer_detail.status_code == 403

    def test_listes_scoppees_par_portefeuille(self, client, accounts):
        a_headers = login(client, accounts["analyst_a"])
        b_headers = login(client, accounts["analyst_b"])

        customer = _new_customer(client, a_headers)
        loan = _new_loan(client, a_headers, customer["id"])
        assert loan.status_code == 201, loan.text
        application_id = loan.json()["application"]["id"]

        b_loans = client.get("/loans", headers=b_headers).json()
        assert application_id not in [row["id"] for row in b_loans]
        b_customers = client.get("/customers", headers=b_headers).json()
        assert customer["id"] not in [row["id"] for row in b_customers]

    def test_comite_et_admin_conservent_une_vision_globale(self, client, accounts):
        a_headers = login(client, accounts["analyst_a"])
        committee_headers = login(client, accounts["committee"])

        customer = _new_customer(client, a_headers)
        loan = _new_loan(client, a_headers, customer["id"])
        assert loan.status_code == 201, loan.text
        application_id = loan.json()["application"]["id"]

        detail = client.get(f"/loans/{application_id}", headers=committee_headers)
        assert detail.status_code == 200


# ---------------------------------------------------------------------------
# P0-4 — Séparation des tâches (saisisseur ≠ valideur)
# ---------------------------------------------------------------------------
class TestSeparationOfDuties:
    def test_l_instruction_ne_peut_PAS_trancher_son_propre_dossier(self, client, accounts):
        a_headers = login(client, accounts["analyst_a"])
        customer = _new_customer(client, a_headers)
        loan = _new_loan(client, a_headers, customer["id"])
        assert loan.status_code == 201, loan.text
        application_id = loan.json()["application"]["id"]

        decision = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Dossier instruit puis validé par le même agent"},
            headers=a_headers,
        )
        assert decision.status_code == 403, (
            f"Le saisisseur a validé son propre dossier (statut {decision.status_code})"
        )

    def test_le_comite_peut_trancher_un_dossier_quil_na_pas_saisi(self, client, accounts, db_session):
        a_headers = login(client, accounts["analyst_a"])
        committee_headers = login(client, accounts["committee"])
        customer = _new_customer(client, a_headers)
        loan = _new_loan(client, a_headers, customer["id"])
        application_id = loan.json()["application"]["id"]

        decision = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Validé par le comité de crédit"},
            headers=committee_headers,
        )
        assert decision.status_code == 200, decision.text

        # La décision manuelle hérite de la traçabilité de la recommandation.
        automatic = (
            db_session.query(CreditDecision)
            .filter(
                CreditDecision.loan_application_id == application_id,
                CreditDecision.is_automatic.is_(True),
            )
            .order_by(CreditDecision.decided_at.desc())
            .first()
        )
        manual = (
            db_session.query(CreditDecision)
            .filter(
                CreditDecision.loan_application_id == application_id,
                CreditDecision.is_automatic.is_(False),
            )
            .order_by(CreditDecision.decided_at.desc())
            .first()
        )
        assert automatic is not None and automatic.applied_rule_versions
        assert manual is not None
        assert manual.applied_rule_versions == automatic.applied_rule_versions


# ---------------------------------------------------------------------------
# P0-5 — Doublons de client
# ---------------------------------------------------------------------------
class TestDuplicateCustomer:
    def test_deuxieme_saisie_dune_meme_identite_rejetee(self, client, accounts):
        headers = login(client, accounts["analyst_a"])
        suffix = _uniq()
        first = client.post("/customers", json=person_payload(suffix, document_number="CNI-DOUBLON-001"),
                            headers=headers)
        assert first.status_code == 201, first.text

        second = person_payload(suffix, document_number="CNI-DOUBLON-001")
        second["phone_primary"] = "+225070000999"  # même identité, autre téléphone
        again = client.post("/customers", json=second, headers=headers)
        assert again.status_code == 409, (
            f"Un second dossier a été créé pour la même pièce d'identité (statut {again.status_code})"
        )
        assert again.json()["detail"] != ""

    def test_doublon_rccm_pour_une_personne_morale(self, client, accounts):
        headers = login(client, accounts["analyst_a"])
        suffix = _uniq()
        # LOT 3A — une personne morale doit porter son identité légale complète
        # et un représentant légal ; le test porte sur le doublon de RCCM.
        payload = {
            "client_type": "personne_morale",
            "segment": "pme",
            "company_name": f"SARL TEST {suffix}",
            "rccm_number": "CI-ABJ-2020-B-12345",
            "tax_id_dgi": f"NIF{suffix}",
            "legal_form": "SARL",
            "incorporation_date": "2020-01-01",
            "business_sector": "Commerce et Distribution",
            "employee_count": 10,
            "phone_primary": f"+225010000{suffix}",
            "addresses": [{
                "address_type": "siege_social",
                "city": "Abidjan",
                "address_line": "Bd Latrille",
                "is_current": True,
            }],
            "stakeholders": [{
                "full_name": "Kouassi Koffi",
                "role_title": "Gérant",
                "is_legal_representative": True,
                "is_beneficial_owner": True,
            }],
        }
        first = client.post("/customers", json=payload, headers=headers)
        assert first.status_code == 201, first.text

        payload["phone_primary"] = f"+225010001{suffix}"
        again = client.post("/customers", json=payload, headers=headers)
        assert again.status_code == 409, (
            f"Une seconde fiche a été créée pour le même RCCM (statut {again.status_code})"
        )


# ---------------------------------------------------------------------------
# P0-6 — Taux effectif global (TEG) et plafond d'usure
# ---------------------------------------------------------------------------
class TestUsuryOnTaeg:
    def test_frais_inclus_dans_le_teg_et_refus_au_dela_du_plafond(self, client, accounts):
        """Des frais qui portent le TAEG au-delà de 14 % doivent être refusés à l'instruction."""
        headers = login(client, accounts["analyst_a"])
        customer = _new_customer(client, headers)
        # TAEG = 12 % nominal + (160 000 / 2 000 000) * (12/24) * 100 = 16 % > 14 %
        response = _new_loan(
            client, headers, customer["id"],
            fees_fcfa="100000", insurance_fcfa="60000",
        )
        assert response.status_code == 422, (
            f"Un TAEG de 16 % (plafond : 14 %) a été accepté (statut {response.status_code})"
        )
        assert "usure" in response.json()["detail"].lower()

    def test_taux_conforme_avec_frais_accepte(self, client, accounts):
        headers = login(client, accounts["analyst_a"])
        customer = _new_customer(client, headers)
        response = _new_loan(
            client, headers, customer["id"],
            fees_fcfa="10000", insurance_fcfa="5000",
        )
        assert response.status_code == 201, response.text

    def test_le_comite_ne_peut_pas_valider_un_taux_usuraire(self, client, accounts, test_session_factory):
        """Filet de sécurité : un dossier hérité non conforme ne peut jamais être approuvé."""
        from sqlalchemy import text as sql_text

        a_headers = login(client, accounts["analyst_a"])
        committee_headers = login(client, accounts["committee"])
        customer = _new_customer(client, a_headers)
        loan = _new_loan(client, a_headers, customer["id"])
        assert loan.status_code == 201, loan.text
        application_id = loan.json()["application"]["id"]

        with test_session_factory() as db:
            db.execute(sql_text(
                "UPDATE loan_applications SET usury_rate_compliant = false WHERE id = :id"
            ), {"id": application_id})
            db.commit()

        decision = client.post(
            f"/loans/{application_id}/committee-decision",
            json={"final_decision": "approved", "justification": "Validation malgré taux non conforme"},
            headers=committee_headers,
        )
        assert decision.status_code == 409, (
            f"Le comité a approuvé un dossier au TAEG non conforme (statut {decision.status_code})"
        )


# ---------------------------------------------------------------------------
# Migration 0001 — le SQL de correction doit réellement produire le schéma cible
# ---------------------------------------------------------------------------
class TestMigration0001:
    """Vérifie le contenu de scripts/migrations/0001_p0_correctifs.sql.

    La migration officielle s'exécute sur le schéma « public », dont le
    propriétaire est le compte d'administration PostgreSQL (le compte applicatif
    n'y a volontairement aucun droit de création). Le test la rejoue donc dans un
    schéma jetable, avec une table loan_applications minimale, pour prouver que
    le SQL est correct et rejouable — sans jamais toucher aux données de
    développement ni exiger le mot de passe administrateur.
    """
    SCHEMA = "creditrisk_migration_test"

    @staticmethod
    def _migration_sql() -> str:
        import pathlib
        import re as _re

        path = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "migrations" / "0001_p0_correctifs.sql"
        sql = path.read_text(encoding="utf-8")
        # Contrôle transactionnel retiré : le test pilote lui-même sa transaction.
        return _re.sub(r"^\s*(BEGIN|COMMIT)\s*;\s*$", "", sql, flags=_re.M)

    def _connect(self, autocommit: bool = True):
        from sqlalchemy import create_engine

        from app.config import settings

        return create_engine(
            settings.database_url,
            isolation_level="AUTOCOMMIT" if autocommit else None,
            connect_args={"options": f"-csearch_path={self.SCHEMA}"},
        )

    def test_la_migration_cree_les_colonnes_et_la_table_de_tracage(self):
        from sqlalchemy import text

        admin = self._connect()
        with admin.connect() as conn:
            conn.execute(text(f"DROP SCHEMA IF EXISTS {self.SCHEMA} CASCADE"))
            conn.execute(text(f"CREATE SCHEMA {self.SCHEMA}"))
        admin.dispose()

        engine = self._connect()
        try:
            with engine.begin() as conn:
                conn.execute(text("CREATE TABLE loan_applications (id uuid PRIMARY KEY)"))
                conn.execute(text(self._migration_sql()))

            with engine.connect() as conn:
                columns = {
                    r[0] for r in conn.execute(text(
                        "SELECT column_name FROM information_schema.columns "
                        "WHERE table_schema = :s AND table_name = 'loan_applications'"
                    ), {"s": self.SCHEMA})
                }
                assert {"fees_fcfa", "insurance_fcfa", "proposed_taeg_percent"} <= columns
                assert conn.execute(text("SELECT to_regclass(:t)"), {"t": f"{self.SCHEMA}.login_attempts"}).scalar()

            # Rejouable : une seconde exécution ne doit rien casser (idempotence).
            with engine.begin() as conn:
                conn.execute(text(self._migration_sql()))
        finally:
            engine.dispose()
            admin = self._connect()
            with admin.connect() as conn:
                conn.execute(text(f"DROP SCHEMA IF EXISTS {self.SCHEMA} CASCADE"))
            admin.dispose()
