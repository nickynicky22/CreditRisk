# CreditRisk AI

Application d'instruction du risque de crédit pour personnes physiques et
personnes morales : collecte du dossier, KYC, bureau de crédit, capacité de
remboursement, scoring, politique de crédit, décision humaine tracée, suivi des
résultats observés et gouvernance des règles.

## Architecture réelle

- **Backend** : FastAPI (Python), SQLAlchemy, PostgreSQL.
- **Authentification** : sessions serveur, rôles métier, MFA, périmètre d'agence.
- **Migrations** : Alembic, 14 révisions (dernière : `0014_audit_action_vocabulary`).
- **Base** : 76 tables.
- **Tests** : 317 tests backend (pytest), exécutés contre un schéma PostgreSQL
  isolé `creditrisk_test`.
- **Interface** : dossier `frontend/` ; le backend expose l'API consommée.

## Démarrage backend

```bash
cd backend
python -m venv venv
venv/Scripts/activate          # Windows
pip install -r requirements.txt
# renseigner backend/.env (DATABASE_URL, SECRET_KEY, etc.)
python -m alembic upgrade head
uvicorn app.main:app --reload
```

Documentation OpenAPI désactivée par défaut ; l'activer explicitement avec
`API_DOCS_ENABLED=true` hors production.

## Tests

```bash
cd backend
./venv/Scripts/python.exe -m pytest -q
```

Les tests utilisent le schéma `creditrisk_test`, jamais les données de
développement. Voir `backend/tests/conftest.py`.

## Archive livrable propre

```bash
python scripts/build_clean_archive.py --output dist/creditrisk-ai-clean.zip --check
```

L'archive exclut les secrets (`.env`), certificats, sauvegardes, bases locales,
caches et dépendances. La procédure de rotation des secrets est décrite dans
`documentation/exploitation/rotation_secrets.md`.

## Lots livrés

- **2B** — éligibilité des personnes physiques : âge, domiciliation du salaire,
  ancienneté, CDD, titre de séjour, incidents, nombre d'engagements, plage
  produit. Les seuils sont lus dans
  `backend/app/referentiel/business_rules_pm_2026_1.json`.
- **2C** — versionnement persistant des règles (création par le rôle Risques,
  approbation par un second rôle), dérogations plafonnées à 10 points de DTI,
  code de refus obligatoire (R01–R14), taux de dérogation corrigé.
- **2D** — dépôt de pièces contrôlé (PDF/JPEG/PNG, 5 Mo, stockage hors racine
  publique), blocage des pièces expirées ou rejetées, KYC bloquant, participants
  co-emprunteur/caution.
- **4B** — saisie des résultats observés, concordance analyste/outil, rapport
  d'équité par segment et produit, rejeu du jeu de recette.
- **6** — présente documentation, réécrite à partir du code et des tests.

## Mode démonstration

La page de connexion propose deux modes : **Accès rapide à la démo** (compte de
démonstration dédié) et **Tester sans compte** (mode démo libre). Les deux
ouvrent une session sans identifiant, isolée dans un schéma PostgreSQL propre au
visiteur et supprimée à la sortie ou à l'expiration. Voir
`documentation/mode_demo.md` et la section « Mode démonstration » de
`backend/.env.example`.

## Limites connues

- Le bureau de crédit est simulé (aucun accès BCEAO/Creditinfo réel).
- Les modèles PD/LGD/EAD restent des sorties de règles non calibrées ; elles ne
  sont pas présentées comme des probabilités bancaires.
- Le rejeu du jeu de recette contrôle la cohérence des attendus et la version du
  référentiel ; il ne reconstitue pas un dossier complet pour chaque entrée.
- L'IA cloud est désactivée par défaut et interdite sur des données réelles.

## Documentation

- `documentation/phase1_cadrage/README.md` — livrables de la phase 1 : idée,
  étude de marché, analyse des utilisateurs, proposition de valeur, liste des
  fonctionnalités, MVP, faisabilité, coûts et délais.
- `documentation/phase2_conception/README.md` — livrables de la phase 2 :
  cahier des charges, user stories, rôles et permissions, parcours,
  arborescence, wireframes, maquettes, prototype, architecture, schéma de
  base, API, règles métier, sécurité, tests et planning.
- `documentation/phase3_developpement/README.md` — environnement de
  développement, conventions de code, Git et environnements local, test,
  staging et production.
- `documentation/lot6_dossier_documentaire_et_recette.md` — dossier documentaire,
  recette et limites.
- `backend/README.md` — exploitation du backend.
