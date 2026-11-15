"""
LOT 2.A / B / C — Taux effectif global, précision et tests indépendants.

Convention provisoire (à valider par la banque) :
  * i est le taux périodique MENSUEL ;
  * TEG = (1 + i)^12 − 1 ;
  * le montant net mis à disposition = capital − frais payés à l'origine
    (frais de dossier + commissions + autres frais) ;
  * chaque échéance porte l'amortissement du capital au taux nominal PLUS
    l'assurance périodique (primes réparties à parts égales sur la durée) ;
  * tous les montants sont en FCFA entiers, la dernière échéance absorbe l'écart
    d'arrondi.

Les valeurs attendues ne sont pas recopiées du code : elles sont recalculées
ici par une méthode différente (Newton en virgule flottante sur les flux réels),
ou par une formule fermée documentée.
"""
import math
import uuid

import pytest

from conftest import login, loan_payload, person_payload


def _headers(client, accounts):
    return login(client, accounts["analyst_a"])


def _customer(client, headers):
    response = client.post("/customers", json=person_payload(uuid.uuid4().hex[:8]), headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def _loan(client, headers, customer_id, **kwargs):
    return client.post("/loans", json=loan_payload(customer_id, **kwargs), headers=headers)


# ---------------------------------------------------------------------------
# Outils de vérification indépendants (ni Decimal, ni dichotomie)
# ---------------------------------------------------------------------------
def _echeancier_independant(capital, taux_annuel, duree, assurance=0, frais=0):
    """Échéancier reconstruit à partir de la formule d'annuité, en flottants."""
    r = float(taux_annuel) / 100 / 12
    mensualite = capital / duree if r == 0 else capital * r / (1 - (1 + r) ** -duree)
    entiere = round(mensualite)
    flux = [entiere] * (duree - 1)
    flux.append(round(mensualite * duree - entiere * (duree - 1)))
    if assurance:
        prime = round(assurance / duree)
        flux = [f + prime for f in flux[:-1]] + [flux[-1] + (assurance - prime * (duree - 1))]
    return flux, capital - frais


def _teg_independant(net, flux):
    """TRI mensuel par Newton en flottants, puis annualisation actuarielle."""
    net = float(net)
    flux = [float(f) for f in flux]
    i = 0.01
    for _ in range(200):
        pv = sum(f / (1 + i) ** k for k, f in enumerate(flux, 1))
        dpv = sum(-k * f / (1 + i) ** (k + 1) for k, f in enumerate(flux, 1))
        suivant = i - (pv - net) / dpv
        if abs(suivant - i) < 1e-13:
            i = suivant
            break
        i = suivant
    return ((1 + i) ** 12 - 1) * 100


class TestTauxEffectifGlobal:
    def test_taux_nul_sans_frais_donne_un_teg_nul(self, client, accounts):
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        response = _loan(client, headers, customer["id"], amount="1200000", duration=12, rate="0")
        assert response.status_code == 201, response.text
        application = response.json()["application"]
        assert application["proposed_taeg_percent"] == pytest.approx(0.0, abs=0.01)
        assert application["proposed_rate_percent"] == pytest.approx(0.0)

    def test_frais_nuls_taux_12_sur_12_mois_egale_la_formule_fermee(self, client, accounts):
        """Sans frais ni assurance, TEG = (1 + 0,12/12)^12 − 1 = 12,6825 %."""
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        response = _loan(client, headers, customer["id"], amount="1000000", duration=12, rate="12")
        assert response.status_code == 201, response.text
        taeg = response.json()["application"]["proposed_taeg_percent"]
        attendu = ((1 + 0.12 / 12) ** 12 - 1) * 100
        assert taeg == pytest.approx(attendu, abs=0.02), (
            f"TEG {taeg} incohérent avec la formule fermée {attendu:.4f} %"
        )

    def test_assurance_comptee_dans_les_echeances_et_pas_deduite_du_net(self, client, accounts):
        """Une assurance de 120 000 FCFA doit renchérir le crédit : le TEG dépasse le taux nominal."""
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        response = _loan(
            client, headers, customer["id"], amount="2000000", duration=24, rate="9",
            fees_fcfa="0", insurance_fcfa="24000",
        )
        assert response.status_code == 201, response.text
        taeg = response.json()["application"]["proposed_taeg_percent"]
        flux, net = _echeancier_independant(2_000_000, 9, 24, assurance=24_000)
        attendu = _teg_independant(net, flux)
        assert taeg == pytest.approx(attendu, abs=0.1), (
            f"TEG {taeg} % ≠ calcul indépendant {attendu:.4f} % (assurance périodique)"
        )
        # 9 % nominal sur 24 mois = 9,38 % sans assurance : la prime doit renchérir le TEG.
        assert taeg > 9.4, "L'assurance périodique n'a pas été intégrée aux échéances"

    def test_frais_eleves_sous_le_plafond_calcules_independamment(self, client, accounts):
        """Des frais élevés mais licites doivent être intégrés au TEG, pas seulement au nominal."""
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        response = _loan(
            client, headers, customer["id"], amount="2000000", duration=24, rate="9",
            fees_fcfa="60000",
        )
        assert response.status_code == 201, response.text
        taeg = response.json()["application"]["proposed_taeg_percent"]
        flux, net = _echeancier_independant(2_000_000, 9, 24, frais=60_000)
        attendu = _teg_independant(net, flux)
        assert taeg == pytest.approx(attendu, abs=0.1), (
            f"TEG {taeg} % ≠ calcul indépendant {attendu:.4f} % (frais élevés)"
        )
        assert taeg > 9.4, "Les frais de dossier n'ont pas renchéri le TEG"

    def test_frais_eleves_refuses_sur_le_teg(self, client, accounts):
        """Nominal 13 % (< 14 %) mais frais portant le TEG au-delà du plafond : refus."""
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        response = _loan(
            client, headers, customer["id"], amount="2000000", duration=24, rate="13",
            fees_fcfa="150000",
        )
        assert response.status_code == 422, (
            f"Un TEG supérieur à 14 % a été accepté (statut {response.status_code})"
        )
        assert "usure" in response.json()["detail"].lower()

    def test_duree_courte(self, client, accounts):
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        response = _loan(
            client, headers, customer["id"], amount="500000", duration=3, rate="8",
            fees_fcfa="1000", commission_fcfa="500",
        )
        assert response.status_code == 201, response.text
        taeg = response.json()["application"]["proposed_taeg_percent"]
        flux, net = _echeancier_independant(500_000, 8, 3, frais=1_500)
        assert taeg == pytest.approx(_teg_independant(net, flux), abs=0.1)

    def test_duree_longue(self, client, accounts):
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        response = _loan(
            client, headers, customer["id"], amount="5000000", duration=60, rate="10",
            fees_fcfa="60000", insurance_fcfa="120000", other_fees_fcfa="15000",
        )
        assert response.status_code == 201, response.text
        taeg = response.json()["application"]["proposed_taeg_percent"]
        flux, net = _echeancier_independant(5_000_000, 10, 60, assurance=120_000, frais=75_000)
        assert taeg == pytest.approx(_teg_independant(net, flux), abs=0.1)

    def test_taux_nominal_conserve_separement(self, client, accounts):
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        body = _loan(client, headers, customer["id"], rate="12", fees_fcfa="20000").json()["application"]
        assert body["proposed_rate_percent"] == pytest.approx(12.0)
        assert body["proposed_taeg_percent"] > body["proposed_rate_percent"]

    def test_teg_calculable_meme_si_les_frais_depassent_le_capital(self, client, accounts):
        """Frais ≥ capital : le TEG n'a pas de sens économique, le dossier est refusé."""
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        response = _loan(client, headers, customer["id"], amount="100000", fees_fcfa="150000")
        assert response.status_code == 422, response.text


class TestValidationDesEntrees:
    @pytest.mark.parametrize("champ,valeur", [
        ("duration_months", 0),
        ("duration_months", -12),
        ("requested_amount_fcfa", "-1000"),
        ("proposed_rate_percent", "-1"),
        ("fees_fcfa", "-1"),
        ("commission_fcfa", "-1"),
        ("insurance_fcfa", "-1"),
        ("other_fees_fcfa", "-1"),
    ])
    def test_entrees_invalides_refusees(self, client, accounts, champ, valeur):
        headers = _headers(client, accounts)
        customer = _customer(client, headers)
        payload = loan_payload(customer["id"])
        payload[champ] = valeur
        response = client.post("/loans", json=payload, headers=headers)
        assert response.status_code == 422, (
            f"{champ}={valeur} accepté (statut {response.status_code})"
        )


class TestPrecisionDesCalculs:
    def test_le_service_leve_une_erreur_sur_une_duree_nulle(self):
        from app.services.teg import compute_teg

        with pytest.raises(ValueError):
            compute_teg(
                requested_amount_fcfa=1_000_000, duration_months=0, nominal_rate_percent=12,
                fees_fcfa=0, insurance_fcfa=0, commission_fcfa=0, other_fees_fcfa=0,
            )

    def test_le_service_leve_une_erreur_sur_un_montant_negatif(self):
        from app.services.teg import compute_teg

        with pytest.raises(ValueError):
            compute_teg(
                requested_amount_fcfa=-5, duration_months=12, nominal_rate_percent=12,
                fees_fcfa=0, insurance_fcfa=0, commission_fcfa=0, other_fees_fcfa=0,
            )

    @pytest.mark.parametrize("champ,valeur", [
        ("requested_amount_fcfa", None),
        ("duration_months", None),
        ("nominal_rate_percent", None),
        ("requested_amount_fcfa", float("nan")),
        ("nominal_rate_percent", float("inf")),
        ("duration_months", "douze"),
        ("duration_months", 12.5),
    ])
    def test_valeurs_manquantes_ou_non_finies_refusees(self, champ, valeur):
        """Une valeur absente ou non numérique ne doit jamais produire un TEG silencieux."""
        from app.services.teg import compute_teg

        params = dict(
            requested_amount_fcfa=1_000_000, duration_months=12, nominal_rate_percent=12,
            fees_fcfa=0, insurance_fcfa=0, commission_fcfa=0, other_fees_fcfa=0,
        )
        params[champ] = valeur
        with pytest.raises(ValueError):
            compute_teg(**params)

    def test_mensualite_affichee_egale_echeance_de_l_echeancier_teg(self):
        """La mensualité du DTI et l'échéance du TEG doivent être le même montant.

        L'échéancier est en FCFA entiers, la capacité en centimes : l'écart
        toléré est donc de 1 FCFA, jamais davantage.
        """
        from decimal import Decimal

        from app.services.affordability import calculate_affordability
        from app.services.business_referential import load_referential
        from app.services.teg import build_schedule

        montant, taux, duree = Decimal("1500000"), Decimal("12"), 24
        assurance = Decimal("48000")
        echeancier = build_schedule(montant, duree, taux, insurance_fcfa=assurance)
        capacite = calculate_affordability(
            monthly_income_fcfa=Decimal("480000"),
            fixed_charges_fcfa=Decimal("170000"),
            existing_monthly_debt_fcfa=Decimal("0"),
            requested_amount_fcfa=montant,
            proposed_rate_percent=taux,
            duration_months=duree,
            insurance_fcfa=assurance,
            rules=load_referential().segment("salarie"),
            dependents_count=0,
        )
        ecart = abs(Decimal(echeancier.installments[0]) - capacite.new_installment_fcfa)
        assert ecart <= 1, f"mensualité {capacite.new_installment_fcfa} ≠ échéance TEG {echeancier.installments[0]}"

    def test_l_assurance_augmente_le_taux_d_endettement(self):
        """Sans assurance incluse, le DTI serait sous-estimé du coût réel du crédit."""
        from decimal import Decimal

        from app.services.affordability import calculate_affordability
        from app.services.business_referential import load_referential

        commun = dict(
            monthly_income_fcfa=Decimal("480000"),
            fixed_charges_fcfa=Decimal("170000"),
            existing_monthly_debt_fcfa=Decimal("0"),
            requested_amount_fcfa=Decimal("1500000"),
            proposed_rate_percent=Decimal("12"),
            duration_months=24,
            rules=load_referential().segment("salarie"),
            dependents_count=0,
        )
        sans = calculate_affordability(**commun)
        avec = calculate_affordability(**commun, insurance_fcfa=Decimal("48000"))

        assert avec.new_installment_fcfa == sans.new_installment_fcfa + Decimal("2000")
        assert avec.dti_ratio > sans.dti_ratio
        # La capacité finançable ne doit pas augmenter à cause de l'assurance.
        assert avec.max_financeable_amount_fcfa < sans.max_financeable_amount_fcfa

    def test_echeancier_en_fcfa_entiers_et_derniere_echeance_absorbe_l_ecart(self):
        from app.services.teg import build_schedule

        schedule = build_schedule(
            requested_amount_fcfa=1_000_000, duration_months=12, nominal_rate_percent=12,
            insurance_fcfa=0,
        )
        assert all(isinstance(e, int) for e in schedule.installments), (
            "Les échéances doivent être des FCFA entiers"
        )
        assert len(schedule.installments) == 12
        assert sum(schedule.installments) >= 1_000_000
        # L'écart d'arrondi est porté par la dernière échéance, jamais par les autres.
        assert len(set(schedule.installments[:-1])) == 1
        assert abs(schedule.installments[-1] - schedule.installments[0]) <= 3
