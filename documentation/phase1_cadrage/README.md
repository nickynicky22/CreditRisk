# Phase 1 — Idée et validation

Ce dossier contient les livrables de la phase 1 du projet **CreditRisk AI** :
savoir quoi construire, pour qui, pourquoi, à quel coût, et si le projet est
viable avant d'engager la suite.

**Date de consolidation** : 6 décembre 2026.
**Périmètre** : application d'instruction du risque de crédit (personnes
physiques et personnes morales) destinée aux banques et établissements
financiers de l'UEMOA, en priorité de Côte d'Ivoire.

## Les huit livrables

| N° | Livrable | Fichier | Étapes 1.x couvertes |
|---|---|---|---|
| 1 | Document de présentation de l'idée | [`01_presentation_idee.md`](01_presentation_idee.md) | 1.1, 1.2, 1.5, 1.6, 1.10 |
| 2 | Étude de marché | [`02_etude_marche.md`](02_etude_marche.md) | 1.4 |
| 3 | Analyse des utilisateurs | [`03_analyse_utilisateurs.md`](03_analyse_utilisateurs.md) | 1.2, 1.3, 1.12 |
| 4 | Proposition de valeur | [`04_proposition_valeur.md`](04_proposition_valeur.md) | 1.5 |
| 5 | Liste des fonctionnalités | [`05_liste_fonctionnalites.md`](05_liste_fonctionnalites.md) | 1.7, 1.11 |
| 6 | Définition du MVP | [`06_definition_mvp.md`](06_definition_mvp.md) | 1.7 |
| 7 | Analyse de faisabilité | [`07_analyse_faisabilite.md`](07_analyse_faisabilite.md) | 1.8, 1.9 |
| 8 | Première estimation des coûts et délais | [`08_couts_delais.md`](08_couts_delais.md) | 1.8, 1.10 |

## Statut de validation — à lire avant d'utiliser ces documents

| Élément | Statut |
|---|---|
| Le produit existe et fonctionne | **Oui** : backend FastAPI/PostgreSQL, 317 tests, 14 migrations, 76 tables, moteur de décision en 9 étapes. Voir `documentation/lot6_dossier_documentaire_et_recette.md`. |
| Les utilisateurs ont été interrogés | **Non** : aucune interview formelle n'est tracée à ce jour. Le guide et le protocole sont dans `03_analyse_utilisateurs.md`. Les besoins décrits sont des hypothèses à confirmer. |
| Le marché a été étudié sur sources publiques | **Oui**, sources datées et citées dans `02_etude_marche.md`. Les prix des concurrents ne sont pas publics. |
| Le modèle économique est validé | **Non** : trois scénarios sont proposés dans `08_couts_delais.md`, aucun n'est testé commercialement. |
| Une banque s'est engagée | **Non** : aucun pilote signé à ce jour. |
| Le cadrage réglementaire est complet | **Partiel** : plafonds d'usure et loi n°2013-450 vérifiés ; définition du défaut, conservation et instruction d'externalisation restent à obtenir de la banque. Voir `documentation/audit_2026/01_verification_faits.md`. |

Ces documents ne remplacent pas les décisions de la banque. Toute valeur
marquée **[Hypothèse]** doit être validée avant d'être présentée comme un
engagement.

## Suite

Les livrables de conception (cahier des charges, user stories, rôles, parcours,
wireframes, maquettes, prototype, architecture, schéma de base, API, règles
métier, sécurité, tests, planning) sont dans
`documentation/phase2_conception/README.md`.

## Documents liés

- `documentation/audit_2026/` — audit technique et réglementaire du produit.
- `documentation/lot6_dossier_documentaire_et_recette.md` — dossier de recette.
- `documentation/exploitation/` — exploitation, sauvegarde, registre des traitements.
- `documentation/data_dictionary.xlsx` — dictionnaire des données.
