"""Étape 3.3.5 — format d'erreur unique, résumé en français."""

from app.errors import field_label, field_message, validation_payload


def test_validation_error_has_uniform_shape(client):
    response = client.post("/auth/register", json={})

    assert response.status_code == 422, response.text
    body = response.json()
    assert isinstance(body["detail"], str)
    assert body["detail"].startswith("Données invalides")
    assert body["error"]["code"] == "validation_error"
    assert body["error"]["message"] == body["detail"]
    assert body["errors"], "La liste détaillée doit accompagner le résumé"
    assert body["errors"][0]["champ"].startswith("champ « ")


def test_unknown_route_has_uniform_shape(client):
    response = client.get("/route-inconnue")

    assert response.status_code == 404
    body = response.json()
    assert body["error"]["code"] == "not_found"
    assert body["detail"] == "Not Found"


def test_technical_field_names_are_stripped():
    error = {
        "loc": ("body", "collateral", 0, "estimated_value_fcfa"),
        "type": "greater_than_equal",
        "ctx": {"ge": 0},
        "msg": "Input should be greater than or equal to 0",
    }

    assert field_label(error) == "champ « collateral.0.estimated_value_fcfa »"
    assert field_message(error) == "la valeur doit être supérieure ou égale à 0"


def test_query_parameter_is_named():
    error = {"loc": ("query", "page_size"), "type": "less_than_equal", "ctx": {"le": 200}}

    assert field_label(error) == "paramètre « page_size »"
    assert field_message(error) == "la valeur doit être inférieure ou égale à 200"


def test_business_message_keeps_its_french_wording():
    error = {
        "loc": ("body", "closing_date"),
        "type": "value_error",
        "msg": "Value error, La prochaine échéance ne peut pas être postérieure à la maturité.",
    }

    assert (
        field_message(error)
        == "La prochaine échéance ne peut pas être postérieure à la maturité."
    )


def test_summary_counts_remaining_errors():
    errors = [
        {"loc": ("body", "a"), "type": "missing"},
        {"loc": ("body", "b"), "type": "missing"},
    ]

    summary, details = validation_payload(errors)

    assert len(details) == 2
    assert "(1 autre erreur de validation.)" in summary
