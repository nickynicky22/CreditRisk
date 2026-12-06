# Livrable 10 — Schéma de base de données

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.12.

**Source** : modèles SQLAlchemy (`backend/app/models/`) et migrations Alembic
(`backend/alembic/versions/`). Le dictionnaire de données détaillé (910
variables) reste `documentation/data_dictionary.xlsx`.

---

## 1. Vue d'ensemble

| Élément | Valeur |
|---|---|
| SGBD | PostgreSQL 16 |
| Tables déclarées dans les modèles | **75** |
| Tables documentées dans le dictionnaire | 65 |
| Révisions Alembic | **14** (dernière : `0014_audit_action_vocabulary`) |
| Colonnes typées | UUID, texte, numérique, booléen, date, horodatage, JSONB, ARRAY |
| Comptes | `creditrisk_app` (applicatif, sans DDL) et un compte de migration |

**Écart à expliquer** : le dossier de recette annonce 76 tables, les modèles
en déclarent 75. L'écart d'une table doit être identifié avant de figer le
schéma (probablement une table de référence non chargée dans `metadata`). Le
dictionnaire (65 tables) est en retard de 10 tables sur les lots 5B/5C.

---

## 2. Domaines fonctionnels

### 2.1 Clients et relation

| Table | Col. | Rôle |
|---|---|---|
| `customers` | 44 | Fiche racine, type PP/PM, agence, personne liée |
| `customer_identification` | 17 | Pièce d'identité, RCCM, DGI, vérification |
| `customer_addresses` | 10 | Adresses |
| `customer_household` | 15 | Ménage, personnes à charge |
| `customer_employment` | 27 | Emploi, ancienneté, contrat, convention |
| `customer_income` | 38 | Revenus, périodicité, justificatifs |
| `customer_expenses` | 13 | Charges |
| `customer_liabilities` | 7 | Engagements existants |
| `customer_assets` | 12 | Patrimoine |
| `accounts` | 28 | Comptes bancaires |
| `account_balances` | 5 | Soldes datés |
| `account_incidents` | 8 | Incidents de paiement |
| `transactions` | 10 | Opérations |
| `alternative_data_utility_payments` | 11 | Paiements utilitaires (données alternatives) |
| `customer_behavioral_scores` | 14 | Scores comportementaux |
| `customer_temporal_features` | 28 | Variables à la date de décision |

### 2.2 Dossiers et crédits

| Table | Col. | Rôle |
|---|---|---|
| `loan_applications` | 41 | Demande, état, montant, version de règles |
| `loans` | 34 | Crédit décaissé, suivi |
| `loan_types` | 7 | Produits, plafonds, durées |
| `loan_installments` | 9 | Échéancier |
| `loan_payments` | 7 | Paiements |
| `loan_delinquencies` | 8 | Retards |
| `loan_restructuring` | 9 | Rééchelonnements |
| `application_status_transitions` | 9 | Historique des états |
| `application_validations` | 10 | Validations |
| `co_borrowers` | 18 | Co-emprunteurs |
| `guarantors` | 18 | Cautions |
| `collateral` | 26 | Garanties, valeur, décote, expiration |
| `company_commitments` | 11 | Engagements de l'entreprise |
| `company_top_clients` | 9 | Concentration clients |

### 2.3 Décision et analyse

| Table | Col. | Rôle |
|---|---|---|
| `decision_engine_steps` | 9 | Journal des 9 étapes |
| `credit_decisions` | 17 | Décision, auteur, motif, source |
| `decision_reasons` | 7 | Motifs et codes |
| `decision_rules` | 17 | Seuils applicables |
| `credit_scores` | 23 | Score et composantes |
| `affordability_assessments` | 30 | Capacité, DTI, reste à vivre |
| `affordability_stress_scenarios` | 7 | Scénarios de stress |
| `credit_pricing` | 13 | Taux, frais, TEG |
| `credit_rating_scale` | 6 | Échelle de notation interne |

### 2.4 Personnes morales

| Table | Col. | Rôle |
|---|---|---|
| `business_financials` | 46 | États financiers, 3 exercices |
| `business_stakeholders` | 14 | Dirigeants, liens |

### 2.5 Bureau de crédit (BIC)

| Table | Col. | Rôle |
|---|---|---|
| `credit_bureau_inquiries` | 6 | Consultations |
| `credit_bureau_reports` | 25 | Rapports reçus |
| `credit_bureau_accounts` | 11 | Comptes déclarés |

### 2.6 Risque et modèles

| Table | Col. | Rôle |
|---|---|---|
| `pd_predictions` | 16 | PD (non calibrée) |
| `lgd_predictions` | 14 | LGD (non calibrée) |
| `ead_predictions` | 16 | EAD (non calibrée) |
| `expected_loss` | 7 | Perte attendue (non validée) |
| `models` / `model_versions` | 7 / 23 | Registre des modèles |
| `model_approvals` | 6 | Approbations |
| `model_monitoring` | 14 | Suivi de dérive |
| `model_predictions` | 8 | Prédictions |
| `portfolio_exposures` | 13 | Expositions |
| `portfolio_segments` | 9 | Segments |
| `portfolio_stress_tests` | 12 | Stress portefeuille |
| `regulatory_capital_ratios` | 12 | Ratios réglementaires |
| `sector_risk_reference` | 13 | Risque sectoriel |
| `geographic_risk_reference` | 10 | Risque géographique |
| `macroeconomic_indicators` | 13 | Indicateurs macro |

### 2.7 Conformité et suivi

| Table | Col. | Rôle |
|---|---|---|
| `kyc_checks` | 11 | Vérifications KYC/LBC-FT |
| `aml_alerts` | 9 | Alertes LBC-FT |
| `fraud_alerts` | 13 | Alertes fraude |
| `observed_results` | 11 | Résultats observés |
| `fairness_audit_results` | 15 | Équité |
| `data_quality_checks` | 9 | Qualité des données |
| `document_attachments` | 13 | Pièces, hash, statut, expiration |

### 2.8 Gouvernance, audit, sécurité

| Table | Col. | Rôle |
|---|---|---|
| `rule_versions` | 17 | Versions de règles, approbation |
| `delegation_rules` | 11 | Délégations |
| `derogations` | 15 | Dérogations |
| `audit_logs` | 11 | Journal chaîné |
| `users` | 21 | Comptes |
| `auth_sessions` | 8 | Sessions serveur |
| `login_attempts` | 5 | Tentatives de connexion |
| `regulatory_usury_rates` | 7 | Plafonds d'usure |

---

## 3. Relations principales

```mermaid
erDiagram
    customers ||--o{ customer_identification : possede
    customers ||--o{ customer_income : declare
    customers ||--o{ customer_liabilities : supporte
    customers ||--o{ accounts : detient
    customers ||--o{ loan_applications : demande
    customers ||--o{ business_financials : depose
    customers ||--o{ document_attachments : fournit
    loan_applications ||--o{ decision_engine_steps : execute
    loan_applications ||--o{ credit_decisions : recoit
    loan_applications ||--o{ co_borrowers : associe
    loan_applications ||--o{ guarantors : garanti
    loan_applications ||--o{ derogations : derive
    loan_applications ||--o| loans : devient
    loans ||--o{ loan_installments : echelonne
    loans ||--o{ loan_payments : rembourse
    loans ||--o{ loan_delinquencies : retarde
    loans ||--o{ observed_results : observe
    rule_versions ||--o{ decision_rules : fixe
    users ||--o{ auth_sessions : ouvre
    users ||--o{ audit_logs : agit
```

---

## 4. Contraintes et intégrité

| Contrainte | Table | Effet |
|---|---|---|
| Unicité `(rule_code, version)` | `rule_versions` | Empêche deux versions concurrentes |
| Clé étrangère `parent_version` | `rule_versions` | Chaînage des versions |
| Unicité pièce d'identité normalisée | `customer_identification` | Anti-doublon PP |
| Unicité RCCM normalisé | `customers` | Anti-doublon PM |
| Statuts contrôlés | `loan_applications` | Valeurs connues uniquement |
| Journal append-only | `audit_logs` | `UPDATE`/`DELETE` refusés au compte applicatif |
| Chaînage `previous_hash`/`hash` | `audit_logs` | Preuve d'intégrité |
| Clés étrangères | Toutes les tables métier | Pas de ligne orpheline |
| Horodatage UTC | Toutes les tables datées | Comparabilité |
| `created_by` | Tables métier | Attribution |

**Privilèges PostgreSQL** : le compte `creditrisk_app` n'a pas de droit DDL,
et pas de `UPDATE`/`DELETE` sur `audit_logs`. Les migrations passent par un
compte distinct.

---

## 5. Index

Les index couvrent :

- les listes paginées : `customers(created_by, agency)`,
  `loan_applications(status, agency)`, `loan_applications(submitted_by)` ;
- les recherches : pièce d'identité, RCCM, e-mail ;
- les jointures : `customer_id`, `loan_application_id`, `rule_version_id` ;
- l'audit : `audit_logs(created_at)`, `audit_logs(entity, entity_id)`.

La migration `0002_lot5_index_listes` et `0003_lot5_ordre_listes` ont ajouté
les index de listes et l'ordre stable de pagination.

---

## 6. Migrations

| Révision | Objet |
|---|---|
| `cbbfbeb72e27` | Schéma initial |
| `0002_lot5_index_listes` | Index de listes |
| `0003_lot5_ordre_listes` | Ordre de pagination |
| `0004_schema_alignment` | Alignement schéma / modèles |
| `0005_lots_2b_2c_2d` | Règles, pièces, participants |
| `0006_rule_versions_unique` | Unicité des versions |
| `0007_rule_version_parent` | Chaînage des versions |
| `0008_rule_version_trace` | Trace d'approbation |
| `0009_audit_actions` | Vocabulaire d'audit |
| `0010_lot2b_affordability_segment` | Segment de capacité |
| `0011_schema_convergence` | Index et `collateral.expiry_date` |
| `0012_legacy_convergence` | Convergence de l'existant |
| `0013_audit_chain_sequence` | Séquence de chaînage, notification et échéance |
| `0014_audit_action_vocabulary` | Actions du journal |

**Règle** : toute modification de schéma passe par une migration, jamais par
une modification manuelle. Une migration doit être réversible et testée.

---

## 7. Volumétrie et rétention

| Objet | Volume estimé | Rétention |
|---|---|---|
| Clients | 10 000 à 100 000 | Selon politique bancaire |
| Dossiers | 2 000 à 20 000 / an | Selon politique |
| Pièces | 5 à 15 par dossier, 5 Mo max | À définir (ARTCI) |
| Journal d'audit | 1 ligne par action | 5 à 10 ans **[Hypothèse]** |
| Résultats observés | 1 par dossier et par échéance | Durable |

La rétention doit être écrite par la banque, puis outillée (purge ou
anonymisation). Aujourd'hui, aucune purge automatique n'est implémentée.

---

## 8. Points à trancher

1. Identifier la 76e table annoncée par le dossier de recette.
2. Mettre à jour le dictionnaire (10 tables manquantes).
3. Décider de la conservation et de la purge.
4. Ajouter `source_document_id` et `published_date` aux taux d'usure.
5. Rendre les seuils d'une version approuvée immuables en base.
6. Documenter la stratégie de sauvegarde physique (PITR ou dump quotidien).
