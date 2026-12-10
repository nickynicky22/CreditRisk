# Phase 3 — Développement

Ce dossier documente la mise en place et l'exploitation de l'environnement de
développement de **CreditRisk AI** (étape 3.1).

**Date** : 6 décembre 2026.

| Livrable | Fichier | Étapes 3.1.x |
|---|---|---|
| Environnement de développement | [`01_environnement_developpement.md`](01_environnement_developpement.md) | 3.1.1 à 3.1.7 |

## Dépôt

- GitHub : https://github.com/nickynicky22/creditrisk-ai (privé)
- Branche principale : `main`
- CI : `.github/workflows/ci.yml` (lint, tests PostgreSQL, build frontend,
  audit des dépendances, détection de secrets, images Docker)

## Ce qui existait déjà

Le projet était déjà initialisé : dépôt Git, arborescence backend/frontend,
`.env.example`, Docker Compose de développement, de test et de production,
CI, `.gitignore` et configuration gitleaks.

## Ce qui a été ajouté au titre de la phase 3.1

- `backend/pyproject.toml` — configuration ruff (erreurs bloquantes).
- `backend/requirements-dev.txt` — ruff, pip-audit, pytest-cov.
- `.editorconfig` et `.gitattributes` — conventions et fins de ligne.
- `docker-compose.staging.yml` et `deploy/staging.env.example` — staging.
- Jobs de lint dans la CI (ruff côté backend, oxlint côté frontend).
- Correction d'un nom de variable qui masquait le module `status` de FastAPI
  sur le chemin 404 de la mise à jour de connaissance client.
- Création du dépôt GitHub privé et publication de `main`.
- Remplacement de `python-jose` par `PyJWT` (bibliothèque maintenue) pour la
  signature et la vérification des jetons.
- Recalage des séquences du seed de référence (`setval`) pour éviter un conflit
  de clé primaire à la synchronisation suivante.
- Sonde `/health/ready` ajoutée au job `build-images` de la CI, avec une base
  migrée avant le démarrage du conteneur.
- Actions GitHub montées de `checkout@v4`, `setup-python@v5` et `setup-node@v4`
  vers `@v7`. Ces versions tournent sur Node.js 24, car Node.js 20 n'est plus
  disponible sur les runners depuis le 23 septembre 2026.
- Actions tierces épinglées sur l'empreinte de commit complète (SHA) au lieu
  d'un tag. Un tag peut être déplacé, un commit non. Le commentaire `# v7`
  garde la version lisible ; `git ls-remote <dépôt> refs/tags/v7` donne le SHA.

## Ce qui a été ajouté au titre de la phase 3.2 (frontend)

- `src/components/ui/` — quatre composants réutilisables : `Button`, `TextField`,
  `Alert` et `TableShell`. Les champs portent libellé, aide et erreur reliés par
  `aria-describedby`.
- En-tête adaptatif : menu déroulant sous 768 px, cible tactile de 36 px,
  `aria-expanded` et libellé sur le bouton.
- Tableaux dans un conteneur `overflow-x-auto` : ils défilent au lieu de déborder.
- Marges de page `px-4` / `sm:px-6` / `md:px-10` et grilles de formulaire en une
  colonne sur mobile.
- Messages d'état en `role="alert"` (erreur) ou `role="status"` (succès), et
  chargement de session visible au lieu d'une page blanche.
- Lien d'évitement « Aller au contenu », focus visible sur tous les éléments,
  couleur minérale assombrie pour un contraste ≥ 4,5:1 sur l'ivoire.
- Validation côté client de la demande de crédit : client, type de prêt,
  montant, durée, taux. Le focus va au premier champ fautif.
- Découpage du code par page (`React.lazy` + `Suspense`) et préconnexion aux
  polices. Le paquet d'entrée passe sous 310 kB.

## Vérifications

| Contrôle | Résultat |
|---|---|
| `ruff check app tests` | 0 erreur |
| `python -c "import app.main"` | OK |
| `npm run lint` | 0 erreur, 1 avertissement (fast refresh) |
| `npm run build` | OK, 38 fichiers vérifiés par TypeScript |
| Page de connexion à 390 px | affichée, pas de défilement horizontal |
| `pytest tests/test_lot_http_endpoints.py` | 3 réussis |
| `docker compose config` (staging et production) | valides |
