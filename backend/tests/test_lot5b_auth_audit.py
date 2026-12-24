"""
LOT 5B — Authentification d'entreprise et journaux non modifiables.

Tests ciblés :
- rôle issu d'un groupe (SSO démo / mapping annuaire -> rôle)
- accès refusé sans double authentification pour un rôle privilégié
- expiration de session après 15 minutes d'inactivité
- détection d'une entrée de journal altérée (chaînage)
- mode local désactivé
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

import pyotp
import pytest
from sqlalchemy import text

from app.config import settings
from conftest import login, totp_secret_for

SESSION_COOKIE = settings.session_cookie_name


class TestSsoGroupRole:
    def test_role_issu_d_un_groupe_sso(self, client, monkeypatch):
        client.cookies.clear()
        # mappe le groupe credit-auditors vers auditor
        monkeypatch.setattr(settings, "sso_group_role_mapping", "credit-auditors:auditor,admins:admin")
        monkeypatch.setattr(settings, "sso_demo_enabled", True)
        monkeypatch.setattr(settings, "sso_enabled", True)
        # auditor n'est pas dans les rôles privilégiés MFA par défaut ? il n'y est pas.
        from app.services.sso import demo_issue_code

        code = demo_issue_code(
            f"sso-{uuid.uuid4().hex[:8]}@test.local",
            f"sso-{uuid.uuid4().hex[:8]}@test.local",
            "Utilisateur SSO",
            ["credit-auditors"],
        )
        resp = client.post("/auth/sso/demo/callback", json={"code": code})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["role"] == "auditor"
        me = client.get("/auth/me")
        assert me.status_code == 200
        assert me.json()["role"] == "auditor"

    def test_groupe_sso_privilegie_exige_mfa(self, client, monkeypatch):
        client.cookies.clear()
        monkeypatch.setattr(settings, "sso_group_role_mapping", "admins:admin")
        monkeypatch.setattr(settings, "sso_demo_enabled", True)
        monkeypatch.setattr(settings, "sso_enabled", True)
        from app.services.sso import demo_issue_code

        email = f"sso-admin-{uuid.uuid4().hex[:8]}@test.local"
        code = demo_issue_code(email, email, "Admin SSO", ["admins"])
        resp = client.post("/auth/sso/demo/callback", json={"code": code})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["mfa_required"] is True
        assert body["mfa_challenge"]
        # Sans MFA, pas d'accès.
        assert client.get("/auth/me").status_code == 401


class TestMfaPrivileged:
    def test_acces_refuse_sans_double_authentification_pour_role_privilegie(self, client, accounts):
        client.cookies.clear()
        # superviseur_a est un rôle privilégié (MFA obligatoire).
        resp = client.post(
            "/auth/login",
            data={"username": accounts["supervisor_a"], "password": accounts["password"]},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["mfa_required"] is True
        assert body.get("mfa_challenge")
        # Aucun cookie de session complète ne doit donner accès.
        client.cookies.clear()
        assert client.get("/loans").status_code == 401
        # Un jeton de défi MFA (scope mfa) ne doit pas être accepté comme session.
        challenge = body["mfa_challenge"]
        denied = client.get("/loans", headers={"Authorization": f"Bearer {challenge}"})
        assert denied.status_code == 401

    def test_mfa_complete_autorise_l_acces(self, client, accounts):
        client.cookies.clear()
        resp = client.post(
            "/auth/login",
            data={"username": accounts["committee"], "password": accounts["password"]},
        )
        assert resp.status_code == 200
        challenge = resp.json()["mfa_challenge"]
        enroll = client.post("/auth/mfa/enroll", json={"challenge": challenge})
        if enroll.status_code == 409:
            secret = totp_secret_for(client, accounts["committee"])
            assert secret
            code = pyotp.TOTP(secret).now()
            confirm = client.post("/auth/mfa/verify", json={"challenge": challenge, "code": code})
        else:
            assert enroll.status_code == 200, enroll.text
            secret = enroll.json()["secret"]
            code = pyotp.TOTP(secret).now()
            confirm = client.post("/auth/mfa/confirm", json={"challenge": challenge, "code": code})
            if confirm.status_code != 200:
                code = pyotp.TOTP(secret).now()
                confirm = client.post("/auth/mfa/verify", json={"challenge": challenge, "code": code})
        assert confirm.status_code == 200, confirm.text
        me = client.get("/auth/me")
        assert me.status_code == 200
        assert me.json()["role"] == "credit_committee"


class TestSessionInactivity:
    def test_expiration_de_session_apres_inactivite(self, client, accounts, monkeypatch, test_session_factory):
        # analyst_a n'est pas privilégié par défaut : connexion directe.
        client.cookies.clear()
        monkeypatch.setattr(settings, "session_inactivity_minutes", 15)
        resp = client.post(
            "/auth/login",
            data={"username": accounts["analyst_a"], "password": accounts["password"]},
        )
        assert resp.status_code == 200, resp.text
        token = client.cookies.get(SESSION_COOKIE)
        assert token
        ok = client.get("/loans", headers={"Authorization": f"Bearer {token}"})
        assert ok.status_code == 200

        # Simule 16 minutes d'inactivité en vieillissant last_seen_at.
        from app.auth.security import decode_access_token

        claims = decode_access_token(token)
        sid = claims.get("jti")
        with test_session_factory() as db:
            old = datetime.now(timezone.utc) - timedelta(minutes=16)
            db.execute(
                text("UPDATE auth_sessions SET last_seen_at = :old WHERE id = CAST(:sid AS uuid)"),
                {"old": old, "sid": sid},
            )
            db.commit()

        expired = client.get("/loans", headers={"Authorization": f"Bearer {token}"})
        assert expired.status_code == 401, expired.text

    def test_revocation_de_jeton(self, client, accounts):
        client.cookies.clear()
        resp = client.post(
            "/auth/login",
            data={"username": accounts["analyst_b"], "password": accounts["password"]},
        )
        assert resp.status_code == 200
        token = client.cookies.get(SESSION_COOKIE)
        assert client.get("/loans", headers={"Authorization": f"Bearer {token}"}).status_code == 200
        rev = client.post("/auth/sessions/revoke", headers={"Authorization": f"Bearer {token}"})
        assert rev.status_code == 200, rev.text
        assert client.get("/loans", headers={"Authorization": f"Bearer {token}"}).status_code == 401


class TestAuditIntegrity:
    def test_detection_d_une_entree_de_journal_alteree(self, client, accounts, test_session_factory):
        from app.models import AuditLog, User
        from app.services.audit import verify_audit_chain, write_audit_log

        with test_session_factory() as db:
            # Isole la chaîne des entrées antérieures écrites dans la session de tests.
            db.query(AuditLog).filter(AuditLog.chain_sequence.isnot(None)).update(
                {AuditLog.chain_sequence: None, AuditLog.prev_hash: None, AuditLog.entry_hash: None},
                synchronize_session=False,
            )
            db.commit()
            try:
                from sqlalchemy import text
                db.execute(text("ALTER SEQUENCE audit_logs_chain_seq RESTART WITH 1"))
                db.commit()
            except Exception:
                db.rollback()

            auditor = accounts.get("auditor")
            if hasattr(auditor, "id"):
                actor_id = auditor.id
            elif isinstance(auditor, str):
                actor = db.query(User).filter(User.email == auditor).first()
                actor_id = actor.id if actor else None
            else:
                actor = db.query(User).filter(User.email == "auditor_bci@bci.ci").first()
                actor_id = actor.id if actor else None

            write_audit_log(
                db, "test_lot5b", uuid.uuid4(), "TEST_CHAIN_A", actor_id, new_values={"k": "a"}
            )
            row = write_audit_log(
                db, "test_lot5b", uuid.uuid4(), "TEST_CHAIN_B", actor_id, new_values={"k": "b"}
            )
            db.commit()
            report = verify_audit_chain(db)
            assert report["ok"] is True, report
            assert report["checked"] >= 2

            # altération directe d'une entrée (hors service) : simule une falsification.
            target = db.query(AuditLog).filter(AuditLog.id == row.id).first()
            target.new_values = {**(target.new_values or {}), "k": "ALTERED"}
            db.add(target)
            db.commit()

            broken = verify_audit_chain(db)
            assert broken["ok"] is False
            assert broken["reason"] in ("entry_hash_mismatch", "prev_hash_mismatch")


class TestLocalLoginDisabled:
    def test_mode_local_desactive(self, client, accounts, monkeypatch):
        client.cookies.clear()
        monkeypatch.setattr(settings, "local_login_enabled", False)
        resp = client.post(
            "/auth/login",
            data={"username": accounts["analyst_a"], "password": accounts["password"]},
        )
        assert resp.status_code == 403
        assert "désactiv" in resp.json().get("detail", "").lower()

    def test_sso_disponible_quand_local_desactive(self, client, monkeypatch):
        client.cookies.clear()
        monkeypatch.setattr(settings, "local_login_enabled", False)
        monkeypatch.setattr(settings, "sso_demo_enabled", True)
        monkeypatch.setattr(settings, "sso_enabled", True)
        monkeypatch.setattr(settings, "sso_group_role_mapping", "analysts:analyst")
        from app.services.sso import demo_issue_code

        email = f"sso-localoff-{uuid.uuid4().hex[:8]}@test.local"
        code = demo_issue_code(email, email, "SSO User", ["analysts"])
        resp = client.post("/auth/sso/demo/callback", json={"code": code})
        assert resp.status_code == 200, resp.text
        assert resp.json()["role"] == "analyst"
