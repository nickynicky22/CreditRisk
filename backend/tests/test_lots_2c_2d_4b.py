"""Lots 2C/2D/4B — règles pures vérifiables sans base."""
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.services.derogations import MAX_DEROGATION_POINTS, validate_envelope
from app.services.rule_versioning import APPROVE_ROLES, CREATE_ROLES, ensure_role
from app.services.tracking import concordance


def test_derogation_plafonnee_a_dix_points():
    validate_envelope(Decimal("33"), Decimal("43"))
    with pytest.raises(HTTPException) as exc:
        validate_envelope(Decimal("33"), Decimal("43.01"))
    assert exc.value.status_code == 422


def test_derogation_ne_peut_pas_reduire_le_dti():
    with pytest.raises(HTTPException):
        validate_envelope(Decimal("40"), Decimal("39"))


def test_derogation_cap_est_bien_dix_points():
    assert MAX_DEROGATION_POINTS == Decimal("10")


def test_creation_et_approbation_ont_des_roles_distincts():
    assert "risques" in CREATE_ROLES
    assert "admin" not in CREATE_ROLES  # l'administrateur technique ne fixe pas les seuils
    assert "supervisor" in APPROVE_ROLES
    user = SimpleNamespace(role="admin")
    with pytest.raises(HTTPException) as exc:
        ensure_role(user, CREATE_ROLES, "créer une règle")
    assert exc.value.status_code == 403


def test_delegation_refuse_au_dela_du_plafond():
    from app.services.lot2c_governance import DelegationEnforcement

    allowed, reason, next_role = DelegationEnforcement.check_delegation(
        "analyst", Decimal("3500000"), "analyst"
    )
    assert allowed is False
    assert next_role == "directeur_agence"


def test_delegation_accepte_dans_le_plafond():
    from app.services.lot2c_governance import DelegationEnforcement

    allowed, reason, _ = DelegationEnforcement.check_delegation(
        "supervisor", Decimal("10000000"), "supervisor"
    )
    assert allowed is True
    assert reason is None


def test_codes_de_refus_fermes():
    from app.services.lot2c_governance import RefusMotifs

    assert RefusMotifs.validate_refus_code("R01")
    assert RefusMotifs.validate_refus_code("R14")
    assert not RefusMotifs.validate_refus_code("R15")


def test_concordance_analyste_outil():
    assert concordance("approved", "approved") is True
    assert concordance("declined", "approved") is False
    assert concordance(None, "approved") is None
    assert concordance("APPROVED", "approved") is True
