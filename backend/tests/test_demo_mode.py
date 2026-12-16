"""Mode démonstration sans authentification.

Vérifie que :
  1. un visiteur obtient une session de démo sans compte ;
  2. les données fictives sont chargées et les opérations autorisées fonctionnent ;
  3. les actions sensibles sont bloquées côté serveur ;
  4. les données réelles (schéma public) et celles du schéma de test ne bougent pas ;
  5. la sortie, l'expiration et la réinitialisation nettoient le schéma de démo ;
  6. deux visiteurs sont isolés l'un de l'autre ;
  7. l'authentification classique (mot de passe + MFA) fonctionne toujours.
"""
from __future__ import annotations

import uuid

import pytest
from fastapi import Request
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.config import settings
from app.database import engine as real_engine, get_db
from app.demo import service as demo_service
from app.main import app
from conftest import loan_payload, login, person_payload


def _public_count(table: str) -> int:
    with real_engine.connect() as conn:
        return int(conn.execute(text(f'SELECT count(*) FROM public."{table}"')).scalar())


def _test_schema_count(table: str) -> int:
    with real_engine.connect() as conn:
        return int(conn.execute(text(f'SELECT count(*) FROM creditrisk_test."{table}"')).scalar())


def _schema_exists(schema_name: str) -> bool:
    with real_engine.connect() as conn:
        return bool(
            conn.execute(
                text("SELECT 1 FROM information_schema.schemata WHERE schema_name = :name"),
                {"name": schema_name},
            ).first()
        )


def _active_session_rows() -> list[dict]:
    demo_service.ensure_registry()
    with real_engine.connect() as conn:
        return [
            dict(row)
            for row in conn.execute(
                text(
                    'SELECT id, schema_name, revoked_at, revoke_reason, expires_at '
                    'FROM creditrisk_demo.demo_sessions WHERE revoked_at IS NULL'
                )
            ).mappings().all()
        ]


def _new_session_row(before_ids: set) -> dict:
    rows = [row for row in _active_session_rows() if row["id"] not in before_ids]
    assert len(rows) == 1, rows
    return rows[0]


def _set_expired(session_id) -> None:
    with real_engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE creditrisk_demo.demo_sessions "
                "SET expires_at = now() - interval '1 minute', "
                "last_seen_at = now() - interval '2 hours' WHERE id = :id"
            ),
            {"id": session_id},
        )


def _start_demo(test_client) -> dict:
    response = test_client.post("/demo/session")
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture()
def demo_client(client, test_session_factory):
    """Client de test dont ``get_db`` suit le schéma de démo comme en production."""
    previous = app.dependency_overrides.get(get_db)

    def _get_db(request: Request):
        demo = getattr(request.state, "demo_session", None)
        if demo is not None and not getattr(request.state, "force_real_db", False):
            db = demo_service.open_demo_db(demo.schema_name)
        else:
            db = test_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = _get_db
    client.cookies.clear()
    try:
        yield client
    finally:
        try:
            client.delete("/demo/session")
        except Exception:
            pass
        client.cookies.clear()
        app.dependency_overrides[get_db] = previous


# ---------------------------------------------------------------------------
# 1. Accès sans compte + données fictives
# ---------------------------------------------------------------------------

def test_demo_config_is_public_and_enabled(demo_client):
    response = demo_client.get("/demo/config")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["enabled"] is True
    assert body["inactivity_minutes"] == 30


def test_visitor_gets_demo_session_without_account_and_fictional_data(demo_client):
    public_customers_before = _public_count("customers")
    public_loans_before = _public_count("loan_applications")
    public_users_before = _public_count("users")
    test_customers_before = _test_schema_count("customers")

    response = demo_client.post("/demo/session")
    assert response.status_code == 201, response.text
    set_cookie = response.headers.get("set-cookie", "")
    assert "creditrisk_demo_session=" in set_cookie
    assert "httponly" in set_cookie.lower()
    assert "samesite=strict" in set_cookie.lower()
    body = response.json()
    assert body["demo"] is True
    assert body["role"] == "analyst"
    assert body["user"]["email"].endswith(".invalid")

    me = demo_client.get("/auth/me")
    assert me.status_code == 200, me.text
    me_body = me.json()
    assert me_body["is_demo"] is True
    assert me_body["role"] == "analyst"
    assert me_body["email"] == demo_service.DEMO_USER_EMAIL
    assert me_body["demo_expires_at"]

    customers = demo_client.get("/customers")
    assert customers.status_code == 200, customers.text
    customer_rows = customers.json()
    assert len(customer_rows) == 6
    assert int(customers.headers["X-Total-Count"]) == 6
    assert all("(démo)" in (row.get("last_name") or row.get("company_name") or "") for row in customer_rows)

    loans = demo_client.get("/loans")
    assert loans.status_code == 200, loans.text
    loan_rows = loans.json()
    assert len(loan_rows) == 6
    statuses = {row["status"] for row in loan_rows}
    assert {"brouillon", "en_revue", "incomplet"} <= statuses

    stats = demo_client.get("/dashboard/stats")
    assert stats.status_code == 200, stats.text
    assert stats.json()["total_applications"] == 6
    assert stats.json()["total_customers"] == 6

    loan_types = demo_client.get("/loan-types")
    assert loan_types.status_code == 200
    assert len(loan_types.json()) == 10

    notifications = demo_client.get("/notifications")
    assert notifications.status_code == 200
    assert len(notifications.json()) >= 1

    # Aucune donnée réelle ni de test n'a été lue ou modifiée.
    assert _public_count("customers") == public_customers_before
    assert _public_count("loan_applications") == public_loans_before
    assert _public_count("users") == public_users_before
    assert _test_schema_count("customers") == test_customers_before


# ---------------------------------------------------------------------------
# 2. CRUD dans l'environnement de démo + réinitialisation
# ---------------------------------------------------------------------------

def test_demo_crud_is_isolated_and_reset_restores_seed(demo_client):
    before_ids = {row["id"] for row in _active_session_rows()}
    _start_demo(demo_client)
    session_row = _new_session_row(before_ids)
    demo_schema = session_row["schema_name"]
    public_customers_before = _public_count("customers")
    public_loans_before = _public_count("loan_applications")
    public_audit_before = _public_count("audit_logs")
    test_customers_before = _test_schema_count("customers")

    # Création d'un client dans le schéma de démo.
    suffix = uuid.uuid4().hex[:8]
    customer_payload = person_payload(suffix, document_number=f"DEMO-TEST-{suffix}")
    created = demo_client.post("/customers", json=customer_payload)
    assert created.status_code == 201, created.text
    customer_id = created.json()["id"]
    assert customer_id
    after_create = demo_client.get("/customers")
    assert int(after_create.headers["X-Total-Count"]) == 7

    # Création d'un dossier pour ce client.
    created_loan = demo_client.post(
        "/loans",
        json=loan_payload(
            customer_id,
            amount="1000000",
            duration=12,
            rate="7.0",
            fees_fcfa="10000",
            insurance_fcfa="5000",
        ),
    )
    assert created_loan.status_code == 201, created_loan.text
    assert created_loan.json()["application"]["status"] in {"en_revue", "incomplet"}

    # Modification d'un dossier de démonstration : brouillon -> en_analyse.
    loans = demo_client.get("/loans").json()
    draft = next(row for row in loans if row["status"] == "brouillon")
    transition = demo_client.post(
        f"/loans/{draft['id']}/transition",
        json={"target_status": "en_analyse", "reason": "Mise en instruction depuis la démo"},
    )
    assert transition.status_code == 200, transition.text
    assert transition.json()["status"] == "en_analyse"

    # Les données réelles et celles des tests n'ont pas changé.
    assert _public_count("customers") == public_customers_before
    assert _public_count("loan_applications") == public_loans_before
    assert _public_count("audit_logs") == public_audit_before
    assert _test_schema_count("customers") == test_customers_before

    # Réinitialisation : les données fictives d'origine reviennent.
    reset = demo_client.post("/demo/reset")
    assert reset.status_code == 200, reset.text
    assert "réinitialisées" in reset.json()["message"]
    customers_after_reset = demo_client.get("/customers")
    assert customers_after_reset.status_code == 200
    assert int(customers_after_reset.headers["X-Total-Count"]) == 6
    assert all(row["id"] != customer_id for row in customers_after_reset.json())
    loans_after_reset = demo_client.get("/loans").json()
    assert len(loans_after_reset) == 6
    assert any(row["status"] == "brouillon" for row in loans_after_reset)
    assert _public_count("customers") == public_customers_before
    assert _schema_exists(demo_schema)


# ---------------------------------------------------------------------------
# 3. Actions interdites : refus côté serveur
# ---------------------------------------------------------------------------

def test_forbidden_actions_are_blocked_server_side(demo_client):
    _start_demo(demo_client)
    customer_id = demo_client.get("/customers").json()[0]["id"]
    draft_loan_id = next(
        row["id"] for row in demo_client.get("/loans").json() if row["status"] == "brouillon"
    )

    forbidden = [
        ("get", "/users", {}),
        ("post", "/users", {"json": {
            "email": "pirate@demo.invalid",
            "password": "MotDePasseTresLong123!",
            "full_name": "Pirate",
            "role": "admin",
        }}),
        ("post", "/auth/password", {"json": {
            "current_password": "x", "new_password": "NouveauMotDePasse123!",
        }}),
        ("patch", "/auth/me", {"json": {"full_name": "Nom modifié"}}),
        ("post", "/auth/sessions/revoke", {"json": {}}),
        ("post", f"/ai/loans/{draft_loan_id}/summary", {}),
        ("get", f"/customers/{customer_id}/documents/{uuid.uuid4()}/download", {}),
    ]

    for method, path, kwargs in forbidden:
        response = getattr(demo_client, method)(path, **kwargs)
        assert response.status_code == 403, (method, path, response.status_code, response.text)
        detail = response.json().get("detail", "")
        assert "démonstration" in str(detail).lower(), (path, detail)

    upload = demo_client.post(
        f"/customers/{customer_id}/documents/upload",
        files={"file": ("piece.pdf", b"%PDF-1.4 contenu fictif", "application/pdf")},
        data={"document_type": "autre"},
    )
    assert upload.status_code == 403, upload.text

    # Un rôle non décisionnaire ne peut pas décider, même en démo.
    decision = demo_client.post(
        f"/loans/{draft_loan_id}/committee-decision",
        json={"final_decision": "approved", "justification": "Tentative"},
    )
    assert decision.status_code in (403, 409), decision.text

    # Les routes autorisées restent disponibles.
    assert demo_client.get("/customers").status_code == 200
    assert demo_client.post("/reporting/_guard/mutation-check").status_code == 200


def test_forged_cookie_is_not_an_authorization(demo_client):
    demo_client.cookies.set(settings.demo_session_cookie_name, "jeton-forge-non-valide")
    response = demo_client.get("/customers")
    assert response.status_code == 401, response.text
    detail = response.json().get("detail", "")
    assert "démonstration" in detail.lower()
    assert demo_client.get("/auth/me").status_code == 401


# ---------------------------------------------------------------------------
# 4. Sortie, expiration, quota
# ---------------------------------------------------------------------------

def test_exit_demo_revokes_session_and_drops_schema(demo_client):
    before_ids = {row["id"] for row in _active_session_rows()}
    _start_demo(demo_client)
    session_row = _new_session_row(before_ids)
    schema_name = session_row["schema_name"]
    assert _schema_exists(schema_name)
    assert demo_client.get("/customers").status_code == 200

    response = demo_client.delete("/demo/session")
    assert response.status_code == 200, response.text
    assert demo_client.cookies.get(settings.demo_session_cookie_name) in (None, "")
    assert demo_client.get("/customers").status_code == 401
    assert demo_client.get("/auth/me").status_code == 401
    assert not _schema_exists(schema_name)
    rows = [row for row in _active_session_rows() if row["id"] == session_row["id"]]
    assert rows == []


def test_expired_demo_session_is_rejected_and_schema_dropped(demo_client):
    before_ids = {row["id"] for row in _active_session_rows()}
    _start_demo(demo_client)
    session_row = _new_session_row(before_ids)
    schema_name = session_row["schema_name"]
    _set_expired(session_row["id"])

    response = demo_client.get("/customers")
    assert response.status_code == 401, response.text
    detail = response.json().get("detail", "")
    assert "démonstration" in detail.lower()
    assert not _schema_exists(schema_name)
    with real_engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT revoked_at, revoke_reason FROM creditrisk_demo.demo_sessions "
                "WHERE id = :id"
            ),
            {"id": session_row["id"]},
        ).mappings().first()
    assert row["revoked_at"] is not None
    assert row["revoke_reason"] == "expiration"


def test_demo_can_be_disabled_by_configuration(demo_client, monkeypatch):
    monkeypatch.setattr(settings, "demo_mode_enabled", False)
    config = demo_client.get("/demo/config")
    assert config.status_code == 200
    assert config.json()["enabled"] is False
    response = demo_client.post("/demo/session")
    assert response.status_code == 404
    assert "désactivé" in response.json()["detail"].lower()


# ---------------------------------------------------------------------------
# 5. Isolation entre deux visiteurs
# ---------------------------------------------------------------------------

def test_two_demo_visitors_are_isolated(demo_client, test_session_factory):
    visitor_two = TestClient(app)
    try:
        before_ids = {row["id"] for row in _active_session_rows()}
        _start_demo(demo_client)
        _start_demo(visitor_two)
        after_ids = {row["id"] for row in _active_session_rows()}
        new_ids = after_ids - before_ids
        assert len(new_ids) == 2
        schemas = {row["schema_name"] for row in _active_session_rows() if row["id"] in new_ids}
        assert len(schemas) == 2

        suffix = uuid.uuid4().hex[:8]
        created = demo_client.post(
            "/customers", json=person_payload(suffix, document_number=f"DEMO-ISO-{suffix}")
        )
        assert created.status_code == 201, created.text
        customer_id = created.json()["id"]

        assert int(demo_client.get("/customers").headers["X-Total-Count"]) == 7  # 6 fictifs + 1 création
        second_customers = visitor_two.get("/customers")
        assert second_customers.status_code == 200
        assert int(second_customers.headers["X-Total-Count"]) == 6
        assert all(row["id"] != customer_id for row in second_customers.json())
    finally:
        visitor_two.delete("/demo/session")
        visitor_two.close()
        demo_client.delete("/demo/session")


# ---------------------------------------------------------------------------
# 5 bis. Les deux modes de démonstration (compte démo / démo libre)
# ---------------------------------------------------------------------------

def test_quick_access_account_mode_uses_dedicated_demo_account(demo_client):
    response = demo_client.post("/demo/session", params={"mode": "account"})
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["mode"] == "account"
    assert body["role"] == "analyst"
    assert body["user"]["email"] == demo_service.DEMO_USER_EMAIL
    assert "démonstration" in body["message"].lower()

    me = demo_client.get("/auth/me")
    assert me.status_code == 200, me.text
    assert me.json()["is_demo"] is True
    assert me.json()["demo_mode"] == "account"
    assert me.json()["email"] == demo_service.DEMO_USER_EMAIL

    # Les données fictives sont chargées et le CRUD autorisé fonctionne.
    customers = demo_client.get("/customers")
    assert customers.status_code == 200
    assert int(customers.headers["X-Total-Count"]) == 6
    assert demo_client.get("/dashboard/stats").json()["total_applications"] == 6

    # Les actions réservées aux vrais comptes restent bloquées côté serveur.
    assert demo_client.get("/users").status_code == 403
    assert demo_client.post("/auth/password", json={
        "current_password": "x", "new_password": "NouveauMotDePasse123!",
    }).status_code == 403
    assert demo_client.post(f"/ai/loans/{uuid.uuid4()}/summary").status_code == 403

    # La sortie révoque la session.
    assert demo_client.delete("/demo/session").status_code == 200
    assert demo_client.get("/auth/me").status_code == 401


def test_guest_mode_is_labelled_guest_and_invalid_mode_rejected(demo_client):
    response = demo_client.post("/demo/session", params={"mode": "guest"})
    assert response.status_code == 201, response.text
    assert response.json()["mode"] == "guest"
    me = demo_client.get("/auth/me")
    assert me.status_code == 200
    assert me.json()["is_demo"] is True
    assert me.json()["demo_mode"] == "guest"
    assert demo_client.delete("/demo/session").status_code == 200

    invalid = demo_client.post("/demo/session", params={"mode": "admin"})
    assert invalid.status_code == 422


def test_real_account_has_no_demo_mode(demo_client, accounts):
    demo_client.cookies.clear()
    headers = login(demo_client, accounts["analyst_a"])
    me = demo_client.get("/auth/me", headers=headers).json()
    assert me["is_demo"] is False
    assert me["demo_mode"] is None


# ---------------------------------------------------------------------------
# 6. L'authentification classique fonctionne toujours
# ---------------------------------------------------------------------------

def test_classic_authentication_still_works(demo_client, accounts):
    demo_client.cookies.clear()
    analyst_headers = login(demo_client, accounts["analyst_a"])
    me = demo_client.get("/auth/me", headers=analyst_headers)
    assert me.status_code == 200, me.text
    assert me.json()["email"] == accounts["analyst_a"]
    assert me.json()["role"] == "analyst"
    assert me.json()["is_demo"] is False
    assert demo_client.cookies.get(settings.demo_session_cookie_name) in (None, "")

    # Un rôle privilégié passe toujours par le défi MFA puis obtient sa session.
    demo_client.cookies.clear()
    supervisor_headers = login(demo_client, accounts["supervisor_a"])
    supervisor_me = demo_client.get("/auth/me", headers=supervisor_headers)
    assert supervisor_me.status_code == 200, supervisor_me.text
    assert supervisor_me.json()["role"] == "supervisor"
    assert supervisor_me.json()["is_demo"] is False
