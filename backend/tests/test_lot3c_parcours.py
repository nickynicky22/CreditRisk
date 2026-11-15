"""LOT 3C — parcours complet des personnes morales.

Vérifications de bout en bout :
  * création d'une entreprise → dossier en revue → deux validations → décision ;
  * refus d'une transition générique vers une décision (contournement) ;
  * refus d'une décision hors délégation (20 M / 150 M / au-delà) ;
  * deux validateurs distincts obligatoires, même pour un refus ;
  * rapport PDF distinct, rapport particulier toujours en HTML ;
  * liste, historique et tableau de bord séparant les deux segments ;
  * aucune règle de particulier n'est appliquée à une entreprise, et
    réciproquement.
"""
import uuid
from decimal import Decimal

from conftest import login, loan_payload, person_payload
from test_lot3a_personnes_morales import company_payload


def _company(client, accounts, *, with_financials: bool = True) -> dict:
    login(client, accounts["analyst_a"])
    suffix = uuid.uuid4().hex[:8].upper()
    payload = company_payload(suffix, with_financials=with_financials)
    response = client.post("/customers", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _company_loan(client, accounts, *, amount: str = "10000000", with_financials: bool = True) -> tuple[dict, dict]:
    customer = _company(client, accounts, with_financials=with_financials)
    login(client, accounts["analyst_a"])
    response = client.post("/loans", json={
        "customer_id": customer["id"],
        "loan_type_id": 1,
        "requested_amount_fcfa": amount,
        "duration_months": 24,
        "proposed_rate_percent": "7.5",
        "fees_fcfa": "150000",
        "insurance_fcfa": "90000",
        "commission_fcfa": "50000",
        "other_fees_fcfa": "25000",
        "loan_purpose": "developpement_entreprise",
        "collateral": [{
            "collateral_type": "hypotheque",
            "estimated_value_fcfa": "90000000",
            "valuation_date": "2026-01-15",
            "retention_rate_percent": "70.00",
            "lien_rank": 1,
        }],
    })
    assert response.status_code == 201, response.text
    return customer, response.json()


def _decide(client, accounts, application_id: str, role: str, decision: str = "approved"):
    login(client, accounts[role])
    body = {"final_decision": decision, "justification": f"Décision {role} — dossier conforme"}
    # LOT 2C — tout refus porte un code codifié (R01-R14).
    if decision == "declined":
        body["refusal_code"] = "R06"
    return client.post(f"/loans/{application_id}/committee-decision", json=body)


# ---------------------------------------------------------------------------
# 1. Parcours complet : création → 1re validation → 2e validation → décision
# ---------------------------------------------------------------------------
class TestParcoursCompletEntreprise:
    def test_creation_analyse_premiere_validation_seconde_validation_decision(
        self, client, accounts, test_session_factory
    ):
        from app.models import AffordabilityAssessment, CreditDecision, CreditScore

        customer, created = _company_loan(client, accounts, amount="10000000")
        application_id = created["application"]["id"]

        assert created["client_type"] == "personne_morale"
        assert created["application"]["client_type"] == "personne_morale"
        assert created["application"]["status"] == "en_revue"
        assert created["analysis_reliable"] is True
        assert created["affordability"] is None
        assert created["score_final"] == 0
        assert created["company_analysis"]["company_name"] == customer["company_name"]
        assert len(created["company_analysis"]["exercises"]) == 3

        # Aucun objet du parcours particulier n'est créé pour une entreprise.
        with test_session_factory() as db:
            assert db.query(AffordabilityAssessment).filter_by(
                loan_application_id=application_id
            ).count() == 0
            assert db.query(CreditScore).filter_by(
                loan_application_id=application_id
            ).count() == 0

        # Première validation : la décision n'est pas encore prononcée.
        first = _decide(client, accounts, application_id, "supervisor_a")
        assert first.status_code == 200, first.text
        assert first.json()["status"] == "pending_second_validation"
        assert first.json()["application_status"] == "en_attente_validation"

        detail = client.get(f"/loans/{application_id}").json()
        assert detail["pending_second_validation"] is True
        assert len(detail["validations"]) == 1
        assert detail["validations"][0]["validator_name"] == "Superviseur A"
        assert detail["delegation"]["eligible"] is True
        assert detail["delegation"]["max_amount_fcfa"] == "20000000.00"
        assert detail["company_analysis"]["exercises"][0]["fiscal_year"] == 2025

        # Le même validateur ne peut pas signer la seconde validation.
        same = _decide(client, accounts, application_id, "supervisor_a")
        assert same.status_code == 403
        assert "autre personne" in same.text.lower() or "déjà signé" in same.text.lower()

        # Contournement par la voie générique : refusé.
        login(client, accounts["pme_director"])
        bypass = client.post(
            f"/loans/{application_id}/transition",
            json={"target_status": "approuve", "reason": "Contournement de la double validation"},
        )
        assert bypass.status_code == 409

        # Seconde validation par la direction PME : décision finale.
        second = _decide(client, accounts, application_id, "pme_director")
        assert second.status_code == 200, second.text
        assert second.json()["application_status"] == "approuve"
        assert second.json()["validation_rank"] == 2

        final = client.get(f"/loans/{application_id}").json()
        assert final["application"]["status"] == "approuve"
        assert final["pending_second_validation"] is False
        assert len(final["validations"]) == 2
        assert {v["validation_rank"] for v in final["validations"]} == {1, 2}
        assert len({v["validator_id"] for v in final["validations"]}) == 2

        with test_session_factory() as db:
            decision = db.query(CreditDecision).filter_by(
                loan_application_id=application_id
            ).order_by(CreditDecision.decided_at.desc()).first()
            assert decision is not None
            assert decision.decision_status == "approved"
            assert decision.rules_snapshot["exercises"]
            assert decision.applied_rule_codes

        # Historique : transitions + deux validations, segment explicite.
        history = client.get(f"/loans/{application_id}/history")
        assert history.status_code == 200, history.text
        body = history.json()
        assert body["client_type"] == "personne_morale"
        assert len(body["validations"]) == 2
        assert len(body["transitions"]) >= 4
        assert any(t["to_status"] == "en_attente_validation" for t in body["transitions"])

        # Rapport d'entreprise : PDF natif distinct du HTML des particuliers.
        report = client.get(f"/loans/{application_id}/report")
        assert report.status_code == 200, report.text
        assert report.headers["content-type"].startswith("application/pdf")
        assert report.content.startswith(b"%PDF")
        assert len(report.content) > 2_000

        # Liste : le type et le nom sont exposés, le filtre est strict.
        rows = client.get("/loans", params={"client_type": "personne_morale"}).json()
        row = next(item for item in rows if item["id"] == application_id)
        assert row["client_type"] == "personne_morale"
        assert row["customer_name"] == customer["company_name"]
        assert all(item["client_type"] == "personne_morale" for item in rows)

    def test_refus_exige_aussi_deux_validations(self, client, accounts):
        _, created = _company_loan(client, accounts, amount="12000000")
        application_id = created["application"]["id"]

        first = _decide(client, accounts, application_id, "supervisor_a", "declined")
        assert first.status_code == 200, first.text
        assert first.json()["application_status"] == "en_attente_validation"

        second = _decide(client, accounts, application_id, "pme_director", "declined")
        assert second.status_code == 200, second.text
        assert second.json()["application_status"] == "refuse"


# ---------------------------------------------------------------------------
# 2. Délégations par montant : 20 M / 150 M / au-delà
# ---------------------------------------------------------------------------
class TestDelegationsParMontant:
    def test_vingt_millions_reserves_au_superviseur_et_au_dessus(self, client, accounts):
        _, created = _company_loan(client, accounts, amount="30000000")
        application_id = created["application"]["id"]

        denied = _decide(client, accounts, application_id, "supervisor_a")
        assert denied.status_code == 403
        assert "hors délégation" in denied.text.lower()

        first = _decide(client, accounts, application_id, "pme_director")
        assert first.status_code == 200, first.text
        second = _decide(client, accounts, application_id, "pme_director_2")
        assert second.status_code == 200, second.text
        assert second.json()["application_status"] == "approuve"

    def test_cent_cinquante_millions_reserves_au_comite(self, client, accounts):
        _, created = _company_loan(client, accounts, amount="200000000")
        application_id = created["application"]["id"]

        denied = _decide(client, accounts, application_id, "pme_director")
        assert denied.status_code == 403
        assert "hors délégation" in denied.text.lower()

        first = _decide(client, accounts, application_id, "committee")
        assert first.status_code == 200, first.text
        assert first.json()["application_status"] == "en_attente_validation"

        second = _decide(client, accounts, application_id, "committee_2")
        assert second.status_code == 200, second.text
        assert second.json()["application_status"] == "approuve"

    def test_le_plafond_est_lu_dans_la_table_et_non_dans_le_code(
        self, client, accounts, test_session_factory
    ):
        from app.models import DelegationRule

        _, created = _company_loan(client, accounts, amount="10000000")
        application_id = created["application"]["id"]

        with test_session_factory() as db:
            rule = (
                db.query(DelegationRule)
                .filter_by(client_type="personne_morale", role="supervisor")
                .order_by(DelegationRule.effective_from.desc())
                .first()
            )
            assert rule is not None
            previous = rule.max_amount_fcfa
            rule.max_amount_fcfa = Decimal("5000000")
            db.commit()

        try:
            denied = _decide(client, accounts, application_id, "supervisor_a")
            assert denied.status_code == 403, (
                "Le plafond doit être lu dans delegation_rules, pas codé en dur."
            )
        finally:
            with test_session_factory() as db:
                rule = (
                    db.query(DelegationRule)
                    .filter_by(client_type="personne_morale", role="supervisor")
                    .order_by(DelegationRule.effective_from.desc())
                    .first()
                )
                rule.max_amount_fcfa = previous
                db.commit()


# ---------------------------------------------------------------------------
# 3. Transitions interdites et dossier incomplet
# ---------------------------------------------------------------------------
class TestTransitionsEtIncompletude:
    def test_transition_generique_vers_validation_ou_decision_refusee(self, client, accounts):
        _, created = _company_loan(client, accounts, amount="8000000")
        application_id = created["application"]["id"]

        login(client, accounts["supervisor_a"])
        for target in ("en_attente_validation", "approuve", "refuse"):
            response = client.post(
                f"/loans/{application_id}/transition",
                json={"target_status": target, "reason": "Tentative de contournement"},
            )
            assert response.status_code == 409, (target, response.text)

        # Transition réellement inconnue de la machine à états : refusée aussi.
        invalid = client.post(
            f"/loans/{application_id}/transition",
            json={"target_status": "brouillon", "reason": "Retour arrière interdit"},
        )
        assert invalid.status_code in (403, 409)

    def test_dossier_incomplet_reste_lisible_et_indecidable(self, client, accounts):
        _, created = _company_loan(
            client, accounts, amount="9000000", with_financials=False
        )
        application_id = created["application"]["id"]
        assert created["application"]["status"] == "incomplet"

        # LOT 3C corrige le 500 : un dossier incomplet expose son analyse.
        detail = client.get(f"/loans/{application_id}")
        assert detail.status_code == 200, detail.text
        body = detail.json()
        assert body["client_type"] == "personne_morale"
        assert body["company_analysis"]["missing_data"]
        assert body["analysis_reliable"] is False

        decision = _decide(client, accounts, application_id, "supervisor_a")
        assert decision.status_code == 409


# ---------------------------------------------------------------------------
# 4. Les règles des deux segments ne se mélangent jamais
# ---------------------------------------------------------------------------
class TestSeparationDesSegments:
    def test_un_directeur_pme_ne_decide_pas_un_particulier(self, client, accounts):
        login(client, accounts["analyst_a"])
        suffix = uuid.uuid4().hex[:8]
        person = client.post(
            "/customers",
            json=person_payload(suffix, document_number=f"CNI-LOT3C-{suffix}"),
        )
        assert person.status_code == 201, person.text
        loan = client.post("/loans", json=loan_payload(person.json()["id"]))
        assert loan.status_code == 201, loan.text
        application_id = loan.json()["application"]["id"]

        denied = _decide(client, accounts, application_id, "pme_director")
        assert denied.status_code == 403

    def test_rapport_particulier_reste_html(self, client, accounts):
        login(client, accounts["analyst_a"])
        suffix = uuid.uuid4().hex[:8]
        person = client.post(
            "/customers",
            json=person_payload(suffix, document_number=f"CNI-HTML-{suffix}"),
        )
        assert person.status_code == 201, person.text
        loan = client.post("/loans", json=loan_payload(person.json()["id"]))
        assert loan.status_code == 201, loan.text
        application_id = loan.json()["application"]["id"]

        login(client, accounts["supervisor_a"])
        report = client.get(f"/loans/{application_id}/report")
        assert report.status_code == 200, report.text
        assert report.headers["content-type"].startswith("text/html")
        assert "Rapport de dossier" in report.text


# ---------------------------------------------------------------------------
# 5. Tableau de bord et recherche séparés
# ---------------------------------------------------------------------------
class TestTableauDeBordEtRecherche:
    def test_le_tableau_de_bord_distingue_les_deux_segments(self, client, accounts):
        login(client, accounts["analyst_a"])

        suffix = uuid.uuid4().hex[:8]
        person = client.post(
            "/customers",
            json=person_payload(suffix, document_number=f"CNI-DASH-{suffix}"),
        )
        assert person.status_code == 201, person.text
        assert client.post("/loans", json=loan_payload(person.json()["id"])).status_code == 201

        _company_loan(client, accounts, amount="7000000")

        login(client, accounts["analyst_a"])
        stats = client.get("/dashboard/stats")
        assert stats.status_code == 200, stats.text
        body = stats.json()

        assert body["applications_by_client_type"]["personne_physique"] >= 1
        assert body["applications_by_client_type"]["personne_morale"] >= 1
        assert body["customers_by_client_type"]["personne_morale"] >= 1
        assert body["average_score_by_client_type"]["personne_morale"] is None
        assert body["company_without_score"] >= 1
        assert "en_revue" in body["status_breakdown_by_client_type"]["personne_morale"]

    def test_recherche_et_filtre_de_liste(self, client, accounts):
        customer, created = _company_loan(client, accounts, amount="6000000")
        application_id = created["application"]["id"]

        by_type = client.get("/loans", params={"client_type": "personne_morale"})
        assert by_type.status_code == 200
        assert all(row["client_type"] == "personne_morale" for row in by_type.json())
        assert any(row["id"] == application_id for row in by_type.json())

        by_name = client.get("/loans", params={"q": customer["company_name"]})
        assert by_name.status_code == 200
        assert [row["id"] for row in by_name.json()] == [application_id]

        customers = client.get(
            "/customers", params={"client_type": "personne_morale", "q": customer["company_name"]}
        )
        assert customers.status_code == 200
        assert [row["id"] for row in customers.json()] == [customer["id"]]
