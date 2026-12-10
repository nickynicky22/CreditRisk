"""Étape 3.6 — fonctionnalités transversales : pièces, compte et notifications.

Couvre les manques comblés :
  * téléchargement d'une pièce, et chemin de stockage absent des réponses ;
  * changement de son mot de passe, réinitialisation par un administrateur ;
  * notifications internes, y compris après une transition de dossier.
"""
import uuid

from conftest import login, loan_payload, person_payload

from app.models import InternalNotification, User
from app.routers import documents_upload


def _uniq() -> str:
    return uuid.uuid4().hex[:8]


def _new_customer(client, headers):
    suffix = _uniq()
    response = client.post("/customers", json=person_payload(suffix), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def test_telechargement_piece_et_chemin_masque(client, accounts, monkeypatch, tmp_path):
    monkeypatch.setattr(documents_upload, "STORAGE_ROOT", tmp_path)
    headers = login(client, accounts["analyst_a"])
    customer = _new_customer(client, headers)
    content = b"%PDF-1.4\npiece de test\n"

    uploaded = client.post(
        f"/customers/{customer['id']}/documents/upload",
        files={"file": ("cni.pdf", content, "application/pdf")},
        data={"document_type": "cni"},
        headers=headers,
    )
    assert uploaded.status_code == 201, uploaded.text
    document_id = uploaded.json()["id"]

    listed = client.get(f"/customers/{customer['id']}/documents", headers=headers)
    assert listed.status_code == 200
    assert listed.json()
    assert "file_path" not in listed.json()[0], "Le chemin de stockage ne doit pas sortir de l'API"

    downloaded = client.get(
        f"/customers/{customer['id']}/documents/{document_id}/download", headers=headers
    )
    assert downloaded.status_code == 200, downloaded.text
    assert downloaded.content == content
    assert downloaded.headers["content-type"].startswith("application/pdf")

    # Un autre analyste n'a pas accès à cette fiche : le téléchargement est refusé.
    other = login(client, accounts["analyst_b"])
    denied = client.get(
        f"/customers/{customer['id']}/documents/{document_id}/download", headers=other
    )
    assert denied.status_code == 403

    missing = client.get(
        f"/customers/{customer['id']}/documents/{uuid.uuid4()}/download", headers=headers
    )
    assert missing.status_code == 404


def test_changement_de_son_mot_de_passe(client, accounts):
    original = accounts["password"]
    new_password = "NouveauMotDePasse!2026"
    headers = login(client, accounts["analyst_b"])

    wrong = client.post(
        "/auth/password",
        json={"current_password": "mauvais-mot-de-passe", "new_password": new_password},
        headers=headers,
    )
    assert wrong.status_code == 401

    short = client.post(
        "/auth/password",
        json={"current_password": original, "new_password": "court"},
        headers=headers,
    )
    assert short.status_code == 422

    changed = client.post(
        "/auth/password",
        json={"current_password": original, "new_password": new_password},
        headers=headers,
    )
    assert changed.status_code == 200, changed.text
    assert changed.json()["revoked_sessions"] >= 1

    # La session courante a été relancée : le cookie posé par l'API reste valide.
    assert client.get("/auth/me").status_code == 200

    # L'ancien mot de passe ne fonctionne plus, le nouveau oui.
    old_login = client.post("/auth/login", data={"username": accounts["analyst_b"], "password": original})
    assert old_login.status_code == 401

    # Remise en état pour les autres tests (compte partagé par la suite).
    restored = client.post(
        "/auth/password",
        json={"current_password": new_password, "new_password": original},
    )
    assert restored.status_code == 200, restored.text


def test_admin_reinitialise_le_mot_de_passe(client, accounts):
    original = accounts["password"]
    temporary = "MotDePasseTemporaire!2026"

    analyst = login(client, accounts["analyst_a"])
    user_id = client.get("/auth/me", headers=analyst).json()["id"]

    forbidden = client.post(
        f"/users/{user_id}/reset-password",
        json={"new_password": temporary},
        headers=analyst,
    )
    assert forbidden.status_code == 403

    admin = login(client, accounts["admin"])
    reset = client.post(
        f"/users/{user_id}/reset-password",
        json={"new_password": temporary},
        headers=admin,
    )
    assert reset.status_code == 200, reset.text
    assert reset.json()["revoked_sessions"] >= 1

    temporary_login = login(client, accounts["analyst_a"], temporary)
    assert temporary_login is not None

    sessions = client.get(f"/users/{user_id}/sessions", headers=admin)
    assert sessions.status_code == 200
    assert isinstance(sessions.json(), list)

    restored = client.post(
        f"/users/{user_id}/reset-password",
        json={"new_password": original},
        headers=admin,
    )
    assert restored.status_code == 200


def test_notifications_internes_lues_par_son_destinataire(client, accounts, db_session):
    user = db_session.query(User).filter(User.email == accounts["supervisor_b"]).first()
    assert user is not None
    db_session.add(
        InternalNotification(
            user_id=user.id,
            notification_type="dossier_a_valider",
            title="Dossier à valider",
            message="Un dossier attend votre validation.",
            link="/loans/exemple",
        )
    )
    db_session.commit()

    headers = login(client, accounts["supervisor_b"])
    before = client.get("/notifications/unread-count", headers=headers)
    assert before.status_code == 200
    assert before.json()["unread"] >= 1

    listed = client.get("/notifications", headers=headers)
    assert listed.status_code == 200
    mine = [row for row in listed.json() if row["notification_type"] == "dossier_a_valider"]
    assert mine, "La notification du compte doit apparaître"

    marked = client.post(f"/notifications/{mine[0]['id']}/read", headers=headers)
    assert marked.status_code == 200
    assert marked.json()["read_at"] is not None

    after = client.get("/notifications/unread-count", headers=headers)
    assert after.json()["unread"] == before.json()["unread"] - 1

    # Personne d'autre ne peut marquer cette notification.
    other = login(client, accounts["analyst_b"])
    denied = client.post(f"/notifications/{mine[0]['id']}/read", headers=other)
    assert denied.status_code == 404


def test_transition_de_dossier_notifie_le_superviseur(client, accounts):
    analyst = login(client, accounts["analyst_a"])
    customer = _new_customer(client, analyst)
    created = client.post("/loans", json=loan_payload(customer["id"]), headers=analyst)
    assert created.status_code == 201, created.text
    application_id = created.json()["application"]["id"]

    for target in ("en_analyse", "en_revue"):
        moved = client.post(
            f"/loans/{application_id}/transition",
            json={"target_status": target, "reason": "instruction"},
            headers=analyst,
        )
        assert moved.status_code == 200, moved.text

    supervisor = login(client, accounts["supervisor_a"])
    listed = client.get("/notifications", headers=supervisor)
    assert listed.status_code == 200
    matching = [
        row for row in listed.json()
        if row["link"] == f"/loans/{application_id}"
    ]
    assert matching, "Le superviseur de l'agence doit être notifié"
    assert matching[0]["notification_type"] == "dossier_a_valider"
