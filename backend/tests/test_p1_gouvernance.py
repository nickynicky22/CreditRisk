"""
Tests P1 — gouvernance des indicateurs et de la configuration IA.

Trois comportements attendus :
  1. l'API n'expose plus la PD, la LGD ni la perte attendue (aucune n'est calibrée) ;
  2. la règle PD_MAX n'est pas évaluée tant qu'aucune PD calibrée n'existe, même si
     la règle est active en base ;
  3. l'application refuse de démarrer en production avec un fournisseur d'IA dont le
     palier autorise la réutilisation des données.
"""
from decimal import Decimal

import pytest

from conftest import login, loan_payload, person_payload


def _new_customer(client, headers):
    import uuid

    response = client.post("/customers", json=person_payload(uuid.uuid4().hex[:8]), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


# ---------------------------------------------------------------------------
# 1. Aucun indicateur non calibré dans le contrat d'interface
# ---------------------------------------------------------------------------
class TestIndicateursNonExposes:
    def test_l_instruction_n_expose_ni_pd_ni_lgd_ni_perte_attendue(self, client, accounts):
        headers = login(client, accounts["analyst_a"])
        customer = _new_customer(client, headers)

        response = client.post("/loans", json=loan_payload(customer["id"]), headers=headers)
        assert response.status_code == 201, response.text

        body = response.json()
        for champ in ("pd_estimate", "lgd_estimate", "expected_loss_fcfa"):
            assert champ not in body, (
                f"{champ} est encore exposé par l'API alors qu'aucune valeur calibrée n'existe"
            )

    def test_la_lecture_d_un_dossier_n_expose_pas_non_plus_ces_indicateurs(self, client, accounts):
        headers = login(client, accounts["analyst_a"])
        customer = _new_customer(client, headers)
        created = client.post("/loans", json=loan_payload(customer["id"]), headers=headers)
        assert created.status_code == 201, created.text
        application_id = created.json()["application"]["id"]

        response = client.get(f"/loans/{application_id}", headers=headers)
        assert response.status_code == 200, response.text
        body = response.json()
        for champ in ("pd_estimate", "lgd_estimate", "expected_loss_fcfa"):
            assert champ not in body

    def test_l_explication_ne_cite_pas_de_probabilite_de_defaut(self, client, accounts):
        headers = login(client, accounts["analyst_a"])
        customer = _new_customer(client, headers)

        response = client.post("/loans", json=loan_payload(customer["id"]), headers=headers)
        assert response.status_code == 201, response.text
        explication = response.json()["explanation"].lower()
        assert "%" not in explication, (
            f"L'explication affiche encore un pourcentage de risque : {explication!r}"
        )
        assert "pd estimée" not in explication, (
            f"L'explication présente encore une PD estimée : {explication!r}"
        )


# ---------------------------------------------------------------------------
# 2. Neutralisation de PD_MAX
# ---------------------------------------------------------------------------
class TestReglePdMaxNeutralisee:
    def test_pd_max_activee_en_base_n_est_pas_evaluee_sans_pd_calibree(self, test_session_factory):
        """La neutralisation est portée par le code, pas seulement par le référentiel."""
        from sqlalchemy import text

        from app.services.policy import evaluate_policy

        with test_session_factory() as db:
            # On force la règle active : c'est le pire cas (réactivation accidentelle).
            db.execute(text("UPDATE decision_rules SET is_active = TRUE WHERE rule_code = 'PD_MAX'"))
            db.commit()

            try:
                sans_calibration = evaluate_policy(
                    db, age_years=35, dti_ratio=Decimal("0.25"), pd_estimate=Decimal("0.90"),
                    incidents_unresolved=0, usury_compliant=True,
                )
                codes = {r.rule_code for r in sans_calibration}
                assert "PD_MAX" not in codes, (
                    "PD_MAX a été évaluée alors que la PD fournie n'est pas calibrée"
                )

                avec_calibration = evaluate_policy(
                    db, age_years=35, dti_ratio=Decimal("0.25"), pd_estimate=Decimal("0.90"),
                    incidents_unresolved=0, usury_compliant=True, pd_is_calibrated=True,
                )
                pd_max = [r for r in avec_calibration if r.rule_code == "PD_MAX"]
                assert pd_max and pd_max[0].passed is False, (
                    "Avec une PD calibrée, PD_MAX doit s'appliquer et échouer à 90 %"
                )
            finally:
                db.execute(text("UPDATE decision_rules SET is_active = FALSE WHERE rule_code = 'PD_MAX'"))
                db.commit()

    def test_le_referentiel_livre_pd_max_desactivee(self, test_session_factory):
        from app.models import DecisionRule

        with test_session_factory() as db:
            rule = db.query(DecisionRule).filter(DecisionRule.rule_code == "PD_MAX").first()
            assert rule is not None
            assert rule.is_active is False
