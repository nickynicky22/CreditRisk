"""LOT 2B — éligibilité des personnes physiques : un cas par critère, aux bornes.

Les tests appellent le service avec des objets simples : aucun accès base n'est
nécessaire pour vérifier les seuils, qui viennent du référentiel JSON.
"""
from datetime import date, timedelta
from types import SimpleNamespace

from app.services.eligibility import evaluate_eligibility


TODAY = date(2026, 11, 11)


def _customer(**kwargs):
    values = {
        "date_of_birth": date(1990, 1, 1),
        "nationality": "Ivoirienne",
        "residence_permit_expiry_date": None,
    }
    values.update(kwargs)
    return SimpleNamespace(**values)


def _employment(**kwargs):
    values = {
        "employment_status": "salarie_prive",
        "contract_type": "CDI",
        "total_seniority_months": 48,
        "salary_domiciled_months": 12,
        "contract_end_date": None,
    }
    values.update(kwargs)
    return SimpleNamespace(**values)


def _application(**kwargs):
    values = {
        "requested_amount_fcfa": 2_000_000,
        "duration_months": 24,
        "loan_purpose": "consommation_courante",
    }
    values.update(kwargs)
    return SimpleNamespace(**values)


def _loan_type(**kwargs):
    values = {"min_amount_fcfa": 100_000, "max_amount_fcfa": 10_000_000, "max_duration_months": 84}
    values.update(kwargs)
    return SimpleNamespace(**values)


def _evaluate(customer=None, employment=None, application=None, **kwargs):
    return evaluate_eligibility(
        customer=customer or _customer(),
        application=application or _application(),
        employment=employment if employment is not None else _employment(),
        income=kwargs.pop("income", SimpleNamespace(monthly_income_fcfa=750_000)),
        loans=kwargs.pop("loans", []),
        liabilities=kwargs.pop("liabilities", []),
        loan_type=kwargs.pop("loan_type", _loan_type()),
        today=TODAY,
        **kwargs,
    )


def _codes(result):
    return {c.code: c.passed for c in result.checks}


def test_age_minimum_20_ans_refuse_21_ans_accepte():
    twenty = _evaluate(customer=_customer(date_of_birth=date(2006, 11, 12)))
    twenty_one = _evaluate(customer=_customer(date_of_birth=date(2005, 11, 11)))
    assert _codes(twenty)["AGE_MIN"] is False
    assert _codes(twenty_one)["AGE_MIN"] is True


def test_age_maximum_62_ans_et_fin_avant_65_ans():
    too_old = _evaluate(customer=_customer(date_of_birth=date(1963, 1, 1)))
    end_after_65 = _evaluate(
        customer=_customer(date_of_birth=date(1965, 1, 1)),
        application=_application(duration_months=60),
    )
    ok = _evaluate(
        customer=_customer(date_of_birth=date(1965, 1, 1)),
        application=_application(duration_months=24),
    )
    assert _codes(too_old)["AGE_MAX"] is False
    assert _codes(end_after_65)["AGE_MAX"] is False
    assert _codes(ok)["AGE_MAX"] is True


def test_salaire_domicilie_2_mois_refuse_3_mois_accepte():
    two = _evaluate(employment=_employment(salary_domiciled_months=2))
    three = _evaluate(employment=_employment(salary_domiciled_months=3))
    assert _codes(two)["SALAIRE_DOMICILIÉ_3MOIS"] is False
    assert _codes(three)["SALAIRE_DOMICILIÉ_3MOIS"] is True


def test_anciennete_cdi_11_mois_refusee_12_mois_acceptee():
    eleven = _evaluate(employment=_employment(total_seniority_months=11))
    twelve = _evaluate(employment=_employment(total_seniority_months=12))
    assert _codes(eleven)["ANCIENNETE_CDI_12MOIS"] is False
    assert _codes(twelve)["ANCIENNETE_CDI_12MOIS"] is True


def test_anciennete_fonctionnaire_6_mois():
    five = _evaluate(employment=_employment(employment_status="fonctionnaire", total_seniority_months=5))
    six = _evaluate(employment=_employment(employment_status="fonctionnaire", total_seniority_months=6))
    assert _codes(five)["ANCIENNETE_FONCTIONNAIRE_6MOIS"] is False
    assert _codes(six)["ANCIENNETE_FONCTIONNAIRE_6MOIS"] is True


def test_independant_36_mois_d_activite():
    thirty_five = _evaluate(employment=_employment(employment_status="independant", total_seniority_months=35))
    thirty_six = _evaluate(employment=_employment(employment_status="independant", total_seniority_months=36))
    assert _codes(thirty_five)["ANCIENNETE_INDEPENDANT_36MOIS"] is False
    assert _codes(thirty_six)["ANCIENNETE_INDEPENDANT_36MOIS"] is True


def test_cdd_doit_couvrir_la_duree_du_pret():
    short = _evaluate(
        employment=_employment(contract_type="CDD", contract_end_date=TODAY + timedelta(days=365)),
        application=_application(duration_months=24),
    )
    long = _evaluate(
        employment=_employment(contract_type="CDD", contract_end_date=TODAY + timedelta(days=365 * 3)),
        application=_application(duration_months=24),
    )
    assert _codes(short)["CDD_COVERAGE_PRET"] is False
    assert _codes(long)["CDD_COVERAGE_PRET"] is True


def test_etranger_sans_titre_valable_refuse():
    expired = _evaluate(
        customer=_customer(nationality="Malienne", residence_permit_expiry_date=TODAY + timedelta(days=30)),
    )
    valid = _evaluate(
        customer=_customer(nationality="Malienne", residence_permit_expiry_date=TODAY + timedelta(days=365 * 3)),
    )
    assert _codes(expired)["TITRE_SEJOUR_VALIDITE"] is False
    assert _codes(valid)["TITRE_SEJOUR_VALIDITE"] is True


def test_defaut_90_jours_non_regularise_bloque_mais_regularise_non():
    unresolved = SimpleNamespace(days_late_current=95, fully_repaid=False, status="actif")
    regularized = SimpleNamespace(days_late_current=95, fully_repaid=True, status="cloture")
    assert _codes(_evaluate(loans=[unresolved]))["DEFAUT_PAIEMENT_90J"] is False
    assert _codes(_evaluate(loans=[regularized]))["DEFAUT_PAIEMENT_90J"] is True


def test_retard_inferieur_a_30_jours_non_redhibitoire():
    late = SimpleNamespace(days_late_current=20, fully_repaid=False, status="actif")
    result = _evaluate(loans=[late])
    assert _codes(result)["DEFAUT_PAIEMENT_90J"] is True
    check = next(c for c in result.checks if c.code.startswith("RETARD_<30"))
    assert check.passed is True and check.blocking is False


def test_trois_credits_acceptes_quatre_refuses_sauf_regroupement():
    active = [SimpleNamespace(status="actif", fully_repaid=False, days_late_current=0) for _ in range(4)]
    assert _codes(_evaluate(loans=active[:3]))["ENGAGEMENT_MAX_3"] is True
    assert _codes(_evaluate(loans=active))["ENGAGEMENT_MAX_3"] is False
    consolidation = _evaluate(loans=active, application=_application(loan_purpose="consolidation_dettes"))
    assert _codes(consolidation)["ENGAGEMENT_MAX_3"] is True


def test_montant_hors_plage_du_produit_refuse():
    result = _evaluate(
        application=_application(requested_amount_fcfa=12_000_000),
        loan_type=_loan_type(max_amount_fcfa=10_000_000),
    )
    assert _codes(result)["PRODUIT_PLAGE"] is False


def test_donnee_manquante_signalee_et_dossier_non_complet():
    result = _evaluate(income=None)
    assert "income" in result.missing
    assert result.complete is False


def test_les_seuils_viennent_du_referentiel_json():
    from app.services.eligibility import load_individual_rules

    rules = load_individual_rules()
    assert rules["AGE_MIN"]["seuil"] == "21"
    assert rules["AGE_MAX"]["seuil"] == "62"
    assert rules["ENGAGEMENT_MAX_3"]["seuil"] == "3"
