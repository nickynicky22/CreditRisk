"""Tests gestion des comptes admin (PATCH /users/{user_id})."""

from __future__ import annotations

import uuid

from tests.conftest import login


def _create_user(db, email: str, role: str = "analyst", agency: str | None = None, mfa_enabled: bool = False):
    from app.auth.security import hash_password
    from app.models import User

    user = User(
        id=uuid.uuid4(),
        email=email,
        password_hash=hash_password("AdminTestPass123!"),
        full_name="Utilisateur Test",
        role=role,
        agency=agency,
        is_active=True,
        mfa_enabled=mfa_enabled,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def test_patch_user_role_et_desactivation_par_admin(client, db_session):
    from app.models import AuditLog

    admin_email = f"admin-{uuid.uuid4().hex[:8]}@example.test"
    target_email = f"target-{uuid.uuid4().hex[:8]}@example.test"
    _create_user(db_session, admin_email, role="admin")
    target = _create_user(db_session, target_email, role="analyst")

    login(client, admin_email, "AdminTestPass123!")

    # Changement vers supervisor sans agence -> 422
    r_no_agency = client.patch(f"/users/{target.id}", json={"role": "supervisor"})
    assert r_no_agency.status_code == 422

    # Changement vers supervisor avec agence -> 200
    r_role = client.patch(
        f"/users/{target.id}",
        json={"role": "supervisor", "agency": "Plateau"},
    )
    assert r_role.status_code == 200
    data = r_role.json()
    assert data["role"] == "supervisor"
    assert data["agency"] == "Plateau"

    # Désactivation -> 200
    r_deact = client.patch(f"/users/{target.id}", json={"is_active": False})
    assert r_deact.status_code == 200
    assert r_deact.json()["is_active"] is False

    # Audit log écrit
    logs = (
        db_session.query(AuditLog)
        .filter(AuditLog.table_name == "users", AuditLog.record_id == target.id)
        .all()
    )
    assert len(logs) >= 2

    # Le compte désactivé ne peut plus se connecter
    client.cookies.clear()
    r_login = client.post(
        "/auth/login",
        json={"email": target_email, "password": "AdminTestPass123!"},
    )
    assert r_login.status_code in (401, 403)


def test_patch_user_refuse_auto_desactivation_et_non_admin(client, db_session):
    admin_email = f"admin-self-{uuid.uuid4().hex[:8]}@example.test"
    analyst_email = f"analyst-{uuid.uuid4().hex[:8]}@example.test"
    admin = _create_user(db_session, admin_email, role="admin")
    analyst = _create_user(db_session, analyst_email, role="analyst")

    # Non-admin refusé
    login(client, analyst_email, "AdminTestPass123!")
    r_forbidden = client.patch(f"/users/{admin.id}", json={"is_active": False})
    assert r_forbidden.status_code == 403

    # Auto-désactivation refusée
    client.cookies.clear()
    login(client, admin_email, "AdminTestPass123!")
    r_self = client.patch(f"/users/{admin.id}", json={"is_active": False})
    assert r_self.status_code == 400
    # Vérifie que l'analyste existe toujours actif
    db_session.refresh(analyst)
    assert analyst.is_active is True
