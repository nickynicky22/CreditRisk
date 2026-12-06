# Phase 2 — Conception

Ce dossier contient les livrables de conception de **CreditRisk AI** :
le cahier des charges, les user stories, les rôles et permissions, les
parcours, l'arborescence, les wireframes, les maquettes, le prototype,
l'architecture, le schéma de base de données, la documentation API, les
règles métier, le plan de sécurité, le plan de tests et le planning.

**Date de consolidation** : 6 décembre 2026.
**Périmètre** : application d'instruction du risque de crédit (personnes
physiques et morales) pour les banques et établissements financiers de
l'UEMOA.

## Ce qui existait déjà

| Élément | Emplacement d'origine | Traitement |
|---|---|---|
| Architecture cible | `documentation/audit_2026/04_architecture_cible.md` | Conservée ; le livrable 9 décrit l'architecture **réelle** et renvoie à la cible |
| Matrice des rôles | `documentation/audit_2026/matrice_roles_permissions.md` | Consolidée et étendue dans le livrable 3 |
| Modèle de données | `documentation/data_dictionary.xlsx` (65 tables) | Complété par le livrable 10 (75 tables dans le code) |
| API | Code FastAPI | Extraite automatiquement dans `api/openapi.json` (72 chemins) |
| Design system | `frontend/src/index.css` | Documenté dans le livrable 7 |

## Les livrables

| N° | Livrable | Fichier | Étapes 2.x |
|---|---|---|---|
| 1 | Cahier des charges | [`01_cahier_des_charges.md`](01_cahier_des_charges.md) | 2.1 |
| 2 | User Stories | [`02_user_stories.md`](02_user_stories.md) | 2.2 |
| 3 | Matrice des rôles et permissions | [`03_matrice_roles_permissions.md`](03_matrice_roles_permissions.md) | 2.3, 2.4 |
| 4 | Parcours utilisateurs | [`04_parcours_utilisateurs.md`](04_parcours_utilisateurs.md) | 2.5 |
| 5 | Arborescence | [`05_arborescence.md`](05_arborescence.md) | 2.6 |
| 6 | Wireframes | [`06_wireframes.md`](06_wireframes.md) | 2.7 |
| 7 | Maquettes UI/UX | [`07_maquettes.md`](07_maquettes.md) | 2.8 |
| 8 | Prototype | [`08_prototype.md`](08_prototype.md) + `maquettes/prototype.html` | 2.9 |
| 9 | Architecture technique | [`09_architecture_technique.md`](09_architecture_technique.md) | 2.10, 2.11 |
| 10 | Schéma de base de données | [`10_schema_base_de_donnees.md`](10_schema_base_de_donnees.md) | 2.12 |
| 11 | Documentation API | [`11_documentation_api.md`](11_documentation_api.md) + `api/openapi.json` | 2.13 |
| 12 | Règles métier | [`12_regles_metier.md`](12_regles_metier.md) | 2.14 |
| 13 | Plan de sécurité préliminaire | [`13_plan_securite.md`](13_plan_securite.md) | 2.15 |
| 14 | Plan de tests | [`14_plan_de_tests.md`](14_plan_de_tests.md) | 2.16 |
| 15 | Planning de développement | [`15_planning_developpement.md`](15_planning_developpement.md) | 2.17 |

## Statut de conception

| Élément | Statut |
|---|---|
| Application développée | **Oui** (socle fonctionnel, 317 tests) |
| Conception documentée a posteriori | **Oui** : ces documents décrivent le produit réel, pas une intention |
| Wireframes et maquettes | **Produits** : le prototype HTML reprend la charte réelle du frontend |
| Validation par une banque | **Non** : les règles et seuils restent des hypothèses à approuver |
| Documentation API | **Générée depuis le code** : elle ne peut pas diverger de l'implémentation |

Les documents signalent explicitement les écarts entre le code, le dossier de
recette et le dictionnaire de données. Aucun de ces écarts n'est masqué.
