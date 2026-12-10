# Livrable 5 — Liste des fonctionnalités et priorisation

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étapes couvertes** : 1.7 définir le MVP, 1.11 prioriser les fonctionnalités.

**Statuts** : `Livré` = présent et testé ; `Partiel` = présent avec une
limite documentée ; `À faire` = absent.

---

## 1. Inventaire fonctionnel

### A. Client et dossier

| Réf. | Fonctionnalité | Statut | Complexité | Priorité | Preuve / limite |
|---|---|---|---|---|---|
| F01 | Fiche personne physique : identité, ménage, emploi, revenus, charges, engagements, actifs | Livré | M | Must | `routers/customers.py`, modèles `customer*.py` |
| F02 | Fiche personne morale : RCCM, forme juridique, secteur, effectif, ancienneté | Livré | M | Must | Champs PM, formulaire front dynamique |
| F03 | Déduplication sur pièce d'identité / RCCM normalisés | Livré | S | Must | Refus à la création |
| F04 | Dépôt de pièces PDF/JPEG/PNG, 5 Mo, signature binaire, stockage hors racine publique | Livré | M | Must | `documents_upload.py` |
| F05 | Statut des pièces : valide, expirée, rejetée ; blocage si pièce obligatoire | Livré | S | Must | Pièce facultative non bloquante |
| F06 | Participants : co-emprunteur, caution | Livré | S | Should | `participants.py` |
| F07 | Export de la fiche client | Livré | S | Could | `GET /customers/{id}/export` |

### B. Analyse et calculs

| Réf. | Fonctionnalité | Statut | Complexité | Priorité | Preuve / limite |
|---|---|---|---|---|---|
| F08 | Moteur de décision en 9 étapes journalisées | Livré | L | Must | `decision_engine.py`, `decision_engine_steps` |
| F09 | Capacité de remboursement et scénarios de stress | Livré | L | Must | `affordability.py`, `affordability_simple.py` |
| F10 | TEG/TAEG actuariel avec frais et assurance | **Partiel** | M | Must | Mensualités constantes ; flux datés (XIRR) à faire |
| F11 | Contrôle du plafond d'usure (14 % banques / 24 % SFD) | Livré | S | Must | Refus 422, blocage 409 |
| F12 | Éligibilité personne physique (âge, ancienneté, CDD, titre de séjour, incidents, engagements, plage produit) | Livré | M | Must | 14 tests aux bornes, seuils du référentiel |
| F13 | Analyse financière PM : états financiers, ratios, complétude, donneurs d'ordre, dirigeants | Livré | L | Must | `business_analysis.py`, `company_report.py` |
| F14 | Rapport d'entreprise | Livré | M | Should | `company_report.py` |
| F15 | Bureau de crédit (BIC) | **Partiel** | M | Should | **Simulé** : aucun accès BCEAO/Creditinfo réel |
| F16 | Détection de fraude | **Partiel** | M | Should | Règles locales, pas de fournisseur externe |
| F17 | PD / LGD / EAD / perte attendue | **Partiel** | L | Won't (MVP) | Présents mais non calibrés ; ne doivent pas être affichés comme mesures |

### C. Politique de crédit et gouvernance

| Réf. | Fonctionnalité | Statut | Complexité | Priorité | Preuve / limite |
|---|---|---|---|---|---|
| F18 | Référentiel de règles JSON, source unique des seuils | Livré | M | Must | `referentiel/business_rules_pm_2026_1.json`, `rule_registry.py` |
| F19 | Versionnement des règles, approbation par un rôle distinct | Livré | L | Must | `rule_versions`, `rule_versioning.py` |
| F20 | Instantané des règles appliquées par dossier | Livré | M | Must | `applied_rule_versions` |
| F21 | Dérogations : motif écrit, plafond 10 points de DTI, demandeur ≠ approbateur | Livré | M | Must | `derogations.py` |
| F22 | Codes de refus obligatoires R01–R14 | Livré | S | Must | Contrôle à la décision |
| F23 | Délégation par rôle et montant | **Partiel** | M | Must | Contrôle présent ; matrice à alimenter par la banque |
| F24 | Machine à états du dossier | Livré | M | Must | 9 statuts, transitions et rôles contrôlés (`statuses_remaining.py`), 13 tests `test_lot2_etats.py` |
| F25 | Séparation des tâches (nul ne tranche son propre dossier) | Livré | S | Must | Contrôle d'accès par dossier |

### D. Décision et suivi

| Réf. | Fonctionnalité | Statut | Complexité | Priorité | Preuve / limite |
|---|---|---|---|---|---|
| F26 | Décision de comité avec justification | Livré | M | Must | `committee-decision` |
| F27 | Résultats observés (remboursement, retard, défaut 90 j) | Livré | M | Must | `lot4b_completion.py` |
| F28 | Indicateurs trimestriels et concordance analyste/outil | Livré | M | Should | `/lot4b/indicators` |
| F29 | Rapport d'équité par segment et produit, seuil de fiabilité | Livré | M | Should | `/lot4b/fairness` |
| F30 | Rejeu du jeu de recette | Livré | M | Should | `/lot4b/recipe/replay` |
| F31 | Contrôle des variables interdites | Livré | S | Should | `/lot4b/check-forbidden-variables` |

### E. Reporting et pilotage

| Réf. | Fonctionnalité | Statut | Complexité | Priorité | Preuve / limite |
|---|---|---|---|---|---|
| F32 | Tableau de bord (volumes, décisions, délais) | Livré | M | Must | `dashboard.py`, `DashboardPage.tsx` |
| F33 | États mensuels PDF et XLSX | Livré | M | Should | `/reporting/monthly-states/export.*` |
| F34 | Rapport de dossier PDF | Livré | M | Should | `GET /loans/{id}/report` |
| F35 | Contrôle de qualité des données | Livré | S | Could | `/reporting/data-quality` |
| F36 | Notifications client et internes | **Partiel** | M | Could | Notifications internes livrées (table, API, page). Envoi email codé et testé avec un faux serveur ; désactivé par défaut, non éprouvé chez un fournisseur réel. Pas de « mot de passe oublié » |

### F. Sécurité et administration

| Réf. | Fonctionnalité | Statut | Complexité | Priorité | Preuve / limite |
|---|---|---|---|---|---|
| F37 | Sessions serveur, verrouillage après 5 échecs, politique de mot de passe | Livré | M | Must | `login_protection.py`, `password_policy.py` |
| F38 | MFA TOTP | Livré | M | Must | `/auth/mfa/*` |
| F39 | SSO OIDC | **Partiel** | M | Should | Mode démonstration ; annuaire bancaire à connecter |
| F40 | Rôles et périmètre d'agence | Livré | M | Must | 5 rôles documentés, contrôle par dossier |
| F41 | Journal d'audit chaîné, privilèges PostgreSQL minimaux | Livré | M | Must | `audit_logs`, `audit.py` |
| F42 | Administration des utilisateurs | Livré | S | Must | `users.py`, `AdminUsersPage.tsx` |
| F43 | Chiffrement au repos et rotation des secrets | **Partiel** | M | Must | Procédure écrite ; pas outillé dans l'application |
| F44 | Antivirus sur les pièces déposées | **À faire** | S | Must (prod) | Aucun scan à ce jour |
| F45 | Session en cookie HttpOnly, SameSite strict, Secure en production | Livré | S | Must | Corrige le point relevé par l'audit d'octobre 2026 |

### G. Intégrations

| Réf. | Fonctionnalité | Statut | Complexité | Priorité | Preuve / limite |
|---|---|---|---|---|---|
| F46 | Annuaire d'entreprise (LDAP/AD) | **À faire** | M | Should | SSO OIDC partiel |
| F47 | Core banking (import/export) | **À faire** | L | Should (V1) | Aucune connexion |
| F48 | BIC réel (API Creditinfo) | **À faire** | L | Should (V1) | Simulation uniquement |
| F49 | Gestion documentaire externe | **À faire** | M | Could | Stockage local UUID |

### H. IA

| Réf. | Fonctionnalité | Statut | Complexité | Priorité | Preuve / limite |
|---|---|---|---|---|---|
| F50 | Assistant IA hors décision (synthèse, reformulation) | Livré | M | Could | Désactivé par défaut, interdit sur données réelles |
| F51 | Modèle statistique de défaut | **À faire** | L | Won't (12 mois) | Impossible sans historique |

---

## 2. Synthèse par statut

| Statut | Nombre | Part |
|---|---|---|
| Livré | 37 | 73 % |
| Partiel | 8 | 16 % |
| À faire | 6 | 12 % |
| **Total** | **51** | 100 % |

Le socle fonctionnel existe. Ce qui reste n'est pas « le produit » : ce sont
les conditions de mise en production (sécurité, intégrations) et la
calibration (modèle).

---

## 3. Matrice importance / complexité

```
        Complexité faible        Complexité moyenne         Complexité élevée
        ┌───────────────────────┬───────────────────────────┬──────────────────────┐
Important│ F22 codes refus       │ F23 délégations           │ F08 moteur 9 étapes  │
        │ F25 séparation tâches │ F27 résultats observés    │ F13 analyse PM       │
        │ F41 journal chaîné    │ F10 TEG flux datés        │ F47 core banking     │
        │ F44 antivirus         │ F45 cookie HttpOnly       │ F48 BIC réel         │
        ├───────────────────────┼───────────────────────────┼──────────────────────┤
Utile   │ F31 variables inter.  │ F29 équité                │ F17 PD/LGD/EAD       │
        │ F35 qualité données   │ F33 états mensuels        │ F51 modèle statist.  │
        │ F06 participants      │ F39 annuaire              │                      │
        └───────────────────────┴───────────────────────────┴──────────────────────┘
```

**Règle de priorisation** : on ne commence rien dans la colonne « complexité
élevée » avant que les cases « important / complexité faible ou moyenne »
soient fermées. C'est l'erreur classique : construire le moteur de score avant
d'avoir sécurisé le dossier.

---

## 4. Priorisation MoSCoW

### Must — sans quoi il n'y a pas de pilote

F01, F02, F03, F04, F05, F08, F09, F10, F11, F12, F13, F18, F19, F20, F21,
F22, F23, F24, F25, F26, F27, F32, F37, F38, F40, F41, F42, F43, F44, F45.

### Should — fortement souhaitable avant généralisation

F06, F14, F15, F16, F28, F29, F30, F31, F33, F34, F39, F46, F47, F48.

### Could — après le pilote

F07, F35, F36, F49, F50.

### Won't — explicitement hors périmètre

F17 (affichage de PD/LGD/EAD comme mesures), F51 (modèle statistique avant
historique), application mobile, portail client, recouvrement, comptabilité,
décaissement.

---

## 5. Ce qui n'est pas une fonctionnalité mais conditionne tout

| Élément | Pourquoi c'est bloquant |
|---|---|
| Politique de crédit écrite et datée | Sans elle, les seuils sont des hypothèses |
| Grille de délégation | Sans elle, F23 reste vide |
| Définition du défaut | Sans elle, F27 produit des données non comparables |
| Autorisation d'installation (RSSI) | Sans elle, pas de pilote |
| Récépissé ou base légale ARTCI | Sans elle, pas de traitement de données réelles |

---

## 6. Ordre de réalisation recommandé

1. **Fermer les Must de sécurité** : F44 (antivirus), F43 (secrets et chiffrement), limitation de débit (2–3 semaines).
2. **Durcir la gouvernance** : F23, F10 (2–3 semaines).
3. **Préparer l'intégration** : F47 en import de fichier (2 semaines).
4. **Piloter** : formation, mesure, ajustements (12 semaines).
5. **Industrialiser** : F36 (fournisseur email réel), F46, F48, F15 réel (après le pilote).
