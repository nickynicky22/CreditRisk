"""LOT 3B — Personnes morales : ratios et règles.

Les valeurs attendues sont calculées à la main dans ce fichier, à partir des
montants saisis et de la formule écrite en commentaire. Aucun attendu n'est
recopié d'un résultat du service.

Vérifications :
  1. Deux entreprises fictives : ratios calculés, règles contrôlées, alertes.
  2. Conventions A/B étiquetées (DSCR EBE ou CAF, BFR clôture ou moyen,
     croissance CAGR ou variation simple, liquidité avec ou sans stocks,
     garanties toutes ou rang 1).
  3. Cas limites : EBE nul, EBE négatif, annuité nulle, exercice N-2 manquant.
  4. Une donnée absente rend le ratio non calculable ; elle n'est jamais 0.
  5. Les seuils viennent du référentiel versionné, pas du code.
  6. Aucun score unique ni probabilité de défaut dans le résultat.
"""
import copy
import json
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

from app.models import BusinessFinancials, Collateral, CompanyCommitment, CompanyTopClient
from app.services.business_analysis import compute_business_analysis
from app.services.business_referential import load_referential

ANALYSIS_DATE = date(2026, 11, 4)
REFERENTIAL = load_referential()


def _financial(year: int, revenue, ebitda, ebit, depreciation, net_income,
               equity, total_assets, financial_debt, cash, inventory,
               receivables, supplier_debt):
    return BusinessFinancials(
        fiscal_year=year,
        closing_date=date(year, 12, 31),
        revenue_fcfa=Decimal(str(revenue)),
        ebitda_fcfa=Decimal(str(ebitda)),
        ebit_fcfa=Decimal(str(ebit)),
        depreciation_amortization_fcfa=Decimal(str(depreciation)),
        financial_charges_fcfa=Decimal("20000000"),
        net_income_fcfa=Decimal(str(net_income)),
        equity_fcfa=Decimal(str(equity)),
        total_assets_fcfa=Decimal(str(total_assets)),
        financial_debt_fcfa=Decimal(str(financial_debt)),
        cash_fcfa=Decimal(str(cash)),
        inventory_fcfa=Decimal(str(inventory)),
        accounts_receivable_fcfa=Decimal(str(receivables)),
        supplier_debt_fcfa=Decimal(str(supplier_debt)),
        certification_status="certifie_sans_reserve",
        data_source="liasse_fiscale_syscohada",
    )


def _company_one():
    """SOTRACI Distribution — commerce, endettement modéré, clients concentrés."""
    customer = SimpleNamespace(
        id=uuid.uuid4(),
        client_type="personne_morale",
        company_name="SOTRACI Distribution",
        incorporation_date=date(2018, 6, 15),
    )
    financials = [
        # CA 2025 = 1 200 000 000 ; CA 2024 = 1 100 000 000 ; CA 2023 = 1 000 000 000
        _financial(2025, "1200000000", "150000000", "90000000", "60000000", "40000000",
                   "300000000", "1000000000", "400000000", "50000000",
                   "200000000", "250000000", "300000000"),
        _financial(2024, "1100000000", "140000000", "85000000", "55000000", "38000000",
                   "280000000", "950000000", "390000000", "45000000",
                   "180000000", "230000000", "280000000"),
        _financial(2023, "1000000000", "130000000", "80000000", "50000000", "35000000",
                   "260000000", "900000000", "380000000", "40000000",
                   "170000000", "210000000", "260000000"),
    ]
    commitments = [
        # 2 000 000 FCFA par mois => annuité existante = 24 000 000 / an
        CompanyCommitment(
            creditor_name="Banque A", commitment_type="credit_moyen_terme",
            outstanding_balance_fcfa=Decimal("15000000"),
            installment_amount_fcfa=Decimal("2000000"),
            maturity_date=date(2028, 12, 31),
        ),
    ]
    top_clients = [
        CompanyTopClient(fiscal_year=2025, client_rank=1, client_name="Client 1",
                         revenue_share_percent=Decimal("40.00")),
        CompanyTopClient(fiscal_year=2025, client_rank=2, client_name="Client 2",
                         revenue_share_percent=Decimal("15.00")),
        CompanyTopClient(fiscal_year=2025, client_rank=3, client_name="Client 3",
                         revenue_share_percent=Decimal("10.00")),
    ]
    collaterals = [
        # 80 000 000 × 75 % = 60 000 000
        Collateral(collateral_type="hypotheque", estimated_value_fcfa=Decimal("80000000"),
                   retention_rate_percent=Decimal("75.00"), lien_rank=1,
                   valuation_date=date(2026, 1, 15)),
        # 30 000 000 × 50 % = 15 000 000, rang 2
        Collateral(collateral_type="gage_stocks", estimated_value_fcfa=Decimal("30000000"),
                   retention_rate_percent=Decimal("50.00"), lien_rank=2,
                   valuation_date=date(2026, 1, 15)),
    ]
    return customer, financials, commitments, top_clients, collaterals


def _company_two():
    """IVOIRETECH Services — services, fort levier, trésorerie faible."""
    customer = SimpleNamespace(
        id=uuid.uuid4(),
        client_type="personne_morale",
        company_name="IVOIRETECH Services",
        incorporation_date=date(2021, 1, 10),
    )
    financials = [
        # CA 2025 = 500 000 000 ; CA 2024 = 450 000 000 ; CA 2023 = 400 000 000
        _financial(2025, "500000000", "40000000", "30000000", "10000000", "20000000",
                   "100000000", "250000000", "300000000", "20000000",
                   "0", "60000000", "50000000"),
        _financial(2024, "450000000", "38000000", "29000000", "9000000", "19000000",
                   "90000000", "240000000", "290000000", "18000000",
                   "0", "55000000", "48000000"),
        _financial(2023, "400000000", "36000000", "28000000", "8000000", "18000000",
                   "80000000", "230000000", "280000000", "15000000",
                   "0", "50000000", "45000000"),
    ]
    commitments = [
        # 1 000 000 FCFA par mois => annuité existante = 12 000 000 / an
        CompanyCommitment(
            creditor_name="Banque B", commitment_type="credit_moyen_terme",
            outstanding_balance_fcfa=Decimal("9000000"),
            installment_amount_fcfa=Decimal("1000000"),
            maturity_date=date(2027, 6, 30),
        ),
    ]
    top_clients = [
        CompanyTopClient(fiscal_year=2025, client_rank=1, client_name="Client 1",
                         revenue_share_percent=Decimal("30.00")),
        CompanyTopClient(fiscal_year=2025, client_rank=2, client_name="Client 2",
                         revenue_share_percent=Decimal("20.00")),
        CompanyTopClient(fiscal_year=2025, client_rank=3, client_name="Client 3",
                         revenue_share_percent=Decimal("10.00")),
    ]
    collaterals = [
        # 25 000 000 × 80 % = 20 000 000
        Collateral(collateral_type="nantissement", estimated_value_fcfa=Decimal("25000000"),
                   retention_rate_percent=Decimal("80.00"), lien_rank=1,
                   valuation_date=date(2026, 2, 1)),
    ]
    return customer, financials, commitments, top_clients, collaterals


def _analyse(customer, financials, commitments, top_clients, collaterals, *,
             amount="100000000", duration=36, rate="8.00", insurance="0",
             referential=REFERENTIAL):
    return compute_business_analysis(
        customer=customer,
        financials=financials,
        commitments=commitments,
        top_clients=top_clients,
        collaterals=collaterals,
        requested_amount_fcfa=Decimal(amount) if amount is not None else None,
        duration_months=duration,
        proposed_rate_percent=Decimal(rate) if rate is not None else None,
        insurance_fcfa=Decimal(insurance) if insurance is not None else None,
        analysis_date=ANALYSIS_DATE,
        referential=referential,
    )


def _rule(result, code):
    return next(item for item in result["rules"] if item["code"] == code)


def _patched(row, **changes):
    clone = copy.copy(row)
    for key, value in changes.items():
        setattr(clone, key, value)
    return clone


# ---------------------------------------------------------------------------
# Entreprise 1 — SOTRACI Distribution
# ---------------------------------------------------------------------------
def test_entreprise_un_ratios_calcules_a_la_main():
    customer, financials, commitments, top_clients, collaterals = _company_one()
    result = _analyse(customer, financials, commitments, top_clients, collaterals)

    # Annuité nouvelle : 100 000 000 à 8 % sur 36 mois = 3 136 363,55 / mois
    # (formule d'annuité constante), soit 37 603 638,60 / an.
    # Annuité totale = 24 000 000 + 37 603 638,60 = 61 603 638,60.
    # DSCR A = 150 000 000 / 61 603 638,60 = 2,4349
    # DSCR B = (40 000 000 + 60 000 000) / 61 603 638,60 = 1,6233
    dscr = result["ratios"]["dscr"]
    assert dscr["convention"] == "A"
    assert dscr["value"] == "2.4349"
    assert dscr["variants"]["A"]["value"] == "2.4349"
    assert dscr["variants"]["B"]["value"] == "1.6233"

    # (400 000 000 − 50 000 000) / 150 000 000 = 2,3333
    assert result["ratios"]["net_debt_to_ebitda"]["value"] == "2.3333"
    assert result["ratios"]["net_debt_to_ebitda"]["unit"] == "ratio"

    # 300 000 000 / 1 000 000 000 = 30,00 %
    assert result["ratios"]["equity_to_total_assets"]["value"] == "30.00"

    # BFR 2025 = 200 000 000 + 250 000 000 − 300 000 000 = 150 000 000
    # A : 150 000 000 / 1 200 000 000 × 360 = 45,00 jours
    # BFR 2024 = 180 000 000 + 230 000 000 − 280 000 000 = 130 000 000
    # B : ((150 + 130) / 2) / 1 200 000 000 × 360 = 42,00 jours
    bfr = result["ratios"]["working_capital_days"]
    assert bfr["variants"]["A"]["value"] == "45.00"
    assert bfr["variants"]["B"]["value"] == "42.00"

    # CAGR = (1 200 / 1 000)^(1/2) − 1 = 9,54 %
    # Variation simple = (1 200 − 1 000) / 1 000 = 20,00 %
    growth = result["ratios"]["revenue_growth"]
    assert growth["variants"]["A"]["value"] == "9.54"
    assert growth["variants"]["B"]["value"] == "20.00"

    # 90 000 000 / 1 200 000 000 = 7,50 %
    assert result["ratios"]["operating_margin"]["value"] == "7.50"

    # A : (200 + 250 + 50) / 300 = 1,6667 ; B : (250 + 50) / 300 = 1,0000
    liquidity = result["ratios"]["current_ratio"]
    assert liquidity["variants"]["A"]["value"] == "1.6667"
    assert liquidity["variants"]["B"]["value"] == "1.0000"

    # 40 % + 15 % + 10 % = 65,00 %
    assert result["ratios"]["client_concentration"]["value"] == "65.00"

    # A : (80 × 75 % + 30 × 50 %) / 100 = 75 / 100 = 0,7500
    # B (rang 1 seulement) : 80 × 75 % / 100 = 0,6000
    coverage = result["ratios"]["collateral_coverage"]
    assert coverage["variants"]["A"]["value"] == "0.7500"
    assert coverage["variants"]["B"]["value"] == "0.6000"

    # 15/06/2018 → 04/11/2026 = 100 mois entiers
    assert result["ratios"]["company_age"]["value"] == "100"


def test_entreprise_un_regles_et_alertes():
    customer, financials, commitments, top_clients, collaterals = _company_one()
    result = _analyse(customer, financials, commitments, top_clients, collaterals)

    assert _rule(result, "DSCR_MIN")["status"] == "satisfaite"
    assert _rule(result, "DSCR_MIN")["threshold"] == "1.25"
    assert _rule(result, "DSCR_MIN")["variants"]["B"]["status"] == "satisfaite"
    assert _rule(result, "DETTE_NETTE_EBITDA_MAX")["status"] == "satisfaite"
    assert _rule(result, "FONDS_PROPRES_BILAN_MIN")["status"] == "satisfaite"
    # 65 % > 50 % : la règle bloquante échoue.
    assert _rule(result, "CONCENTRATION_CLIENTS_MAX")["status"] == "non_satisfaite"
    assert _rule(result, "ANCIENNETE_MIN_MOIS")["status"] == "satisfaite"
    assert result["overall_status"] == "non_conforme"

    alert_codes = {alert["code"] for alert in result["alerts"]}
    assert "RULE_CONCENTRATION_CLIENTS_MAX" in alert_codes
    # Le résultat ne contient aucun score ni probabilité de défaut.
    assert "score" not in result
    assert "pd" not in result
    assert result["score_notice"]
    assert all(rule["referential_version"] == "PM-2026.1" for rule in result["rules"])


# ---------------------------------------------------------------------------
# Entreprise 2 — IVOIRETECH Services
# ---------------------------------------------------------------------------
def test_entreprise_deux_ratios_et_regles():
    customer, financials, commitments, top_clients, collaterals = _company_two()
    result = _analyse(customer, financials, commitments, top_clients, collaterals,
                      amount="50000000", duration=24, rate="10.00")

    # Annuité nouvelle : 50 000 000 à 10 % sur 24 mois = 2 307 246,32 / mois,
    # soit 27 686 955,84 / an. Annuité totale = 12 000 000 + 27 686 955,84
    # = 39 686 955,84.
    # DSCR A = 40 000 000 / 39 686 955,84 = 1,0079
    # DSCR B = (20 000 000 + 10 000 000) / 39 686 955,84 = 0,7559
    dscr = result["ratios"]["dscr"]
    assert dscr["variants"]["A"]["value"] == "1.0079"
    assert dscr["variants"]["B"]["value"] == "0.7559"
    assert _rule(result, "DSCR_MIN")["status"] == "non_satisfaite"

    # (300 000 000 − 20 000 000) / 40 000 000 = 7,0000 > 4
    assert result["ratios"]["net_debt_to_ebitda"]["value"] == "7.0000"
    assert _rule(result, "DETTE_NETTE_EBITDA_MAX")["status"] == "non_satisfaite"

    # 100 000 000 / 250 000 000 = 40,00 %
    assert result["ratios"]["equity_to_total_assets"]["value"] == "40.00"

    # BFR 2025 = 0 + 60 − 50 = 10 000 000 ; 10 / 500 × 360 = 7,20 jours
    # BFR 2024 = 0 + 55 − 48 = 7 000 000 ; ((10 + 7) / 2) / 500 × 360 = 6,12
    assert result["ratios"]["working_capital_days"]["variants"]["A"]["value"] == "7.20"
    assert result["ratios"]["working_capital_days"]["variants"]["B"]["value"] == "6.12"

    # CAGR = (500 / 400)^(1/2) − 1 = 11,80 % ; variation simple = 25,00 %
    assert result["ratios"]["revenue_growth"]["variants"]["A"]["value"] == "11.80"
    assert result["ratios"]["revenue_growth"]["variants"]["B"]["value"] == "25.00"

    # 30 000 000 / 500 000 000 = 6,00 %
    assert result["ratios"]["operating_margin"]["value"] == "6.00"

    # (0 + 60 + 20) / 50 = 1,6000 ; les deux conventions coïncident (pas de stock)
    assert result["ratios"]["current_ratio"]["variants"]["A"]["value"] == "1.6000"
    assert result["ratios"]["current_ratio"]["variants"]["B"]["value"] == "1.6000"

    # 30 % + 20 % + 10 % = 60,00 % > 50 %
    assert result["ratios"]["client_concentration"]["value"] == "60.00"
    assert _rule(result, "CONCENTRATION_CLIENTS_MAX")["status"] == "non_satisfaite"

    # 25 000 000 × 80 % / 50 000 000 = 0,4000
    assert result["ratios"]["collateral_coverage"]["value"] == "0.4000"

    # 10/01/2021 → 04/11/2026 = 69 mois entiers
    assert result["ratios"]["company_age"]["value"] == "69"
    assert _rule(result, "ANCIENNETE_MIN_MOIS")["status"] == "satisfaite"

    assert result["overall_status"] == "non_conforme"
    # La CAF ne couvre pas le service alors que l'EBE le couvre à peine.
    assert "DSCR_CONVENTIONS_DIVERGENTES" in {alert["code"] for alert in result["alerts"]}


# ---------------------------------------------------------------------------
# Cas limites
# ---------------------------------------------------------------------------
def test_ebitda_nul_rend_le_levier_non_calculable():
    customer, financials, commitments, top_clients, collaterals = _company_one()
    financials = [_patched(financials[0], ebitda_fcfa=Decimal("0"))] + financials[1:]
    result = _analyse(customer, financials, commitments, top_clients, collaterals)

    ratio = result["ratios"]["net_debt_to_ebitda"]
    assert ratio["status"] == "non_calculable"
    assert ratio["value"] is None
    assert "EBITDA nul" in ratio["reason"]
    assert _rule(result, "DETTE_NETTE_EBITDA_MAX")["status"] == "non_evaluable"
    assert "EBITDA_NON_POSITIF" in {alert["code"] for alert in result["alerts"]}


def test_ebitda_negatif_rend_le_levier_non_calculable():
    customer, financials, commitments, top_clients, collaterals = _company_one()
    financials = [_patched(financials[0], ebitda_fcfa=Decimal("-5000000"))] + financials[1:]
    result = _analyse(customer, financials, commitments, top_clients, collaterals)

    ratio = result["ratios"]["net_debt_to_ebitda"]
    assert ratio["status"] == "non_calculable"
    assert ratio["value"] is None
    assert _rule(result, "DETTE_NETTE_EBITDA_MAX")["status"] == "non_evaluable"


def test_annuite_nulle_rend_le_dscr_non_calculable():
    customer, financials, _, top_clients, collaterals = _company_one()
    result = _analyse(customer, financials, [], top_clients, collaterals,
                      amount=None, duration=None, rate=None)

    dscr = result["ratios"]["dscr"]
    assert dscr["status"] == "non_calculable"
    assert dscr["value"] is None
    assert "annuité totale nulle" in dscr["reason"]
    assert _rule(result, "DSCR_MIN")["status"] == "non_evaluable"
    assert "company_commitments" in {item["code"] for item in result["missing_data"]}


def test_exercice_n_moins_deux_manquant():
    customer, financials, commitments, top_clients, collaterals = _company_one()
    result = _analyse(customer, financials[:2], commitments, top_clients, collaterals)

    growth = result["ratios"]["revenue_growth"]
    assert growth["status"] == "non_calculable"
    assert growth["variants"]["A"]["value"] is None
    assert growth["variants"]["B"]["value"] is None
    assert "financials.2023" in {item["code"] for item in result["missing_data"]}


def test_donnee_absente_jamais_remplacee_par_zero():
    customer, financials, commitments, top_clients, collaterals = _company_one()
    financials = [
        _patched(financials[0], supplier_debt_fcfa=None, inventory_fcfa=None),
        financials[1],
        financials[2],
    ]
    result = _analyse(customer, financials, commitments, top_clients, collaterals)

    assert result["ratios"]["working_capital_days"]["status"] == "non_calculable"
    assert result["ratios"]["working_capital_days"]["value"] is None
    assert result["ratios"]["current_ratio"]["status"] == "non_calculable"
    codes = {item["code"] for item in result["missing_data"]}
    assert "financials.2025.supplier_debt_fcfa" in codes
    assert "financials.2025.inventory_fcfa" in codes


def test_concentration_partielle_ne_conclut_pas_si_sous_le_seuil():
    customer, financials, commitments, top_clients, collaterals = _company_one()
    top_clients = [
        CompanyTopClient(fiscal_year=2025, client_rank=1, client_name="Client 1",
                         revenue_share_percent=Decimal("10.00")),
        CompanyTopClient(fiscal_year=2025, client_rank=2, client_name="Client 2",
                         revenue_share_percent=Decimal("5.00")),
    ]
    result = _analyse(customer, financials, commitments, top_clients, collaterals)

    assert result["ratios"]["client_concentration"]["status"] == "partiel"
    assert result["ratios"]["client_concentration"]["value"] == "15.00"
    # 15 % est une borne inférieure : on ne peut pas affirmer que le seuil de
    # 50 % est respecté, donc la règle n'est pas déclarée satisfaite.
    assert _rule(result, "CONCENTRATION_CLIENTS_MAX")["status"] == "non_evaluable"
    assert "CONCENTRATION_PARTIELLE" in {alert["code"] for alert in result["alerts"]}


def test_concentration_partielle_deja_au_dessus_du_seuil_echoue():
    customer, financials, commitments, top_clients, collaterals = _company_one()
    top_clients = [
        CompanyTopClient(fiscal_year=2025, client_rank=1, client_name="Client 1",
                         revenue_share_percent=Decimal("40.00")),
        CompanyTopClient(fiscal_year=2025, client_rank=2, client_name="Client 2",
                         revenue_share_percent=Decimal("15.00")),
    ]
    result = _analyse(customer, financials, commitments, top_clients, collaterals)

    # 55 % est déjà au-dessus de 50 % : inutile de connaître le troisième client.
    assert _rule(result, "CONCENTRATION_CLIENTS_MAX")["status"] == "non_satisfaite"


# ---------------------------------------------------------------------------
# Référentiel versionné
# ---------------------------------------------------------------------------
def test_les_seuils_viennent_du_referentiel_pas_du_code(tmp_path: Path):
    default_path = (
        Path(__file__).resolve().parents[1]
        / "app" / "referentiel" / "business_rules_pm_2026_1.json"
    )
    payload = json.loads(default_path.read_text(encoding="utf-8"))
    for rule in payload["regles"]:
        if rule["code"] == "DSCR_MIN":
            rule["seuil"] = "3.00"
    payload["code"] = "PM-TEST-SEUIL-3"
    custom_path = tmp_path / "business_rules_test.json"
    custom_path.write_text(json.dumps(payload), encoding="utf-8")

    customer, financials, commitments, top_clients, collaterals = _company_one()
    result = _analyse(customer, financials, commitments, top_clients, collaterals,
                      referential=load_referential(custom_path))

    # Le DSCR calculé reste 2,4349 : avec un seuil de 3,00 il échoue, alors
    # qu'il satisfait le seuil de 1,25 du référentiel livré. Le code ne porte
    # donc aucun seuil.
    assert result["ratios"]["dscr"]["value"] == "2.4349"
    rule = _rule(result, "DSCR_MIN")
    assert rule["threshold"] == "3.00"
    assert rule["status"] == "non_satisfaite"
    assert rule["referential_version"] == "PM-TEST-SEUIL-3"
    assert result["referential"]["code"] == "PM-TEST-SEUIL-3"
    assert len(result["referential"]["checksum_sha256"]) == 64
