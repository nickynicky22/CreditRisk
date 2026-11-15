"""Tests HTTP des endpoints 2C/2D/4B (hors tests unitaires purs)."""
import uuid
from datetime import date
from decimal import Decimal

from conftest import login, loan_payload, person_payload

from app.auth.security import hash_password
from app.models import (
    AffordabilityAssessment, CreditDecision, DecisionRule, LoanApplication,
    RuleVersion, User,
)


def _create_risk_user(db, email: str) -> None:
    db.add(User(
        email=email,
        password_hash=hash_password("TestPassword123!"),
        full_name="Risques Test",
        role="risques",
        date_effet=date.today(),
        auteur="test-http",
        version="1.0",
        is_modifiable=False,
        is_active=True,
        mfa_enabled=False,
    ))
    db.commit()


def test_legacy_version_endpoints_persistent_et_approuvables(client, accounts, db_session):
    rule_code = f"HTTP_TEST_{uuid.uuid4().hex[:8].upper()}"
    dedicated_rule = DecisionRule(
        rule_code=rule_code,
        rule_label="Règle de test HTTP",
        rule_category="test",
        segment="personne_physique",
        threshold_value=Decimal("10"),
        comparison_operator="<=",
        is_blocking=True,
        is_active=False,
        version="1.0",
        date_effet=date.today(),
        auteur="test-http",
        is_modifiable=False,
    )
    db_session.add(dedicated_rule)
    db_session.commit()

    age_rule = db_session.query(DecisionRule).filter(DecisionRule.rule_code == "AGE_MIN").first()
    assert age_rule is not None
    age_before = (Decimal(age_rule.threshold_value), age_rule.version)

    try:
        email = f"risques.{uuid.uuid4().hex[:8]}@test.local"
        _create_risk_user(db_session, email)

        login(client, email)
        payload = {
            "rule_code": rule_code,
            "new_version": "2.0",
            "effect_date": date.today().isoformat(),
            "author": "Risques Test",
            "threshold_value": "42",
        }
        created = client.post("/lot2c/version", json=payload)
        assert created.status_code == 201, created.text
        body = created.json()
        assert body["rule_code"] == rule_code
        assert body["new_version"] == "2.0"
        assert body["is_editable"] is True

        history = client.get(f"/lot2c/version/{rule_code}")
        assert history.status_code == 200, history.text
        versions = history.json()["versions"]
        assert len(versions) == 1
        assert versions[0]["status"] == "en_attente"
        assert versions[0]["threshold_value"] == "42"

        login(client, accounts["supervisor_a"])
        approved = client.post(
            f"/lot2c/versions/{versions[0]['id']}/approve",
            json={"decision_reason": "Validation de recette"},
        )
        assert approved.status_code == 200, approved.text
        assert approved.json()["status"] == "approuvee"

        history = client.get(f"/lot2c/version/{rule_code}")
        assert history.json()["versions"][0]["status"] == "approuvee"

        # Une seconde version doit référencer explicitement la précédente.
        login(client, email)
        second = client.post("/lot2c/version", json={
            "rule_code": rule_code,
            "new_version": "3.0",
            "effect_date": date.today().isoformat(),
            "threshold_value": "43",
        })
        assert second.status_code == 201, second.text
        assert second.json()["parent_version"] == "2.0"

        history = client.get(f"/lot2c/version/{rule_code}")
        by_version = {row["version"]: row for row in history.json()["versions"]}
        assert by_version["2.0"]["parent_version"] is None
        assert by_version["3.0"]["parent_version"] == "2.0"

        db_session.expire_all()
        third_version = (
            db_session.query(RuleVersion)
            .filter(RuleVersion.rule_code == rule_code, RuleVersion.version == "3.0")
            .one()
        )
        assert third_version.parent_version == "2.0"

        # La version approuvée doit être appliquée à la règle opérationnelle.
        db_session.expire_all()
        applied = (
            db_session.query(DecisionRule)
            .filter(DecisionRule.rule_code == rule_code)
            .one()
        )
        assert Decimal(applied.threshold_value) == Decimal("42")
        assert applied.comparison_operator == "<="
        assert applied.version == "2.0"
        assert applied.approbateur == "Superviseur A"
        assert applied.is_active is True

        version_row = (
            db_session.query(RuleVersion)
            .filter(RuleVersion.id == uuid.UUID(versions[0]["id"]))
            .one()
        )
        assert version_row.status == "approuvee"
        assert version_row.threshold_value == "42"

        # Aucune autre règle ne doit être modifiée par l'approbation.
        db_session.expire_all()
        age_after = (
            db_session.query(DecisionRule)
            .filter(DecisionRule.rule_code == "AGE_MIN")
            .one()
        )
        assert (Decimal(age_after.threshold_value), age_after.version) == age_before
    finally:
        db_session.rollback()
        # La règle référence la version : la supprimer d'abord.
        db_session.query(DecisionRule).filter(
            DecisionRule.rule_code == rule_code
        ).delete(synchronize_session=False)
        db_session.query(RuleVersion).filter(
            RuleVersion.rule_code == rule_code
        ).delete(synchronize_session=False)
        db_session.commit()


def test_admin_ne_peut_pas_creer_de_version(client, accounts):
    login(client, accounts["admin"])
    response = client.post("/lot2c/version", json={
        "rule_code": "HTTP_TEST_RULE",
        "new_version": "3.0",
        "effect_date": date.today().isoformat(),
        "threshold_value": "10",
    })
    assert response.status_code == 403, response.text


def test_parcours_http_2d_2c_4b(client, accounts, db_session):
    suffix = uuid.uuid4().hex[:8]
    headers = login(client, accounts["analyst_a"])

    customer_response = client.post("/customers", json=person_payload(suffix), headers=headers)
    assert customer_response.status_code == 201, customer_response.text
    customer_id = customer_response.json()["id"]

    loan_response = client.post("/loans", json=loan_payload(customer_id), headers=headers)
    assert loan_response.status_code == 201, loan_response.text
    application_id = loan_response.json()["application"]["id"]

    # Chaque décision automatique porte les identifiants de RuleVersion appliqués.
    automatic = (
        db_session.query(CreditDecision)
        .filter(
            CreditDecision.loan_application_id == application_id,
            CreditDecision.is_automatic.is_(True),
        )
        .order_by(CreditDecision.decided_at.desc())
        .first()
    )
    assert automatic is not None
    assert automatic.applied_rule_versions
    for code, version_id in automatic.applied_rule_versions.items():
        assert code in (automatic.applied_rule_codes or [])
        assert (
            db_session.query(RuleVersion)
            .filter(RuleVersion.id == uuid.UUID(version_id))
            .first()
            is not None
        )

    # LOT 2D — dépôt d'une pièce valide puis refus d'un format non autorisé.
    upload = client.post(
        f"/customers/{customer_id}/documents/upload",
        data={"document_type": "cni"},
        files={"file": ("cni.pdf", b"%PDF-1.4 contenu de test", "application/pdf")},
        headers=headers,
    )
    assert upload.status_code == 201, upload.text
    assert upload.json()["status"] == "recu"

    rejected = client.post(
        f"/customers/{customer_id}/documents/upload",
        data={"document_type": "cni"},
        files={"file": ("virus.txt", b"pas un justificatif", "text/plain")},
        headers=headers,
    )
    assert rejected.status_code == 415, rejected.text

    # LOT 2D — co-emprunteur.
    participant = client.post(
        f"/loans/{application_id}/participants",
        json={"role": "co_emprunteur", "full_name": "Koffi Test", "monthly_income_fcfa": "300000"},
        headers=headers,
    )
    assert participant.status_code == 201, participant.text
    listing = client.get(f"/loans/{application_id}/participants", headers=headers)
    assert listing.status_code == 200, listing.text
    assert len(listing.json()["co_borrowers"]) == 1

    # LOT 2C — dérogation : 5 points sur le DTI, puis approbation distincte.
    assessment = (
        db_session.query(AffordabilityAssessment)
        .filter(AffordabilityAssessment.loan_application_id == application_id)
        .first()
    )
    assert assessment is not None, "Le moteur doit produire une évaluation d'affordabilité."
    dti_before = float(assessment.dti_ratio)
    if dti_before <= 1:
        dti_before *= 100
    application = db_session.query(LoanApplication).filter(LoanApplication.id == application_id).first()
    assert application is not None
    assert application.status in ("en_revue", "en_analyse", "en_attente_validation")

    login(client, accounts["analyst_a"])
    derogation = client.post("/lot2c/derogations", json={
        "loan_application_id": application_id,
        "rule_code": "DTI_MAX",
        "reason": "Dérogation de recette : engagement exceptionnel justifié par le comité.",
        "dti_after_percent": round(dti_before + 5, 2),
    })
    assert derogation.status_code == 201, derogation.text

    login(client, accounts["supervisor_a"])
    approved = client.post(
        f"/lot2c/derogations/{derogation.json()['id']}/approve",
        json={"decision_reason": "Accord du superviseur"},
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["status"] == "approuvee"

    # LOT 4B — résultat observé, indicateurs, équité, rejeu du jeu de recette.
    observed = client.post("/lot4b/observed-results", json={
        "loan_application_id": application_id,
        "observation_type": "remboursement",
        "outcome": "a_jour",
    })
    assert observed.status_code == 201, observed.text

    indicators = client.get("/lot4b/indicators")
    assert indicators.status_code == 200, indicators.text
    assert "waiver_rate" in indicators.json()
    assert "concordance" in indicators.json()

    fairness = client.get("/lot4b/fairness")
    assert fairness.status_code == 200, fairness.text
    assert "groups" in fairness.json()

    replay = client.post("/lot4b/recipe/replay")
    assert replay.status_code == 200, replay.text
    body = replay.json()
    assert body["dataset_size"] == 10
    assert body["entries"] == 10
    assert body["conforming"] == 10
    assert body["conformity_percent"] == 100.0
