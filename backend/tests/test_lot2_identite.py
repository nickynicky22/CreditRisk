"""
LOT 2.D — Client unique : identification par pièce et rattachement des demandes.

Comportement cible :
  * une pièce d'identité (type + numéro) ne peut désigner qu'une seule fiche,
    y compris si la saisie diffère par la casse, les espaces ou les tirets ;
  * une contrainte d'unicité en base empêche tout doublon, même hors API ;
  * la tentative en double est signalée à l'utilisateur avec la fiche existante,
    sans écraser ses données ;
  * une nouvelle demande d'un client connu se rattache à sa fiche.
"""
import uuid

import pytest

from conftest import login, loan_payload, person_payload


def _headers(client, accounts):
    return login(client, accounts["analyst_a"])


class TestClientUnique:
    def test_meme_piece_avec_casse_et_ponctuation_differentes_rejetee(self, client, accounts):
        headers = _headers(client, accounts)
        suffix = uuid.uuid4().hex[:8]

        first = client.post(
            "/customers", json=person_payload(suffix, document_number="CNI-LOT2-000123"), headers=headers
        )
        assert first.status_code == 201, first.text
        existing = first.json()

        second = person_payload(suffix, document_number="cni lot2 000-123")
        second["phone_primary"] = "+225070000777"
        again = client.post("/customers", json=second, headers=headers)

        assert again.status_code == 409, (
            f"La même pièce d'identité a créé une seconde fiche (statut {again.status_code})"
        )
        detail = again.json()["detail"]
        assert isinstance(detail, dict), "Le conflit doit être structuré pour être exploitable par l'interface"
        assert detail["existing_customer_id"] == existing["id"]
        assert detail["existing_customer_number"] == existing["customer_number"]
        assert "message" in detail

    def test_la_fiche_existante_n_est_pas_modifiee_par_la_tentative(self, client, accounts):
        headers = _headers(client, accounts)
        suffix = uuid.uuid4().hex[:8]
        created = client.post(
            "/customers", json=person_payload(suffix, document_number=f"CNI-LOT2-{suffix}"), headers=headers
        ).json()

        intrus = person_payload(suffix, document_number=f"CNI-LOT2-{suffix}")
        intrus["last_name"] = "Nom Écrasé"
        intrus["income"] = {"monthly_income_fcfa": "99000000"}
        client.post("/customers", json=intrus, headers=headers)

        relu = client.get(f"/customers/{created['id']}", headers=headers)
        assert relu.status_code == 200, relu.text
        assert relu.json()["last_name"] == created["last_name"], "Les données du client ont été écrasées"

    def test_contrainte_unicite_en_base(self, client, accounts, test_session_factory):
        from sqlalchemy.exc import IntegrityError

        from app.models import CustomerIdentification

        headers = _headers(client, accounts)
        suffix = uuid.uuid4().hex[:8]
        created = client.post(
            "/customers", json=person_payload(suffix, document_number=f"CNI-BASE-{suffix}"), headers=headers
        ).json()

        with test_session_factory() as db:
            db.add(CustomerIdentification(
                customer_id=created["id"], document_type="cni", document_number=f"cni base {suffix}",
            ))
            with pytest.raises(IntegrityError):
                db.commit()

    def test_nouvelle_demande_rattachee_au_client_existant(self, client, accounts):
        headers = _headers(client, accounts)
        suffix = uuid.uuid4().hex[:8]
        customer = client.post(
            "/customers", json=person_payload(suffix, document_number=f"CNI-RATT-{suffix}"), headers=headers
        ).json()

        before = len(client.get("/customers", headers=headers).json())

        first = client.post("/loans", json=loan_payload(customer["id"]), headers=headers)
        second = client.post("/loans", json=loan_payload(customer["id"], amount="1500000"), headers=headers)
        assert first.status_code == 201, first.text
        assert second.status_code == 201, second.text
        assert first.json()["application"]["customer_id"] == customer["id"]
        assert second.json()["application"]["customer_id"] == customer["id"]

        after = len(client.get("/customers", headers=headers).json())
        assert after == before, "Une nouvelle demande a créé une fiche client supplémentaire"
