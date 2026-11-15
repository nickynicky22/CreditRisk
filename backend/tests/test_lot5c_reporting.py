"""Tests Lot 5C — reporting et profils.

Exigences couvertes :
- rôle de lecture seule ne peut rien modifier
- indicateur recalculé à la main sur un jeu de test
- export respecte le périmètre de l'utilisateur
- analyste ne voit pas le tableau de bord des risques
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

import pytest

from tests.conftest import login


def _get_user(db, email):
    from app.models import User
    return db.query(User).filter(User.email == email).first()


def _purge_applications(db, user_ids):
    """Supprime les dossiers de test sans violer les FK.

    `expected_loss` référence `pd_predictions` sans cascade et n'a pas de FK vers
    `loan_applications` : il faut donc supprimer ces lignes avant les dossiers.
    """
    from app.models import ExpectedLoss, LoanApplication

    ids = [
        row[0]
        for row in db.query(LoanApplication.id).filter(
            LoanApplication.submitted_by.in_(user_ids)
        )
    ]
    if not ids:
        return
    db.query(ExpectedLoss).filter(
        ExpectedLoss.loan_application_id.in_(ids)
    ).delete(synchronize_session=False)
    db.query(LoanApplication).filter(
        LoanApplication.id.in_(ids)
    ).delete(synchronize_session=False)


def _loan_type_id(db):
    from app.models import LoanType
    row = db.query(LoanType).first()
    assert row is not None, "Aucun type de prêt seedé dans le schéma de test"
    return row.id


def _mk_customer(db, owner, suffix: str, agency: str | None = None):
    from app.models import Customer
    c = Customer(
        id=uuid.uuid4(),
        customer_number=f"CUST-5C-{suffix}",
        client_type="personne_physique",
        segment="particulier",
        first_name="Test",
        last_name=suffix,
        created_by=owner.id,
        agency=agency or owner.agency,
    )
    if hasattr(c, "is_active"):
        c.is_active = True
    db.add(c)
    db.flush()
    return c


def _mk_app(db, customer, owner, *, status: str, amount=1_000_000, days_ago=5, agency=None):
    from app.models import LoanApplication
    a = LoanApplication(
        id=uuid.uuid4(),
        customer_id=customer.id,
        loan_type_id=_loan_type_id(db),
        requested_amount_fcfa=amount,
        currency="XOF",
        duration_months=12,
        proposed_rate_percent=12.0,
        fees_fcfa=0,
        insurance_fcfa=0,
        commission_fcfa=0,
        other_fees_fcfa=0,
        repayment_frequency="mensuelle",
        grace_period_months=0,
        personal_contribution_fcfa=0,
        loan_purpose="consommation",
        application_channel="agence",
        status=status,
        submitted_by=owner.id,
        agency=agency or owner.agency or "AG-A",
        submitted_at=datetime.now(timezone.utc) - timedelta(days=days_ago),
    )
    db.add(a)
    db.flush()
    return a


class TestReadonlyCannotModify:
    def test_role_lecture_seule_ne_peut_rien_modifier(self, client, accounts):
        # auditor est un rôle de lecture seule
        headers = login(client, accounts["auditor"])
        # garde-fou explicite reporting
        r = client.post("/reporting/_guard/mutation-check", headers=headers)
        assert r.status_code == 403, r.text
        detail = (r.json().get("detail") or "").lower()
        assert "lecture seule" in detail or "refus" in detail

        # tentative de mutation métier : création client (réservée écriture/analyst)
        payload = {
            "client_type": "personne_physique",
            "segment": "particulier",
            "first_name": "X",
            "last_name": "Y",
            "date_of_birth": "1990-01-01",
            "gender": "M",
            "nationality": "CI",
            "country_of_birth": "CI",
            "phone_primary": "+22500000001",
            "branch": "AG-A",
        }
        r2 = client.post("/customers", json=payload, headers=headers)
        assert r2.status_code == 403, r2.text


class TestIndicatorManualRecalc:
    def test_indicateur_recalcule_a_la_main(self, client, accounts, test_session_factory):
        """Part de dossiers incomplets = 100 * incomplets / total, sur périmètre analyste."""
        db = test_session_factory()
        try:
            analyst = _get_user(db, accounts["analyst_a"])
            # nettoyer les anciennes apps de ce testeur pour un calcul déterministe
            from app.models import LoanApplication
            _purge_applications(db, [analyst.id])
            db.commit()

            c = _mk_customer(db, analyst, "RECALC", agency=analyst.agency)
            _mk_app(db, c, analyst, status="incomplet", amount=100)
            c2 = _mk_customer(db, analyst, "RECALC2", agency=analyst.agency)
            _mk_app(db, c2, analyst, status="en_analyse", amount=200)
            c3 = _mk_customer(db, analyst, "RECALC3", agency=analyst.agency)
            _mk_app(db, c3, analyst, status="approuve", amount=300)
            c4 = _mk_customer(db, analyst, "RECALC4", agency=analyst.agency)
            _mk_app(db, c4, analyst, status="incomplet", amount=400)
            db.commit()

            # calcul manuel : 2 incomplets / 4 = 50%
            headers = login(client, accounts["analyst_a"])
            r = client.get("/reporting/data-quality", headers=headers)
            assert r.status_code == 200, r.text
            body = r.json()
            ind = body["indicators"]["part_dossiers_incomplets"]
            assert ind["value"] == 50.0
            assert ind["numerateur"] == 2
            assert ind["denominateur"] == 4
            formula = ind.get("formule") or ind.get("formula")
            period = ind.get("periode") or ind.get("period")
            population = ind.get("population")
            assert formula, ind
            assert period, ind
            assert population, ind
        finally:
            # nettoyage
            try:
                from app.models import LoanApplication, Customer
                analyst = _get_user(db, accounts["analyst_a"])
                if analyst:
                    _purge_applications(db, [analyst.id])
                    db.query(Customer).filter(Customer.created_by == analyst.id, Customer.customer_number.like("CUST-5C-RECALC%")).delete(synchronize_session=False)
                    db.commit()
            except Exception:
                db.rollback()
            db.close()


class TestExportRespectsPerimeter:
    def test_export_respecte_le_perimetre_utilisateur(self, client, accounts, test_session_factory):
        db = test_session_factory()
        try:
            a = _get_user(db, accounts["analyst_a"])
            b = _get_user(db, accounts["analyst_b"])
            # nettoie les apps de test des deux
            from app.models import LoanApplication, Customer
            for u in (a, b):
                _purge_applications(db, [u.id])
                db.query(Customer).filter(Customer.created_by == u.id, Customer.customer_number.like("CUST-5C-PERIM%")).delete(synchronize_session=False)
            db.commit()

            # A : 2 dossiers ce mois, B : 5 dossiers ce mois
            now = datetime.now(timezone.utc)
            for i in range(2):
                c = _mk_customer(db, a, f"PERIMA{i}", agency=a.agency)
                _mk_app(db, c, a, status="en_analyse", amount=1000 + i, days_ago=1)
            for i in range(5):
                c = _mk_customer(db, b, f"PERIMB{i}", agency=b.agency)
                _mk_app(db, c, b, status="en_analyse", amount=2000 + i, days_ago=1)
            db.commit()

            month = now.strftime("%Y-%m")
            ha = login(client, accounts["analyst_a"])
            hb = login(client, accounts["analyst_b"])
            ra = client.get(f"/reporting/monthly-states?month={month}", headers=ha)
            rb = client.get(f"/reporting/monthly-states?month={month}", headers=hb)
            assert ra.status_code == 200, ra.text
            assert rb.status_code == 200, rb.text
            # A ne voit que ses 2, B que ses 5 (périmètre analyste = soumis par lui)
            qa = ra.json()["qualite_portefeuille"]["value"]["total"]
            qb = rb.json()["qualite_portefeuille"]["value"]["total"]
            assert qa == 2, ra.json()
            assert qb == 5, rb.json()

            # export journalisé et mentionné
            x = client.get(f"/reporting/monthly-states/export.xlsx?month={month}", headers=ha)
            assert x.status_code == 200, x.text
            assert "spreadsheetml" in x.headers.get("content-type", "")
        finally:
            try:
                from app.models import LoanApplication, Customer
                for email in (accounts["analyst_a"], accounts["analyst_b"]):
                    u = _get_user(db, email)
                    if u:
                        _purge_applications(db, [u.id])
                        db.query(Customer).filter(Customer.created_by == u.id, Customer.customer_number.like("CUST-5C-PERIM%")).delete(synchronize_session=False)
                db.commit()
            except Exception:
                db.rollback()
            db.close()


class TestAnalystCannotSeeRiskDashboard:
    def test_analyste_ne_voit_pas_le_tableau_de_bord_des_risques(self, client, accounts):
        headers = login(client, accounts["analyst_a"])
        r = client.get("/reporting/profiles/risques", headers=headers)
        assert r.status_code == 403, r.text
        detail = (r.json().get("detail") or "").lower()
        assert "risque" in detail or "refus" in detail or "accès" in detail
