# Backend CreditRisk AI

API FastAPI d'instruction du crédit, adossée à PostgreSQL.

## Prérequis

- Python 3.11+
- PostgreSQL 18 (base `creditrisk_ai`)
- Rôles : `creditrisk_app` (applicatif, sans DDL) et un rôle administrateur pour
  les migrations.

## Installation et migration

```bash
cd backend
python -m venv venv
venv/Scripts/activate
pip install -r requirements.txt
python -m alembic upgrade head
```

Si le rôle applicatif n'a pas le droit DDL, lancer la migration avec le rôle
administrateur :

```bash
DATABASE_URL='postgresql+psycopg2://<admin>:<mot_de_passe>@localhost:5432/creditrisk_ai' \
  python -m alembic upgrade head
```

Dernière révision : `0011_schema_convergence` (convergence des index et de
`collateral.expiry_date` avec les modèles).

## Lancement

```bash
uvicorn app.main:app --reload
```

Points de contrôle : `GET /health` et `GET /health/ready`.

## Organisation

- `app/routers/` — endpoints HTTP (clients, prêts, gouvernance 2C, suivi 4B,
  participants, dépôt de pièces).
- `app/services/` — moteur de décision, éligibilité, politique, tarification,
  versionnement, dérogations, suivi.
- `app/models/` — modèle de données SQLAlchemy (77 tables).
- `app/referentiel/` — référentiel versionné des règles, source unique des seuils.
- `app/services/rule_registry.py` — synchronise `decision_rules` depuis le JSON,
  crée les versions de référence et fournit les IDs appliqués aux décisions.
- `alembic/versions/` — 16 révisions de schéma (tête : `0016_drop_legacy_role_check`).
- `tests/` — 324 tests, schéma isolé `creditrisk_test`.

## Lots 2B/2C/2D/4B

- Éligibilité : `app/services/eligibility.py`, seuils lus dans le JSON, dossier
  incomplet lorsqu'une donnée indispensable manque.
- Versionnement : `app/services/rule_versioning.py` ; une version doit être
  approuvée par un autre rôle que son auteur. La contrainte unique
  `(rule_code, version)` empêche deux créations concurrentes de la même version ;
  `parent_version` trace la version précédente de la même règle. Une version
  approuvée hors référentiel est conservée comme override lors des
  synchronisations suivantes.
- Source unique : `app/services/rule_registry.py` aligne au démarrage les seuils
  numériques de `decision_rules` sur le JSON `PM-2026.1` et crée une
  `RuleVersion` de référence par règle. Chaque décision enregistre la carte
  `rule_code → RuleVersion.id` dans `applied_rule_versions` ; une décision
  manuelle reprend la trace de la dernière décision automatique.
- Dérogations : `app/services/derogations.py`, plafond de 10 points de DTI,
  motif écrit, séparation des tâches.
- Pièces et participants : `app/routers/documents_upload.py`,
  `app/routers/participants.py`.
- Suivi : `app/routers/lot4b_completion.py` (résultats observés, concordance,
  équité, rejeu du jeu de recette).

## Tests

```bash
./venv/Scripts/python.exe -m pytest -q
```

Le harnais recrée le schéma `creditrisk_test` et y copie uniquement les tables
de référence depuis `public`. Aucune donnée de développement n'est modifiée.

## Limites

- Bureau de crédit simulé.
- PD/LGD/EAD non calibrées, non exposées comme mesures bancaires.
- IA cloud interdite sur données réelles ; mode par défaut sans appel réseau.
