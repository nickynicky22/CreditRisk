"""LOT 2B — capacité de remboursement : cas de référence, bornes et manques.

Les seuils ne sont jamais écrits dans les tests : ils sont lus dans le
référentiel versionné, comme le fait le moteur de décision.
"""
from __future__ import annotations

import json
import re
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.services.affordability import calculate_affordability, run_stress_scenarios
from app.services.business_referential import load_referential

PROJECT_ROOT = Path(__file__).resolve().parents[2]
APP_DIR = PROJECT_ROOT / "backend" / "app"

REFERENTIAL = load_referential()
SALARIE = REFERENTIAL.segment("salarie")
INDEPENDANT = REFERENTIAL.segment("indépendant")
CONVENTION = REFERENTIAL.segment("convention_employeur")


def _capacite(**overrides) -> object:
    values = dict(
        monthly_income_fcfa=Decimal("200000"),
        fixed_charges_fcfa=Decimal("0"),
        existing_monthly_debt_fcfa=Decimal("0"),
        requested_amount_fcfa=Decimal("1500000"),
        proposed_rate_percent=Decimal("10"),
        duration_months=24,
        insurance_fcfa=Decimal("0"),
        rules=SALARIE,
        dependents_count=0,
        variable_income_fcfa=None,
        fixed_income_fcfa=None,
        is_independent=False,
        average_income_12m_fcfa=None,
    )
    values.update(overrides)
    return calculate_affordability(**values)


# ---------------------------------------------------------------------------
# 1. Cas de référence de la contre-vérification
# ---------------------------------------------------------------------------
def test_cas_de_reference_sans_segment_donne_un_dossier_incomplet():
    """200 000 FCFA, 1 500 000 sur 24 mois à 10 % : DTI 0,3461.

    Sans segment, le moteur ne peut pas choisir le seuil : le dossier est
    incomplet et aucune conformité n'est prononcée.
    """
    result = _capacite(rules=None)

    assert result.dti_ratio == Decimal("0.3461")
    assert result.data_complete is False
    assert "employment.segment" in result.missing_data
    assert result.meets_affordability_condition is False


def test_cas_de_reference_salarie_est_conforme_au_seuil_040():
    result = _capacite()

    assert result.dti_ratio == Decimal("0.3461")
    assert result.data_complete is True
    assert result.missing_data == ()
    assert result.reste_a_vivre_minimum_fcfa == Decimal("70000")
    assert result.remaining_living_amount_fcfa >= result.reste_a_vivre_minimum_fcfa
    assert result.meets_affordability_condition is True


def test_le_reste_a_vivre_deduit_la_mensualite_assurance_comprise():
    sans = _capacite()
    avec = _capacite(insurance_fcfa=Decimal("48000"))

    assert avec.new_installment_fcfa == sans.new_installment_fcfa + Decimal("2000")
    assert sans.remaining_living_amount_fcfa - avec.remaining_living_amount_fcfa == Decimal("2000")


# ---------------------------------------------------------------------------
# 2. Bornes exactes des trois seuils de segment
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "rules, montant_conforme, montant_depasse",
    [
        (SALARIE, Decimal("1920000"), Decimal("1920240")),
        (INDEPENDANT, Decimal("1584000"), Decimal("1584240")),
        (CONVENTION, Decimal("2160000"), Decimal("2160240")),
    ],
    ids=["salarie_040", "independant_033", "convention_045"],
)
def test_limite_exacte_du_seuil_du_segment(rules, montant_conforme, montant_depasse):
    """À 0 %, la mensualité est le montant divisé par la durée.

    80 000 / 200 000 = 0,40 exactement ; 80 010 / 200 000 dépasse le seuil.
    """
    conforme = _capacite(
        rules=rules,
        requested_amount_fcfa=montant_conforme,
        proposed_rate_percent=Decimal("0"),
    )
    depasse = _capacite(
        rules=rules,
        requested_amount_fcfa=montant_depasse,
        proposed_rate_percent=Decimal("0"),
    )

    assert conforme.dti_ratio <= rules.dti_max
    assert conforme.meets_affordability_condition is True
    assert depasse.dti_ratio > rules.dti_max
    assert depasse.meets_affordability_condition is False


def test_chaque_segment_utilise_son_propre_seuil():
    """Le même dossier passe pour un salarié et échoue pour un indépendant."""
    montant = Decimal("1920000")  # 80 000 / mois à 0 %, soit 0,40 du revenu

    salarie = _capacite(rules=SALARIE, requested_amount_fcfa=montant, proposed_rate_percent=Decimal("0"))
    independant = _capacite(rules=INDEPENDANT, requested_amount_fcfa=montant, proposed_rate_percent=Decimal("0"))

    assert salarie.dti_ratio == Decimal("0.4000")
    assert salarie.meets_affordability_condition is True
    assert independant.dti_ratio == Decimal("0.4000")
    assert independant.meets_affordability_condition is False


# ---------------------------------------------------------------------------
# 3. Personnes à charge et reste à vivre
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "dependents, minimum_attendu",
    [(0, Decimal("70000")), (1, Decimal("100000")), (3, Decimal("160000"))],
)
def test_le_minimum_augmente_de_30000_par_personne_a_charge(dependents, minimum_attendu):
    result = _capacite(dependents_count=dependents)
    assert result.reste_a_vivre_minimum_fcfa == minimum_attendu


def test_reste_a_vivre_exactement_egal_au_minimum_puis_inferieur_d_un_fcfa():
    """Trois personnes à charge : minimum 160 000.

    Mensualité 40 000 sur un revenu de 200 000 : reste à vivre 160 000, soit
    exactement le minimum. Un FCFA de mensualité en plus fait échouer le dossier.
    """
    exact = _capacite(
        dependents_count=3,
        requested_amount_fcfa=Decimal("960000"),
        proposed_rate_percent=Decimal("0"),
    )
    inferieur = _capacite(
        dependents_count=3,
        requested_amount_fcfa=Decimal("960024"),
        proposed_rate_percent=Decimal("0"),
    )

    assert exact.remaining_living_amount_fcfa == Decimal("160000")
    assert exact.meets_affordability_condition is True
    assert inferieur.remaining_living_amount_fcfa == Decimal("159999")
    assert inferieur.meets_affordability_condition is False


def test_trois_personnes_a_charge_rendent_le_cas_de_reference_non_conforme():
    result = _capacite(dependents_count=3)
    assert result.remaining_living_amount_fcfa < result.reste_a_vivre_minimum_fcfa
    assert result.meets_affordability_condition is False


# ---------------------------------------------------------------------------
# 4. Données manquantes : dossier incomplet, jamais conforme par défaut
# ---------------------------------------------------------------------------
def test_personnes_a_charge_inconnues_rendent_le_dossier_incomplet():
    result = _capacite(dependents_count=None)
    assert result.data_complete is False
    assert "household.dependents_count" in result.missing_data
    assert result.meets_affordability_condition is False


def test_revenu_absent_rend_le_dossier_incomplet_sans_lever_d_exception():
    result = _capacite(monthly_income_fcfa=None)
    assert result.data_complete is False
    assert "income.monthly_income_fcfa" in result.missing_data
    assert result.meets_affordability_condition is False


def test_independant_sans_moyenne_12_mois_est_incomplet():
    result = _capacite(
        rules=INDEPENDANT,
        is_independent=True,
        average_income_12m_fcfa=None,
    )
    assert result.data_complete is False
    assert "income.income_avg_12m_fcfa" in result.missing_data
    assert result.meets_affordability_condition is False


def test_independant_retient_70_pour_cent_de_la_moyenne_12_mois():
    result = _capacite(
        rules=INDEPENDANT,
        is_independent=True,
        average_income_12m_fcfa=Decimal("300000"),
        monthly_income_fcfa=Decimal("300000"),
    )
    assert result.revenu_retenu_fcfa == Decimal("210000")
    assert result.taux_retenue_applique == Decimal("0.70")


def test_revenus_variables_retenus_a_70_pour_cent():
    """Un revenu fixe de 150 000 et 50 000 de variables donnent 185 000 retenus."""
    result = _capacite(
        monthly_income_fcfa=Decimal("200000"),
        fixed_income_fcfa=Decimal("150000"),
        variable_income_fcfa=Decimal("50000"),
    )
    assert result.revenu_retenu_fcfa == Decimal("185000")
    assert result.taux_retenue_applique == Decimal("0.70")


# ---------------------------------------------------------------------------
# 5. Le référentiel est la seule source : le modifier change le résultat
# ---------------------------------------------------------------------------
def test_modifier_le_referentiel_change_le_resultat_sans_toucher_au_code(tmp_path: Path):
    raw = json.loads(
        (PROJECT_ROOT / "backend" / "app" / "referentiel" / "business_rules_pm_2026_1.json")
        .read_text(encoding="utf-8")
    )
    raw["parametres"]["segment_definitions"]["salarie"]["dti_max"] = "0.30"
    altered = tmp_path / "referentiel_altere.json"
    altered.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    altered_referential = load_referential(altered)
    altered_salarie = altered_referential.segment("salarie")

    assert altered_salarie.dti_max == Decimal("0.30")
    result = _capacite(rules=altered_salarie)
    assert result.dti_ratio == Decimal("0.3461")
    assert result.meets_affordability_condition is False


def test_aucun_seuil_de_segment_en_dur_dans_le_code():
    """Le contrôle de la section 3 : aucune constante 0,33 / 0,40 / 0,45."""
    forbidden = re.compile(r"\b0\.(33|40|45)\b")
    offenders = []
    for path in APP_DIR.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if forbidden.search(line):
                offenders.append(f"{path.relative_to(PROJECT_ROOT)}:{number}: {line.strip()}")
    assert offenders == [], "Seuils codés en dur :\n" + "\n".join(offenders)


# ---------------------------------------------------------------------------
# 6. Profil de revenu et scénarios de choc (information seulement)
# ---------------------------------------------------------------------------
def test_profil_de_revenu_depuis_l_emploi():
    from app.services.decision_engine import affordability_profile

    salarie = SimpleNamespace(employment_status="salarie_prive", convention_employeur=False)
    fonctionnaire = SimpleNamespace(employment_status="fonctionnaire", convention_employeur=False)
    independant = SimpleNamespace(employment_status="independant", convention_employeur=False)
    informel = SimpleNamespace(employment_status="travailleur_informel", convention_employeur=False)
    convention = SimpleNamespace(employment_status="salarie_prive", convention_employeur=True)
    inconnu = SimpleNamespace(employment_status="etudiant", convention_employeur=False)

    assert affordability_profile(salarie) == "salarie"
    assert affordability_profile(fonctionnaire) == "salarie"
    assert affordability_profile(independant) == "indépendant"
    assert affordability_profile(informel) == "indépendant"
    assert affordability_profile(convention) == "convention_employeur"
    assert affordability_profile(inconnu) is None


def test_les_quatre_scenarios_de_choc_sont_produits():
    scenarios = run_stress_scenarios(
        retained_income_fcfa=Decimal("200000"),
        fixed_charges_fcfa=Decimal("0"),
        existing_monthly_debt_fcfa=Decimal("0"),
        requested_amount_fcfa=Decimal("1500000"),
        proposed_rate_percent=Decimal("10"),
        duration_months=24,
        insurance_fcfa=Decimal("0"),
        rules=SALARIE,
        dependents_count=0,
    )

    assert [s["scenario_type"] for s in scenarios] == [
        "normal",
        "baisse_revenu_10",
        "baisse_revenu_20",
        "hausse_charges_10",
    ]
    assert all(isinstance(s["passes_scenario"], bool) for s in scenarios)
    assert scenarios[0]["stressed_disposable_income_fcfa"] > scenarios[2]["stressed_disposable_income_fcfa"]


def test_un_choc_qui_echoue_ne_change_pas_la_decision_principale():
    capacite = _capacite()
    scenarios = run_stress_scenarios(
        retained_income_fcfa=capacite.revenu_retenu_fcfa,
        fixed_charges_fcfa=Decimal("0"),
        existing_monthly_debt_fcfa=Decimal("0"),
        requested_amount_fcfa=Decimal("1500000"),
        proposed_rate_percent=Decimal("10"),
        duration_months=24,
        insurance_fcfa=Decimal("0"),
        rules=SALARIE,
        dependents_count=0,
    )
    assert capacite.meets_affordability_condition is True
    assert any(s["passes_scenario"] is False for s in scenarios)


# ---------------------------------------------------------------------------
# 7. Parcours HTTP : le moteur fournit bien le segment et les chocs
# ---------------------------------------------------------------------------
def test_parcours_http_expose_le_segment_et_les_chocs(client, accounts):
    """Le cas de référence, appelé comme le fait le moteur de décision."""
    import uuid

    from conftest import loan_payload, login, person_payload

    headers = login(client, accounts["analyst_a"])
    suffix = uuid.uuid4().hex[:8]
    payload = person_payload(suffix)
    payload["income"] = {"monthly_income_fcfa": "200000"}
    payload["expenses"] = {"rent_fcfa": "0", "food_fcfa": "0", "transport_fcfa": "0"}
    payload["household"] = {
        "marital_status": "celibataire",
        "children_count": 0,
        "dependents_count": 0,
        "household_size": 1,
        "household_charges_fcfa": 0,
    }
    customer = client.post("/customers", json=payload, headers=headers)
    assert customer.status_code == 201, customer.text

    response = client.post(
        "/loans",
        json=loan_payload(
            customer.json()["id"], amount="1500000", duration=24, rate="10.0"
        ),
        headers=headers,
    )
    assert response.status_code in (200, 201), response.text
    body = response.json()
    affordability = body["affordability"]

    assert affordability["segment"] == "salarie"
    assert affordability["dti_ratio"] == 0.3461
    assert affordability["data_complete"] is True
    assert affordability["meets_affordability_condition"] is True
    assert affordability["minimum_living_fcfa"] == 70000
    assert affordability["remaining_living_amount_fcfa"] >= 70000
    assert [s["scenario_type"] for s in body["stress_scenarios"]] == [
        "normal", "baisse_revenu_10", "baisse_revenu_20", "hausse_charges_10",
    ]
    # L'identité n'est pas encore vérifiée dans ce jeu de test : le moteur
    # recommande une revue KYC, jamais une approbation. La capacité, elle, est
    # bien conforme et c'est l'objet de ce contrôle.
    assert body["decision_status"] == "kyc_incomplete"
