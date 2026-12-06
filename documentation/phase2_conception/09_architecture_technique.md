# Livrable 9 — Architecture technique

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étapes couvertes** : 2.10 architecture, 2.11 choix technologiques.

**Portée** : ce document décrit l'architecture **réelle** du dépôt. La cible à
moyen terme est décrite dans
`documentation/audit_2026/04_architecture_cible.md` ; les deux ne doivent pas
être confondus.

---

## 1. Vue d'ensemble

```
                    Réseau bancaire (agents)
                             │  HTTPS
                    ┌────────▼─────────┐
                    │  proxy (nginx)   │  sert le build React
                    │  TLS, /api       │  et reverse-proxy /api
                    └────────┬─────────┘
                             │ HTTP interne
                    ┌────────▼─────────┐
                    │  api (FastAPI)   │  uvicorn, 1 processus
                    │  auth, métier,   │
                    │  audit           │
                    └───┬──────────┬───┘
                        │          │
             ┌──────────▼──┐   ┌───▼─────────────┐
             │ PostgreSQL  │   │ stockage pièces │
             │ 16          │   │ (volume local)  │
             └─────────────┘   └─────────────────┘
```

Trois conteneurs en production (`docker-compose.prod.yml`) : `db`, `api`,
`proxy`. Seul le proxy publie des ports (80/443). La base et l'API ne sont
joignables que sur le réseau interne du compose.

---

## 2. Composants

| Composant | Technologie | Rôle |
|---|---|---|
| Frontend | React 19, TypeScript 6, Vite 8, Tailwind 4, React Router 7, Axios, Recharts | Interface SPA |
| Reverse proxy | Nginx (image construite depuis `frontend/`) | Sert les fichiers statiques, proxy `/api`, TLS |
| API | FastAPI 0.141, Uvicorn 0.52, Pydantic 2 | Endpoints, validation, permissions |
| ORM | SQLAlchemy 2 | Modèles, transactions |
| Base | PostgreSQL 16 | Données métier, audit, référentiels |
| Migrations | Alembic 1.20, 14 révisions | Schéma versionné |
| Authentification | JWT en cookie HttpOnly, sessions serveur, TOTP | Accès nominatif |
| Documents | Stockage local UUID, contrôle de signature | Pièces justificatives |
| Observabilité | Journal structuré JSON, `X-Request-ID`, `/health` | Exploitation |

---

## 3. Architecture backend

```
app/
├── main.py              application, middlewares, routeurs
├── config.py            paramètres (Pydantic Settings), garde-fous production
├── database.py          moteur, session, Base
├── auth/                dépendances, contrôle d'accès, mots de passe, JWT
├── routers/             12 routeurs HTTP
├── services/            métier : moteur, règles, tarification, dérogations…
├── models/              17 modules, 75 tables
├── schemas/             contrats Pydantic
├── referentiel/         règles PM-2026.1 (JSON)
└── management/          commandes d'administration
```

### 3.1 Chaîne de traitement d'une requête

```
Requête
  → CORS (origines explicites)
  → X-Request-ID (repris ou généré)
  → en-têtes de sécurité (nosniff, DENY, no-store, HSTS en HTTPS)
  → authentification (cookie HttpOnly ou Bearer)
  → validation Pydantic
  → contrôle de rôle et de périmètre
  → service métier
  → transaction PostgreSQL
  → journal d'audit (si écriture métier)
  → réponse JSON
```

### 3.2 Modules métier

| Module | Responsabilité |
|---|---|
| `decision_engine.py` | Orchestration des 9 étapes |
| `eligibility.py` | Éligibilité personne physique |
| `affordability*.py` | Endettement, reste à vivre, stress |
| `pricing.py` | TEG/TAEG actuariel |
| `teg.py` | Contrôle du plafond d'usure |
| `business_analysis.py` | Ratios et analyse PM |
| `rule_registry.py` | Synchronisation du référentiel |
| `rule_versioning.py` | Cycle de vie des versions |
| `derogations.py` | Dérogations et plafonds |
| `delegations.py` | Délégation PME |
| `access.py` | Périmètre de lecture et décision |
| `sessions.py` / `mfa.py` | Sessions et double authentification |
| `audit.py` / `integrity.py` | Journal chaîné |
| `fraud.py` / `bic.py` | Fraude et bureau de crédit (simulés) |

---

## 4. Architecture frontend

```
src/
├── App.tsx              routage
├── api/                 client Axios, clients par domaine, pagination
├── context/             AuthContext (session, rôle)
├── components/          Layout, StatCard, CreditDNA, AnnotationTag…
├── pages/               11 pages
├── types/               types miroir des schémas Pydantic
└── lib/                 formatage FCFA, dates, libellés
```

**Choix** : SPA sans rendu serveur. Raison : l'outil est interne, derrière un
réseau bancaire, avec peu d'utilisateurs simultanés. Le SEO n'a aucun sens
ici. Une SPA simplifie le déploiement derrière Nginx et évite un serveur Node
en production.

---

## 5. Choix technologiques

| Choix | Alternative écartée | Raison |
|---|---|---|
| PostgreSQL | MySQL, SQLite, Oracle | Transactions, contraintes, JSONB, `ARRAY`, privilèges fins ; gratuit |
| FastAPI | Django, Flask | Typage, validation Pydantic, OpenAPI généré, faible surcharge |
| SQLAlchemy 2 + Alembic | SQL brut | Modèles testables, migrations versionnées |
| React + Vite | Angular, Vue, Next.js | Écosystème, build rapide, SPA interne |
| Tailwind 4 | Bibliothèque de composants | Contrôle du design, pas de dépendance lourde |
| JWT en cookie HttpOnly | JWT en localStorage | Résistant au XSS, sessions révocables |
| Nginx | Traefik, Caddy | Standard, maîtrisé, configuration lisible |
| Docker Compose | Kubernetes | Trois services, une instance par banque |
| Stockage local | S3/MinIO | Pas de dépendance cloud, contrainte ARTCI |
| IA désactivée | LLM en décision | Indéfendable sans validation ; transfert de données |

**Versions** : voir `backend/requirements.txt` et `frontend/package.json`.
Aucune dépendance payante.

---

## 6. Données et flux

### 6.1 Flux d'instruction

```
1. POST /customers            → customers + tables liées
2. POST /customers/{id}/documents/upload → fichier + document_attachments
3. POST /loans                → loan_applications (+ contrôle TAEG)
4. POST /loans/{id}/transition → decision_engine_steps (9 lignes)
5. moteur                     → credit_scores, affordability_assessments,
                                 decision_reasons, instantané de règles
6. décision                   → credit_decisions + application_status_transitions
7. audit                      → audit_logs chaîné
8. suivi                      → observed_results, loan_payments
```

### 6.2 Instantané de règles

À l'instruction, la carte `rule_code → rule_version_id` est enregistrée dans
le dossier. Toute décision ultérieure peut être rejouée avec la politique de
l'époque.

### 6.3 Stockage des pièces

- Nom UUID, hors racine publique.
- Signature binaire vérifiée (PDF, JPEG, PNG).
- Taille maximale 5 Mo.
- Aucun accès direct par URL : téléchargement via l'API, après contrôle de
  périmètre.

---

## 7. Déploiement

### 7.1 Environnements

| Environnement | Fichier | Particularités |
|---|---|---|
| Développement | `docker-compose.yml` | PostgreSQL, API avec rechargement, Vite |
| Test | `docker-compose.test.yml` | Base isolée, exécution des tests |
| Production | `docker-compose.prod.yml` | 3 services, TLS, secrets obligatoires |

### 7.2 Production

```
cp deploy/prod.env.example deploy/prod.env   # renseigner les secrets
docker compose --env-file deploy/prod.env -f docker-compose.prod.yml up -d --build
```

Garde-fous au démarrage (`config.py`, `main.py`) :

- refus si `APP_ENV=production` et `API_DOCS_ENABLED=true` ;
- refus si `JWT_SECRET_KEY` est faible ou d'exemple ;
- refus si le mot de passe de base est faible ;
- refus si la durée de session sort de 5–480 minutes ;
- refus de `CORS_ORIGINS=*` en production.

### 7.3 Santé et supervision

| Point | Usage |
|---|---|
| `GET /health` | Vivacité |
| `GET /health/live` | Processus |
| `GET /health/ready` | Base accessible |
| `X-Request-ID` | Corrélation des journaux |
| Journal JSON | Requêtes, refus, erreurs |

---

## 8. Sécurité d'architecture

| Mesure | État |
|---|---|
| Cookie HttpOnly, SameSite=strict, Secure en production | En place |
| Session serveur, inactivité 15 min, révocation | En place |
| MFA TOTP pour les rôles décisionnaires | En place |
| Cloisonnement par portefeuille / agence | En place |
| Contrôle d'accès centralisé (`access.py`) | En place |
| En-têtes de sécurité | En place |
| Journal chaîné | En place |
| Chiffrement au repos | À la charge de l'infrastructure |
| Antivirus sur les pièces | Absent |
| Pentest | À réaliser avant pilote |

Détail : livrable 13.

---

## 9. Limites connues de l'architecture

| Limite | Conséquence | Évolution |
|---|---|---|
| Un seul processus API | Pas de haute disponibilité | Réplicas + load balancer si besoin |
| Pas de file de messages | Notifications différées limitées | File simple en V1 |
| Stockage local | Sauvegarde et rétention à organiser | Volume dédié chiffré |
| Pas de cache | Lectures répétées coûteuses à grand volume | Cache si volumétrie > 1 000 dossiers/mois |
| Pas de multi-tenant | Une instance par banque | Acceptable et préférable pour l'ARTCI |
| BIC simulé | Pas de données externes | API fournisseur en V1 |
| Pas de connecteur core banking | Ressaisie | Import de fichier en V1 |
| Pas de modèle statistique | Pas de PD calibrée | Après 12–24 mois de données |

---

## 10. Décisions d'architecture (ADR courts)

| N° | Décision | Statut |
|---|---|---|
| ADR-01 | Une seule API monolithique, pas de microservices | Acceptée |
| ADR-02 | Règles en base versionnée, pas dans le code | Acceptée |
| ADR-03 | Aucune IA dans le chemin de décision | Acceptée |
| ADR-04 | Cookie HttpOnly plutôt que jeton en localStorage | Acceptée, mise en œuvre |
| ADR-05 | Installation chez la banque plutôt que SaaS | Acceptée |
| ADR-06 | PostgreSQL plutôt qu'un moteur propriétaire | Acceptée |
| ADR-07 | Pas de connexion core banking synchrone | Acceptée, import en V1 |
| ADR-08 | Un instantané de règles par dossier | Acceptée, non négociable |
