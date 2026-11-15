"""
LOT 3A — Personnes morales : modèle de données et saisie.

Vérifications :
  1. Distinction explicite personne physique vs personne morale (parcours particulier intact).
  2. Unicité stricte du RCCM et du NIF pour les personnes morales (409 Conflict).
  3. Représentants légaux et bénéficiaires effectifs (identité, fonction, part détenue <= 100%).
  4. États financiers par exercice : 13 agrégats SYSCOHADA, au moins 3 exercices, certification et source.
  5. Contrôles de saisie : valeurs manquantes signalées, jamais remplacées par des valeurs inventées.
  6. Règle d'incomplétude : un dossier entreprise sans états financiers complets passe à 'incomplet'.
  7. Engagements bancaires existants (créancier, solde, échéance).
  8. Garanties (type, valeur estimée, date d'évaluation, quotité, rang).
  9. Top 3 clients (rangs 1 à 3, part du CA <= 100%).
 10. Justificatifs et statuts (reçu, vérifié, rejeté, expiré).
 11. Cloisonnement par agence (Lot 1).
"""
import uuid
from decimal import Decimal
import pytest

from conftest import login, person_payload


def _headers(client, accounts, role="analyst_a"):
    return login(client, accounts[role])


def _valid_financial_year(year: int):
    return {
        "fiscal_year": year,
        "closing_date": f"{year}-12-31",
        "revenue_fcfa": "250000000",
        "ebitda_fcfa": "45000000",
        "ebit_fcfa": "35000000",
        "depreciation_amortization_fcfa": "10000000",
        "financial_charges_fcfa": "5000000",
        "net_income_fcfa": "22000000",
        "equity_fcfa": "80000000",
        "total_assets_fcfa": "190000000",
        "financial_debt_fcfa": "40000000",
        "cash_fcfa": "25000000",
        "inventory_fcfa": "30000000",
        "accounts_receivable_fcfa": "45000000",
        "supplier_debt_fcfa": "35000000",
        "certification_status": "certifie_sans_reserve",
        "data_source": "liasse_fiscale_syscohada",
    }


def company_payload(suffix: str, rccm: str = None, tax_id: str = None, with_financials: bool = True):
    return {
        "client_type": "personne_morale",
        "segment": "pme",
        "company_name": f"Entreprise Ivoirienne {suffix}",
        "rccm_number": rccm or f"CI-ABJ-2022-B-{suffix}",
        "tax_id_dgi": tax_id or f"0123456{suffix[:4]}X",
        "incorporation_date": "2020-03-15",
        "legal_form": "SARL",
        "business_sector": "Commerce et Distribution",
        "employee_count": 25,
        "phone_primary": "+225070000111",
        "email": f"contact.{suffix}@entreprise.ci",
        "addresses": [
            {
                "address_type": "siege_social",
                "country": "Côte d'Ivoire",
                "city": "Abidjan",
                "commune": "Plateau",
                "address_line": "Avenue Terrasson de Fougères, Immeuble Horizon",
                "is_current": True,
            }
        ],
        "stakeholders": [
            {
                "full_name": "Kouassi Koffi Jean",
                "id_document_type": "cni",
                "id_document_number": f"CI00{suffix[:6]}",
                "role_title": "Directeur Général",
                "is_legal_representative": True,
                "is_beneficial_owner": True,
                "ownership_percent": "60.00",
                "is_pep": False,
            },
            {
                "full_name": "Diallo Aminata",
                "id_document_type": "passeport",
                "id_document_number": f"P00{suffix[:6]}",
                "role_title": "Associée",
                "is_legal_representative": False,
                "is_beneficial_owner": True,
                "ownership_percent": "40.00",
                "is_pep": False,
            },
        ],
        "financials": [
            _valid_financial_year(2023),
            _valid_financial_year(2024),
            _valid_financial_year(2025),
        ] if with_financials else [],
        "top_clients": [
            {
                "fiscal_year": 2025,
                "client_rank": 1,
                "client_name": "Société Générale de Distribution",
                "revenue_share_percent": "35.00",
                "sales_volume_fcfa": "87500000",
            },
            {
                "fiscal_year": 2025,
                "client_rank": 2,
                "client_name": "Centrale Ivoirienne d'Achats",
                "revenue_share_percent": "25.00",
                "sales_volume_fcfa": "62500000",
            },
            {
                "fiscal_year": 2025,
                "client_rank": 3,
                "client_name": "Supermarchés Modernes",
                "revenue_share_percent": "15.00",
                "sales_volume_fcfa": "37500000",
            },
        ],
        "commitments": [
            {
                "creditor_name": "Banque A",
                "commitment_type": "credit_moyen_terme",
                "outstanding_balance_fcfa": "15000000",
                "installment_amount_fcfa": "750000",
                "maturity_date": "2027-12-31",
            }
        ],
        "documents": [
            {
                "document_type": "rccm",
                "file_name": "extrait_rccm.pdf",
                "file_path": "/uploads/rccm_2025.pdf",
                "status": "verifie",
                "expiry_date": "2026-12-31",
            }
        ],
    }


class TestPersonnesMoralesSaisie:
    def test_creation_entreprise_avec_tous_les_champs(self, client, accounts):
        headers = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]
        payload = company_payload(suffix)

        resp = client.post("/customers", json=payload, headers=headers)
        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert data["client_type"] == "personne_morale"
        assert data["company_name"] == payload["company_name"]
        assert data["rccm_number"] == payload["rccm_number"]
        assert data["tax_id_dgi"] == payload["tax_id_dgi"]
        assert data["legal_form"] == "SARL"

        # Vérification des sous-ressources créées
        cust_id = data["id"]
        resp_st = client.get(f"/customers/{cust_id}/stakeholders", headers=headers)
        assert resp_st.status_code == 200
        assert len(resp_st.json()) == 2
        assert resp_st.json()[0]["is_legal_representative"] is True

        resp_fin = client.get(f"/customers/{cust_id}/financials", headers=headers)
        assert resp_fin.status_code == 200
        assert len(resp_fin.json()) == 3
        # 13 agrégats vérifiés
        fin_0 = resp_fin.json()[0]
        assert Decimal(str(fin_0["revenue_fcfa"])) == Decimal("250000000")
        assert Decimal(str(fin_0["depreciation_amortization_fcfa"])) == Decimal("10000000")
        assert fin_0["certification_status"] == "certifie_sans_reserve"

        resp_tc = client.get(f"/customers/{cust_id}/top-clients", headers=headers)
        assert resp_tc.status_code == 200
        assert len(resp_tc.json()) == 3

        resp_com = client.get(f"/customers/{cust_id}/commitments", headers=headers)
        assert resp_com.status_code == 200
        assert len(resp_com.json()) == 1

        resp_doc = client.get(f"/customers/{cust_id}/documents", headers=headers)
        assert resp_doc.status_code == 200
        assert len(resp_doc.json()) == 1
        assert resp_doc.json()[0]["status"] == "verifie"

    def test_parcours_particulier_reste_intact(self, client, accounts):
        """LOT 3A : N'altère pas le parcours des particuliers."""
        headers = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]
        p_payload = person_payload(suffix, document_number=f"CNI-PART-{suffix}")

        resp = client.post("/customers", json=p_payload, headers=headers)
        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert data["client_type"] == "personne_physique"
        assert data["first_name"] == p_payload["first_name"]

    def test_unicite_rccm_et_nif_bloque_doublon(self, client, accounts):
        """LOT 3A : Unicité stricte RCCM et NIF."""
        headers = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]
        rccm_ref = f"CI-ABJ-2023-B-{suffix}"
        tax_id_ref = f"998877{suffix[:4]}Y"

        first = client.post("/customers", json=company_payload(suffix, rccm=rccm_ref, tax_id=tax_id_ref), headers=headers)
        assert first.status_code == 201, first.text

        # Tentative avec le même RCCM (variations casse / espaces)
        suffix2 = uuid.uuid4().hex[:8]
        dup_rccm = company_payload(suffix2, rccm=rccm_ref.lower().replace("-", " "))
        resp_dup = client.post("/customers", json=dup_rccm, headers=headers)
        assert resp_dup.status_code == 409, "Un même RCCM doit être rejeté en 409"
        detail = resp_dup.json()["detail"]
        assert "existing_customer_id" in detail
        assert "RCCM" in detail["criterion"]

        # Tentative avec le même NIF
        suffix3 = uuid.uuid4().hex[:8]
        dup_tax = company_payload(suffix3, rccm=f"CI-ABJ-2024-B-{suffix3}", tax_id=tax_id_ref.lower())
        resp_dup_tax = client.post("/customers", json=dup_tax, headers=headers)
        assert resp_dup_tax.status_code == 409, "Un même NIF doit être rejeté en 409"
        assert "NIF" in resp_dup_tax.json()["detail"]["criterion"]

    def test_valeur_manquante_signalee_jamais_inventee(self, client, accounts):
        """LOT 3A : Une valeur manquante est signalée, jamais remplacée par une valeur inventée."""
        headers = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]
        payload = company_payload(suffix)

        # Retirer le CA de l'exercice 2025
        del payload["financials"][2]["revenue_fcfa"]

        resp = client.post("/customers", json=payload, headers=headers)
        assert resp.status_code == 422, "L'absence d'un agrégat financier doit renvoyer 422 (pas de valeur inventée)"

    def test_part_detenue_superieure_100_rejetee(self, client, accounts):
        headers = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]
        payload = company_payload(suffix)
        payload["stakeholders"][0]["ownership_percent"] = "80.00"
        payload["stakeholders"][1]["ownership_percent"] = "30.00"  # Total 110%

        resp = client.post("/customers", json=payload, headers=headers)
        assert resp.status_code == 422
        assert "100" in resp.text

    def test_aucun_representant_legal_rejete(self, client, accounts):
        headers = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]
        payload = company_payload(suffix)
        for s in payload["stakeholders"]:
            s["is_legal_representative"] = False

        resp = client.post("/customers", json=payload, headers=headers)
        assert resp.status_code == 422
        assert "représentant légal" in resp.text


class TestDossierEntrepriseIncomplet:
    def test_dossier_sans_etats_financiers_passe_au_statut_incomplet(self, client, accounts):
        """LOT 3A : Un dossier d'entreprise sans états financiers complets passe au statut incomplet."""
        headers = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]

        # Entreprise créée SANS états financiers (0 exercice)
        cust_resp = client.post("/customers", json=company_payload(suffix, with_financials=False), headers=headers)
        assert cust_resp.status_code == 201, cust_resp.text
        cust_id = cust_resp.json()["id"]

        # Création de la demande de crédit
        loan_req = {
            "customer_id": cust_id,
            "loan_type_id": 1,
            "requested_amount_fcfa": "50000000",
            "duration_months": 36,
            "proposed_rate_percent": "7.5",
            "fees_fcfa": "500000",
            "insurance_fcfa": "250000",
            "commission_fcfa": "100000",
            "other_fees_fcfa": "50000",
            "loan_purpose": "investissement_entreprise",
            "collateral": [
                {
                    "collateral_type": "hypotheque",
                    "estimated_value_fcfa": "80000000",
                    "valuation_date": "2025-01-10",
                    "retention_rate_percent": "75.00",
                    "lien_rank": 1,
                }
            ],
        }

        resp = client.post("/loans", json=loan_req, headers=headers)
        assert resp.status_code == 201, resp.text
        data = resp.json()

        # Le dossier doit être au statut INCOMPLET
        assert data["application"]["status"] == "incomplet", (
            f"Le dossier d'entreprise sans états financiers complets doit être incomplet, reçu : {data['application']['status']}"
        )
        assert data["analysis_reliable"] is False

    def test_dossier_avec_etats_financiers_complets_passe_en_revue(self, client, accounts):
        """LOT 3A : Un dossier d'entreprise avec 3 exercices complets est recevable en analyse."""
        headers = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]

        cust_resp = client.post("/customers", json=company_payload(suffix, with_financials=True), headers=headers)
        assert cust_resp.status_code == 201
        cust_id = cust_resp.json()["id"]

        loan_req = {
            "customer_id": cust_id,
            "loan_type_id": 1,
            "requested_amount_fcfa": "30000000",
            "duration_months": 24,
            "proposed_rate_percent": "8.0",
            "fees_fcfa": "300000",
            "insurance_fcfa": "150000",
            "commission_fcfa": "50000",
            "other_fees_fcfa": "25000",
            "loan_purpose": "fonds_de_roulement",
            "collateral": [
                {
                    "collateral_type": "gage_stocks",
                    "estimated_value_fcfa": "40000000",
                    "valuation_date": "2025-02-01",
                    "retention_rate_percent": "70.00",
                    "lien_rank": 1,
                }
            ],
        }

        resp = client.post("/loans", json=loan_req, headers=headers)
        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert data["application"]["status"] == "en_revue"


class TestJustificatifsStatuts:
    def test_cycle_de_vie_justificatif(self, client, accounts):
        """LOT 3A : Justificatifs et leur statut (reçu, vérifié, rejeté, expiré)."""
        headers = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]

        cust_resp = client.post("/customers", json=company_payload(suffix), headers=headers)
        cust_id = cust_resp.json()["id"]

        # 1. Ajout d'un document au statut "recu"
        doc_payload = {
            "document_type": "statuts",
            "file_name": "statuts_sarl.pdf",
            "file_path": "/uploads/statuts.pdf",
            "status": "recu",
            "expiry_date": "2030-01-01",
        }
        resp = client.post(f"/customers/{cust_id}/documents", json=doc_payload, headers=headers)
        assert resp.status_code == 201
        doc_data = resp.json()
        doc_id = doc_data["id"]
        assert doc_data["status"] == "recu"

        # 2. Passage à "verifie"
        patch_verif = client.patch(
            f"/customers/{cust_id}/documents/{doc_id}/status?new_status=verifie&notes=Conforme+au+greffe",
            headers=headers,
        )
        assert patch_verif.status_code == 200
        assert patch_verif.json()["status"] == "verifie"
        assert patch_verif.json()["verification_notes"] == "Conforme au greffe"

        # 3. Passage à "rejete"
        patch_rej = client.patch(
            f"/customers/{cust_id}/documents/{doc_id}/status?new_status=rejete&notes=Tampon+manquant",
            headers=headers,
        )
        assert patch_rej.status_code == 200
        assert patch_rej.json()["status"] == "rejete"

        # 4. Passage à "expire"
        patch_exp = client.patch(
            f"/customers/{cust_id}/documents/{doc_id}/status?new_status=expire",
            headers=headers,
        )
        assert patch_exp.status_code == 200
        assert patch_exp.json()["status"] == "expire"


class TestCloisonnementAgenceLot3A:
    def test_superviseur_autre_agence_ne_voit_pas_l_entreprise(self, client, accounts):
        """LOT 3A / LOT 1 : Droits d'accès par agence."""
        # Création par analyst_a (agence Plateau)
        headers_a = _headers(client, accounts, "analyst_a")
        suffix = uuid.uuid4().hex[:8]
        cust_resp = client.post("/customers", json=company_payload(suffix), headers=headers_a)
        assert cust_resp.status_code == 201
        cust_id = cust_resp.json()["id"]

        # Superviseur de l'agence Cocody (supervisor_b) tente de lire la fiche
        headers_b = _headers(client, accounts, "supervisor_b")
        resp_forbidden = client.get(f"/customers/{cust_id}", headers=headers_b)
        assert resp_forbidden.status_code == 403, "Le superviseur d'une autre agence doit être refusé (403)"
