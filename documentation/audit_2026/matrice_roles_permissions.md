# Matrice des rôles et permissions

Date : 27 novembre 2026.
Source : `backend/app/auth/access.py`, `backend/app/config.py`, `backend/app/routers/reporting.py`,
`backend/app/services/derogations.py`, `backend/app/services/rule_versioning.py`,
`backend/app/routers/users.py`, `backend/app/schemas/user.py`.

Cette matrice décrit ce que le **code applique aujourd'hui**. Les valeurs marquées
« défaut » viennent de `config.py` et sont modifiables par variable
d'environnement ; elles restent des **hypothèses de conception à valider par la
banque**, pas des règles bancaires.

Rôles reconnus (`schemas/user.py`) : `admin`, `analyst`, `supervisor`,
`pme_director`, `credit_committee`, `back_office`, `compliance_officer`,
`auditor`, `risques`, `controle_interne`, `direction`.

---

## 1. Périmètre de lecture

| Rôle | Portée | Preuve dans le code |
|---|---|---|
| `analyst` | Ses propres fiches et dossiers (créés ou soumis par lui) | `scope_customers` / `scope_applications` filtrés sur `created_by` / `submitted_by` |
| `supervisor` | Son agence de rattachement | `AGENCY_SCOPED_ROLES`, comparaison stricte `user.agency == resource.agency` |
| `back_office` | Son agence de rattachement | idem |
| `credit_committee`, `pme_director`, `compliance_officer`, `auditor`, `risques`, `controle_interne` | Vision globale | `GLOBAL_VISIBILITY_ROLES` |
| `direction` | **Aucun nominatif** : agrégats uniquement | `DIRECTION_ROLES` ⇒ `query.filter(false())` sur fiches et dossiers |
| `admin` | **Aucun contenu de dossier** : gère les comptes | refus explicite `administrateur_sans_acces_au_contenu` |

Deux restrictions transversales :

- **Personnes liées** (`is_related_party`) : visibles seulement pour
  `compliance_officer`, `auditor`, `controle_interne`, `credit_committee`
  (`related_party_access_roles`, défaut). Les autres rôles ne les voient ni en
  liste ni en consultation.
- **Agence non renseignée** : aucun droit (pas de `NULL == NULL`).

## 2. Actions métier

| Action | Rôles autorisés (défaut) | Source |
|---|---|---|
| Créer / modifier une fiche client, saisir un dossier | `analyst` uniquement | `require_write_role` (`auth/dependencies.py`) |
| Décider un dossier | `supervisor`, `credit_committee` | `decision_roles` |
| Mettre à jour le suivi de remboursement | `back_office`, `supervisor` | `repayment_update_roles` |
| Exporter le dossier d'une personne (DSAR) | `compliance_officer`, `auditor` | `dsar_export_roles` |
| Gérer les comptes (`GET/POST /users`) | `admin` uniquement | `routers/users.py` |
| Consulter la qualité des données | `analyst`, `supervisor`, `risques`, `controle_interne`, `auditor`, `direction`, `admin`, `pme_director`, `credit_committee`, `compliance_officer` | `routers/reporting.py` |
| Exporter l'état mensuel (XLSX/PDF) | mêmes rôles que ci-dessus | `routers/reporting.py` |

`back_office` est exclu de `/reporting/data-quality` et des exports mensuels.

## 3. Dérogations

| Étape | Rôles autorisés | Contrôles |
|---|---|---|
| Demander | `analyst`, `supervisor`, `pme_director`, `credit_committee`, `risques` (et libellés français `analyste`, `charge_clientelle`, `directeur_agence`) | motif ≥ 20 caractères, DTI après ≥ DTI avant, écart ≤ 10 points, statut du dossier autorisé |
| Approuver | `supervisor`, `credit_committee`, `risques`, `direction_regionale` | demandeur ≠ approbateur, plafond revérifié, dossier conforme à l'usure |

## 4. Versions de règles

| Étape | Rôles autorisés |
|---|---|
| Créer | `risques`, `risk_manager` |
| Approuver | `supervisor`, `credit_committee`, `direction_regionale`, `risques` |

`admin` est refusé à la création (test dédié) : l'administration technique ne fixe
pas les seuils.

## 5. Tableaux de bord par profil

| Profil | Rôles autorisés |
|---|---|
| `/profiles/analyst` | `analyst`, `admin` |
| `/profiles/supervisor` | `supervisor`, `admin` |
| `/profiles/risques` | `risques`, `controle_interne`, `auditor`, `admin` |
| `/profiles/direction` | `direction`, `admin` |
| `/profiles/audit` | `auditor`, `controle_interne`, `admin` |

## 6. Lecture seule et double authentification

| Rôle | Lecture seule | MFA obligatoire |
|---|---|---|
| `auditor` | oui | non (défaut) |
| `risques` | oui | non (défaut) |
| `controle_interne` | oui | non (défaut) |
| `direction` | oui | non (défaut) |
| `admin` | non | oui |
| `supervisor` | non | oui |
| `pme_director` | non | oui |
| `credit_committee` | non | oui |
| `compliance_officer` | non | oui |
| `analyst` | non | non (défaut) |
| `back_office` | non | non (défaut) |

`READ_ONLY_ROLES = {auditor, risques, controle_interne, direction}` bloque toute
mutation métier (`POST /reporting/_guard/mutation-check` rend `403`).

## 7. Écarts et points à trancher

1. **`admin` a un accès technique complet** (création de comptes, configuration)
   mais aucun accès au contenu. C'est cohérent avec la séparation des tâches, à
   condition que l'exploitation dispose d'un rôle distinct en production.
2. **`direction` n'a aucun accès nominatif** : les exports mensuels qu'elle peut
   déclencher ne contiennent que des agrégats (`nominative_data` journalisé).
3. **`pme_director` et `compliance_officer`** accèdent à `/data-quality` mais n'ont
   pas de tableau de bord dédié.
4. **`back_office`** n'a pas accès aux rapports ; c'est un choix du bloc F, pas une
   règle bancaire.
5. Les rôles français (`analyste`, `charge_clientelle`, `directeur_agence`,
   `direction_regionale`) existent dans les listes de dérogations mais **ne sont pas
   acceptés à la création d'un compte** : seul le vocabulaire anglais est valide
   dans `schemas/user.py`. À harmoniser si la banque utilise ces libellés.
