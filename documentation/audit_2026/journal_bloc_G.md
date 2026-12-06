# Journal du bloc G — Documentation

Date : 27 novembre 2026.
Périmètre : écrire les journaux manquants et les documents de gouvernance du
dossier, **sans inventer** de règle bancaire, de taux, de résultat de test ni de
conformité.

Méthode : chaque affirmation provient soit d'un test exécuté le 27 novembre 2026,
soit d'un module lu dans le dépôt, soit d'un document existant
(`01_verification_faits.md`, `06_plan_correction.md`, `registre_traitements.md`,
`audit_immutabilite.md`). Les points non vérifiés sont explicitement étiquetés.

---

## 1. Fichiers créés

| Fichier | Contenu | Source |
|---|---|---|
| `journal_lot2b.md` | Capacité par segment : seuils, reste à vivre, données manquantes, chocs | Commit `f6ac9b1` + 23 tests exécutés |
| `journal_lot2c.md` | Versions de règles, dérogations, délégations, codes de refus | `rule_versioning.py`, `derogations.py`, `lot2c_governance.py`, 8 tests |
| `journal_lot2d.md` | Connaissance client, garanties, consentement, rétention | `test_lot2d_features.py` (10 tests), `statuses.py` |
| `journal_lot3a.md` | Personnes morales : saisie, unicité, états financiers, incomplétude | `test_lot3a_personnes_morales.py` (10 tests) |
| `journal_lot4b.md` | Résultats observés, indicateurs, équité, jeu de recette | `test_lot4b_features.py` (21 tests), `statuses.py` |
| `journal_lot5b.md` | SSO, MFA, sessions, chaîne d'audit, mode local | `test_lot5b_auth_audit.py` (9 tests), `auth.py`, `audit.py` |
| `journal_lot5c.md` | Reporting, profils, exports, lecture seule | `test_lot5c_reporting.py` (4 tests), `routers/reporting.py` |
| `journal_bloc_F.md` | Interface : écrans créés, routes, build et lint | Diff du bloc F + exécution `npm run build` / `lint` |
| `journal_consolide.md` | Index de tous les journaux et état des preuves | Ce dossier |
| `matrice_roles_permissions.md` | Rôles, périmètres, décisions, exports, MFA | `auth/access.py`, `config.py`, `reporting.py`, `derogations.py`, `rule_versioning.py` |
| `registre_risques_residuels.md` | 21 risques ouverts, gravité, preuve, remédiation | Journaux A–F, plan de correction, `audit_immutabilite.md` |
| `checklist_pilote.md` | Conditions avant pilote, par thème et par décideur | Plan de correction, journaux, état du code |
| `modele_declaration_donnees.md` | Modèle de déclaration à compléter par la banque | `registre_traitements.md`, loi n°2013-450 telle que vérifiée |
| `correction_references_bceao.md` | Références citables, non citables, remplacements | `01_verification_faits.md`, sans ajout |
| `journal_bloc_G.md` | Ce journal | — |

## 2. Fichiers mis à jour

| Fichier | Modification |
|---|---|
| `journal_consolide.md` | Créé dans ce bloc ; état du dépôt au 27 novembre 2026 |

## 3. Vérifications exécutées dans ce bloc

| Commande | Résultat réel |
|---|---|
| `cd backend && AI_MODE=disabled ./venv/Scripts/python.exe -m pytest` | **315 passed, 8 warnings, 97,67 s**, sortie 0 |
| `pytest tests/test_lot2b_affordability.py` | 23 passed |
| `pytest tests/test_lot2d_features.py` | 10 passed |
| `pytest tests/test_lot3a_personnes_morales.py` | 10 passed |
| `pytest tests/test_lot4b_features.py` | 21 passed |
| `pytest tests/test_lot5b_auth_audit.py` | 9 passed |
| `pytest tests/test_lot5c_reporting.py` | 4 passed |
| `pytest tests/test_lots_2c_2d_4b.py` | 8 passed |
| `cd frontend && npm run build` | sortie 0, bundle 761,81 kB (219,85 kB gzip) |
| `cd frontend && npm run lint` | sortie 0, 1 avertissement préexistant (`AuthContext.tsx`) |

Les 8 avertissements de la suite backend sont des dépréciations Starlette
(`HTTP_422_UNPROCESSABLE_ENTITY`) ; aucun n'est une erreur.

## 4. Ce qui a été volontairement laissé de côté

- **Aucun chiffre inventé** : les journaux des lots antérieurs ne citent que les
  tests rejoués dans ce bloc. Les lots dont les tests n'ont pas été rejoués
  individuellement (lot 1, lot 2, 3B, 3C, 4, 5) renvoient à leur journal existant.
- **Aucune règle bancaire ajoutée** : là où le code contient une valeur (10 points,
  10 ans / 5 ans / 3 ans, 70 000 FCFA, 30 000 par personne à charge, 10
  observations, 20 % de dérive, 15 minutes), le journal dit qu'il s'agit d'une
  hypothèse à valider, pas d'une norme.
- **Aucune conformité proclamée** : `modele_declaration_donnees.md` est un modèle
  avec des champs `[…]` ; `correction_references_bceao.md` ne fait que reprendre
  les étiquettes de `01_verification_faits.md`.
- **Aucune unification forcée** : les journaux antérieurs n'ont pas été réécrits.

## 5. Limites de ce bloc

- Le journal du LOT 2B s'appuie sur un commit et sur les tests ; les débats de
  conception du lot ne sont pas reconstitués.
- Le LOT 2D ne prouve pas la section C (bureau de crédit) : le journal le dit
  explicitement plutôt que de la présenter comme livrée.
- Les journaux 3A, 4B, 5B et 5C listent les modules **présents** dans le dépôt ;
  ils ne distinguent pas, fichier par fichier, ce qui a été créé de ce qui a été
  modifié lors du lot, faute d'historique de commit correspondant.
- Aucune revue de code n'a été refaite dans ce bloc : `revue_code_D_E.md` reste la
  dernière revue.
- `gitleaks` n'a pas été rejoué.
- Le dépôt n'est pas commité : les modifications D à G restent locales.

## 6. Prochaine étape recommandée

1. Relire `registre_risques_residuels.md` avec le risque et la conformité.
2. Trancher les cinq points bloquants du pilote (R1, R3, R7/R8, R12, R13).
3. Commiter les blocs D à G, puis faire passer la CI sur un runner distant.
4. Parcourir les trois écrans du bloc F dans un navigateur avant toute démonstration.
