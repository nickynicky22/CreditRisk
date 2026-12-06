# Livrable 1 — Environnement de développement

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étapes couvertes** : 3.1.1 à 3.1.7.

---

## 1. Statut

| Étape | Élément | Statut |
|---|---|---|
| 3.1.1 | Outils installés | **Fait** (versions vérifiées ci-dessous) |
| 3.1.2 | Configuration du projet | **Fait** (`.env.example` complets, garde-fous au démarrage) |
| 3.1.3 | Structure du projet | **Fait** (backend, frontend, deploy, documentation, scripts) |
| 3.1.4 | Git | **Fait** (`.gitignore`, `.gitattributes`, `.editorconfig`, `main`) |
| 3.1.5 | Dépôt GitHub | **Fait** : https://github.com/nickynicky22/creditrisk-ai (privé) |
| 3.1.6 | Règles de code | **Fait** : ruff (backend), oxlint (frontend), CI de lint |
| 3.1.7 | Environnements local, test, staging | **Fait** : dev, test, staging, production |

---

## 2. 3.1.1 — Outils

### 2.1 Versions vérifiées sur le poste

| Outil | Version | Usage |
|---|---|---|
| Python | 3.11.9 | Backend FastAPI |
| pip | 24.0 | Dépendances Python |
| Node.js | 24.18.0 (CI : 22) | Frontend Vite |
| npm | 11.16.0 | Dépendances frontend |
| Git | 2.56.0 | Versionnement |
| Docker | 29.9.3 | PostgreSQL, piles de test et de production |
| GitHub CLI | 2.106.0 | Création du dépôt, authentification |
| PostgreSQL | 16 (image Docker) | Base de données |
| ruff | 0.17.6 | Lint Python |

### 2.2 Installation sur une nouvelle machine

Prérequis : Windows avec Git Bash, ou Linux/macOS.

```bash
# Python 3.11+ et Node 22+
python --version
node --version

# Backend
cd backend
python -m venv venv
venv/Scripts/activate            # Windows
# source venv/bin/activate       # Linux/macOS
pip install -r requirements-dev.txt

# Frontend
cd ../frontend
npm ci

# Base de développement
cd ..
docker compose up -d db
```

**PostgreSQL local** : une instance 16 est acceptable à la place du conteneur.
Le compte applicatif ne doit pas avoir le droit DDL ; les migrations
s'exécutent avec un compte propriétaire.

---

## 3. 3.1.2 — Configuration

### 3.1.1 Fichiers de configuration

| Fichier | Portée | Versionné |
|---|---|---|
| `.env.example` (racine) | Rappel : chaque application lit son propre `.env` | Oui (modèle) |
| `backend/.env.example` | Base, session, rôles, MFA, IA, audit, SSO | Oui (modèle) |
| `frontend/.env.example` | `VITE_API_BASE_URL` | Oui (modèle) |
| `deploy/prod.env.example` | Compose de production | Oui (modèle) |
| `deploy/staging.env.example` | Compose de staging | Oui (modèle) |
| `backend/.env` | Secrets locaux | **Non** (ignoré) |
| `frontend/.env` | URL locale | **Non** (ignoré) |
| `deploy/*.env` | Secrets d'exploitation | **Non** (ignoré) |

**Règle** : aucun `.env` réel n'est suivi par Git. Vérifié par
`git ls-files | grep '.env'` : seuls les `.env.example` apparaissent.

### 3.2.2 Variables structurantes

| Variable | Défaut | Rôle |
|---|---|---|
| `APP_ENV` | `development` | `development` / `recette` / `production` |
| `DATABASE_URL` | base locale | Connexion PostgreSQL |
| `JWT_SECRET_KEY` | — | Signature des sessions (≥ 32 caractères) |
| `SESSION_COOKIE_SECURE` | `false` | `true` en HTTPS |
| `CORS_ORIGINS` | `http://localhost:5173` | Origines autorisées, jamais `*` en production |
| `API_DOCS_ENABLED` | `false` | Interdit en production |
| `DECISION_ROLES` | `supervisor,credit_committee` | Rôles décisionnaires |
| `MFA_REQUIRED_ROLES` | 5 rôles | Double authentification |
| `AI_MODE` | `disabled` | IA hors décision |
| `AUDIT_EXPORT_MODE` | `json` | Export du journal |

### 3.2.3 Garde-fous

Au démarrage en production, l'application **refuse** de démarrer si :

- la documentation API est activée ;
- le secret JWT est faible ou repris d'un exemple ;
- le mot de passe de base est faible ;
- la durée de session sort de 5–480 minutes ;
- `CORS_ORIGINS` contient `*`.

Ces contrôles sont dans `app/config.py` et `app/main.py`, et sont testés.

---

## 4. 3.1.3 — Structure du projet

```
CreditRisk_AI/
├── backend/               API FastAPI
│   ├── app/
│   │   ├── auth/          authentification et contrôle d'accès
│   │   ├── models/        SQLAlchemy (75 tables)
│   │   ├── routers/       12 routeurs HTTP
│   │   ├── schemas/       contrats Pydantic
│   │   ├── services/      métier
│   │   └── referentiel/   règles PM-2026.1
│   ├── alembic/           14 migrations
│   ├── scripts/           seed, exploitation
│   ├── tests/             31 fichiers, 317 tests
│   ├── pyproject.toml     configuration ruff
│   └── requirements*.txt
├── frontend/              React + Vite
│   ├── src/               pages, composants, api, types
│   └── nginx/             configuration du proxy
├── deploy/                modèles d'environnement, certificats
├── documentation/         cadrage, conception, exploitation, audit
├── scripts/               archive propre, tests de charge
├── .github/workflows/     CI
├── docker-compose.yml     développement
├── docker-compose.test.yml
├── docker-compose.staging.yml
└── docker-compose.prod.yml
```

---

## 5. 3.1.4 — Git

### 5.1 État

| Élément | Valeur |
|---|---|
| Branche courante | `main` |
| Remote | `origin` → `nickynicky22/creditrisk-ai` |
| Fichiers suivis | ~275 avant la phase 3 |
| Fins de ligne | normalisées par `.gitattributes` |
| Secrets | aucun `.env` suivi |

### 5.2 Fichiers ajoutés

- **`.gitattributes`** : `text=auto`, LF pour le code, CRLF pour les scripts
  Windows, binaire pour PDF/images/archives.
- **`.editorconfig`** : UTF-8, LF, indentation 2 espaces (4 en Python),
  largeur 100 en Python, pas de trim sur Markdown.
- **`.gitignore`** : déjà présent (secrets, venv, node_modules, dist, logs,
  storage, archives).

### 5.3 Conventions de commit

Format : `type(scope): impératif court`.

| Type | Usage |
|---|---|
| `feat` | Fonctionnalité |
| `fix` | Correction |
| `chore` | Outillage, dépendances |
| `docs` | Documentation |
| `test` | Tests |
| `refactor` | Réorganisation sans changement de comportement |

Le corps explique **pourquoi**, pas seulement quoi. Une migration ou un
changement de sécurité doit être signalé dans le message.

### 5.4 Règles

- Ne jamais commiter un `.env`, un certificat, un dump ou une sauvegarde.
- Ne jamais réécrire l'historique d'une branche partagée.
- Une branche par sujet : `feat/…`, `fix/…`, `docs/…`.
- Avant de pousser : lint + tests concernés.

---

## 6. 3.1.5 — Dépôt GitHub

| Élément | Valeur |
|---|---|
| URL | https://github.com/nickynicky22/creditrisk-ai |
| Visibilité | **Privé** |
| Remote | `origin` |
| Branche suivie | `main` |
| CI | GitHub Actions (`.github/workflows/ci.yml`) |

Cloner :

```bash
git clone https://github.com/nickynicky22/creditrisk-ai.git
cd creditrisk-ai
```

Le dépôt est privé : un accès doit être accordé nominativement. Aucun secret
n'est présent dans l'historique ajouté ; les valeurs de test sont des
identifiants jetables déclarés dans `.gitleaks.toml`.

---

## 7. 3.1.6 — Règles de code

### 7.1 Backend — ruff

Configuration : `backend/pyproject.toml`.

| Paramètre | Valeur |
|---|---|
| Version cible | Python 3.11 |
| Largeur de ligne | 100 |
| Règles actives | `E9`, `F63`, `F7`, `F82` |
| Portée | `app/` et `tests/` |

**Pourquoi ce socle** : il bloque les erreurs réelles (syntaxe, nom indéfini,
comparaison suspecte) sans imposer un reformatage massif d'un code déjà
testé. L'élargissement (imports inutilisés, complexité, annotations) est un
chantier séparé, à mener avec revue.

Commande :

```bash
cd backend
./venv/Scripts/python.exe -m ruff check app tests
```

**Correction apportée** : `app/routers/loans.py` utilisait une variable locale
`status`, qui masquait le module `status` de FastAPI. Sur un dossier
introuvable, le chemin 404 levait une erreur avant d'envoyer la réponse. La
variable est renommée `knowledge_status` ; le test HTTP du routeur passe.

### 7.2 Frontend — oxlint

Configuration : `frontend/.oxlintrc.json` (React, TypeScript, oxc).

```bash
cd frontend
npm run lint
```

État : 0 erreur, 1 avertissement `react/only-export-components` sur
`AuthContext.tsx` (export d'un hook à côté du provider). Avertissement accepté :
le découpage n'apporte pas de valeur ici.

### 7.3 Conventions

| Sujet | Règle |
|---|---|
| Langue | Français pour les libellés, l'anglais pour le code |
| Montants | FCFA, police tabulaire, jamais de flottant pour un calcul monétaire |
| Dates | UTC en base, heure locale à l'affichage |
| Erreurs | Message en clair, pas de fuite d'information |
| Secrets | Jamais dans le code, les logs ou les tests versionnés |
| Migrations | Une migration par changement de schéma, réversible |
| Tests | Un test de refus pour chaque contrôle d'accès |
| Commentaires | Expliquent le pourquoi, pas le quoi |
| Fichiers | ≤ 100 caractères par ligne en Python |

### 7.4 CI

| Job | Contenu |
|---|---|
| `lint-backend` | ruff (installé en 0.17.6) |
| `tests-backend` | migrations, descente/remontée, tests (AI_MODE avec et sans) |
| `frontend` | oxlint puis build TypeScript/Vite |
| `audit-dependances` | pip-audit, npm audit |
| `detection-secrets` | gitleaks sur l'historique et l'arbre |
| `archive-propre` | archive sans secrets, contrôlée |
| `build-images` | images Docker, utilisateur non root, sonde de vivacité |

---

## 8. 3.1.7 — Environnements

| Environnement | Fichier | Base | Usage |
|---|---|---|---|
| **Local** | `docker-compose.yml` | PostgreSQL locale | Développement quotidien |
| **Test** | `docker-compose.test.yml` | `creditrisk_test` éphémère | CI et recette automatisée |
| **Staging** | `docker-compose.staging.yml` | `creditrisk_staging` | Préproduction, validation |
| **Production** | `docker-compose.prod.yml` | `creditrisk_ai` | Exploitation |

### 8.1 Local

```bash
docker compose up -d db
cd backend && uvicorn app.main:app --reload
cd frontend && npm run dev
```

- API : http://localhost:8000
- Interface : http://localhost:5173

### 8.2 Test

```bash
docker compose -f docker-compose.test.yml up --build \
  --abort-on-container-exit --exit-code-from api-test
```

La base est détruite avec `down -v`. Les identifiants sont jetables.

### 8.3 Staging

```bash
cp deploy/staging.env.example deploy/staging.env
# remplacer les valeurs
docker compose --env-file deploy/staging.env \
  -f docker-compose.staging.yml up -d --build
```

- Ports par défaut : 8080 (HTTP) et 8443 (HTTPS).
- `APP_ENV=production` : les garde-fous de production s'appliquent.
- Base et ports distincts de la production.

### 8.4 Production

```bash
cp deploy/prod.env.example deploy/prod.env
docker compose --env-file deploy/prod.env \
  -f docker-compose.prod.yml up -d --build
```

Seul le proxy publie des ports. La base et l'API restent sur le réseau interne.

### 8.5 Variables par environnement

| Variable | Local | Test | Staging | Production |
|---|---|---|---|---|
| `APP_ENV` | development | test | production | production |
| `API_DOCS_ENABLED` | true possible | false | false | false (forcé) |
| `SESSION_COOKIE_SECURE` | false | false | true | true |
| `AI_MODE` | disabled | disabled | disabled | disabled |
| Secrets | locaux | jetables | coffre | coffre |

---

## 9. Vérifications exécutées

| Commande | Résultat |
|---|---|
| `ruff check app tests` | **All checks passed** (0 erreur) |
| `python -c "import app.main"` | OK |
| `npm run lint` | 0 erreur, 1 avertissement |
| `pytest tests/test_lot_http_endpoints.py -q` | **3 réussis** |
| `docker compose -f docker-compose.staging.yml --env-file deploy/staging.env.example config` | valide |
| `docker compose -f docker-compose.prod.yml --env-file deploy/prod.env.example config` | valide |
| `git ls-files` (recherche `.env`) | seuls les modèles suivis |

---

## 10. Points ouverts

| Point | Pourquoi | Suite |
|---|---|---|
| Pas de hook pre-commit | Le lint dépend de la CI | Ajouter `pre-commit` avec ruff et oxlint |
| Pas de formateur Python imposé | Reformatage massif non souhaité | `ruff format` sur une branche dédiée |
| Dette de style (68 imports inutilisés, 9 noms ambigus) | Hors périmètre du socle | Nettoyage progressif, fichier par fichier |
| Staging sans certificat réel | Le certificat dépend du nom d'hôte | Fournir `deploy/certs` avant déploiement |
| Pas de test de charge en CI | Coût | Job nocturne ou manuel |
| Couverture non mesurée | `pytest-cov` installé, seuil non fixé | Fixer un seuil après mesure |
| Docker non démarré sur le poste lors de la vérification | `docker compose config` ne nécessite pas le démon | Démarrer Docker avant les tests d'intégration |

---

## 11. Checklist nouvel arrivant

- [ ] Cloner le dépôt privé et demander l'accès.
- [ ] Installer Python 3.11+, Node 22+, Docker, Git.
- [ ] `pip install -r backend/requirements-dev.txt`.
- [ ] `npm ci` dans `frontend`.
- [ ] Copier les `.env.example` et renseigner les valeurs locales.
- [ ] `docker compose up -d db` puis `alembic upgrade head`.
- [ ] Lancer `ruff check`, `npm run lint`, `pytest -q`.
- [ ] Lire `documentation/phase2_conception/09_architecture_technique.md`.
- [ ] Ne jamais commiter un secret ; vérifier `git status` avant de pousser.
