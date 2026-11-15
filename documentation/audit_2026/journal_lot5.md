# Journal du LOT 5 — Exploitation et déploiement

Date : 9 novembre 2026.
Périmètre : conteneurs, migrations versionnées, sauvegarde/restauration,
journalisation structurée, intégration continue, reverse proxy HTTPS,
pagination et index des listes, test de charge borné.

Les mesures ci-dessous ont été prises sur le poste de développement
(Windows 11, Docker Desktop, PostgreSQL 16 en conteneur). Elles ne valent pas
pour l'infrastructure cible et ne s'extrapolent pas à une charge bancaire.

---

## 1. Fichiers créés ou modifiés

### Créés

| Fichier | Rôle |
|---|---|
| `backend/alembic/versions/0003_lot5_ordre_listes.py` | Index d'ordre des listes paginées (`/loans`, `/customers`, `/users`), avec descente. |
| `backend/tests/test_lot5_migrations.py` | Montée et descente Alembic dans un schéma jetable contenant des données. |
| `backend/tests/test_lot5_exploitation.py` | Pagination, corrélation, journaux sans donnée personnelle, sondes de santé. |
| `.github/workflows/ci.yml` | Tests backend sur PostgreSQL, build frontend, audits de dépendances, gitleaks, build des images. |
| `.gitleaks.toml` | Règles de détection de secrets et exceptions (modèles, tests, caches). |
| `scripts/load_test_seed.py` | Jeu de données synthétique (comptes, clients, dossiers) pour la recette. |
| `scripts/load_test.py` | Test de charge simple, mesures p50/p95/p99 et débit. |
| `documentation/exploitation/deploiement.md` | Mise en service, environnements, vérifications, retour arrière. |
| `documentation/exploitation/sauvegarde_restauration.md` | Politique, procédures, test de restauration mesuré. |

### Modifiés

| Fichier | Modification |
|---|---|
| `backend/app/observability.py` | `httpx`/`httpcore` réduits aux avertissements : ils journalisaient l'URL complète, query string comprise (donc une recherche client). |
| `backend/app/main.py` | `request_id` attaché explicitement à chaque ligne d'accès, en plus du contexte. |
| `backend/app/routers/users.py` | Liste des comptes paginée (total et page en en-têtes). |
| `backend/scripts/apply_seed.py` | Chemin d'import corrigé : `python scripts/apply_seed.py` échouait sur `import app`. |
| `scripts/backup.sh` | Empreinte SHA-256 écrite avec le nom du fichier seul (la vérification échouait depuis le dossier du dump). |
| `deploy/dev-certs.sh` | Conversion de chemins MSYS neutralisée (un certificat sur deux était produit) et contrôle de complétude. |
| `frontend/package-lock.json` | `npm audit fix` : 4 vulnérabilités hautes de Vite corrigées, 0 restante. |

Déjà présents et conservés : `backend/Dockerfile`, `frontend/Dockerfile`,
`frontend/nginx/default.conf.template`, les trois `docker-compose*.yml`,
`deploy/*.env.example`, `scripts/restore.sh`, `backend/alembic/versions/0002_lot5_index_listes.py`,
`backend/app/pagination.py`.

---

## 2. A — Conteneurs

| Image | Base | Utilisateur | Taille | Vérification |
|---|---|---|---|---|
| API | `python:3.11-slim` | `app` (UID 100) | 400 Mo | `id -u` = 100 ; `/health/live` 200 en 3 s ; `/health/ready` 503 sans base (dégradation correcte) |
| Frontend + proxy | build Node 22 → `nginx-unprivileged:1.27-alpine` | `nginx` (UID 101) | 74,7 Mo | `id -u` = 101 ; `/healthz` 200 ; `nginx -t` OK |
| Base | `postgres:16` | `postgres` (utilisateur de l'image) | — | sonde `pg_isready` |

- Aucun secret n'est copié dans les images : `backend/.dockerignore` exclut
  `.env*` (sauf le modèle), les `venv`, les bases locales, les sauvegardes et
  les certificats.
- Sondes : le conteneur API utilise `/health/live` (le processus répond). La
  disponibilité de la base est vérifiée par `/health/ready`, utilisé par le
  compose et le proxy, jamais comme sonde de conteneur — une base momentanément
  indisponible ne doit pas faire redémarrer l'API en boucle.
- Trois piles compose séparées : développement (rechargement, port 5433),
  test (base jetable + pytest, `--abort-on-container-exit`), production (seul le
  proxy publie des ports, base et API sur le réseau interne).

**Limite mesurée** : sur ce poste, le constructeur BuildKit de Docker Desktop
n'arrive pas à résoudre PyPI ni Docker Hub (échec DNS dans le bac à sable). Les
images ont été construites avec le constructeur historique
(`DOCKER_BUILDKIT=0`). C'est une contrainte de l'environnement local, pas du
dépôt : la CI utilise `docker build` standard sur un runner GitHub.

---

## 3. B — Migrations Alembic

Chaîne actuelle :

| Révision | Contenu |
|---|---|
| `cbbfbeb72e27` | Schéma initial (72 tables, contraintes, clés étrangères). |
| `0002_lot5_indexes` | Index des filtres de listes, de l'historique et de la piste d'audit. |
| `0003_lot5_ordre_listes` | Index d'ordre des listes paginées (date puis identifiant). |

Vérifications exécutées :

1. `alembic upgrade head` sur une base vide : 72 tables, révision `0003`.
2. `alembic downgrade 0002_lot5_indexes` puis `upgrade head` sur une base
   peuplée : les index de 0003 disparaissent puis reviennent, **aucune donnée
   n'est modifiée** (comptages identiques avant/après).
3. `alembic downgrade base` puis `upgrade head` : les tables métier
   disparaissent, puis le schéma est reconstruit à l'identique.

Ces trois séquences tournent dans `backend/tests/test_lot5_migrations.py`, dans
un schéma PostgreSQL jetable (`search_path` porté par l'URL), jamais dans
`public` : la base de développement n'est pas touchée. La CI rejoue en plus
`downgrade base` / `upgrade head` sur le service PostgreSQL avant les tests.

`backend/alembic/env.py` lit uniquement `DATABASE_URL` (ou `.env`) ; aucun mot
de passe n'est écrit dans `alembic.ini`.

**Limite** : la descente de la révision initiale supprime les tables, donc les
données. C'est le comportement attendu d'un retour à zéro, et le document de
déploiement impose une sauvegarde immédiate avant toute descente.

---

## 4. C — Sauvegarde et restauration

Scripts : `scripts/backup.sh` (`pg_dump -Fc`, sommaire vérifié, SHA-256,
rétention) et `scripts/restore.sh` (`RESTORE_CONFIRM=yes`, empreinte vérifiée,
restauration transactionnelle, contrôle des effectifs).

Test réel, base de recette de **50 000 clients et 50 000 dossiers**
synthétiques :

| Étape | Résultat |
|---|---|
| Dump | 4 467 170 octets (4,3 Mio) |
| Sauvegarde | **1 s** |
| Restauration vers une base neuve | **3 s** |
| Empreinte SHA-256 | vérifiée avant restauration |
| Révision restaurée | `0003_lot5_ordre_listes` |
| Effectifs | clients 50 000 → 50 000, dossiers 50 000 → 50 000, comptes 1 → 1, règles 6 → 6 |

Le test a révélé deux défauts, corrigés :

1. l'empreinte était écrite avec un chemin relatif au dépôt ; `restore.sh` la
   vérifiait depuis le dossier du dump et échouait **avant** d'écrire (le
   garde-fou a fonctionné, mais bloquait toute restauration) ;
2. `apply_seed.py` ne s'exécutait pas en `python scripts/apply_seed.py`.

Détail de la politique, du RPO/RTO proposé et de la procédure d'incident :
`documentation/exploitation/sauvegarde_restauration.md`.

---

## 5. D — Journalisation et sondes

Une ligne JSON par événement, champs fermés (`_EXTRA_FIELDS`) : un `extra`
accidentel ne peut pas faire sortir un objet métier complet.

- `request_id` : repris de `X-Request-ID` (posé par le proxy) ou généré, renvoyé
  au client, attaché à chaque ligne d'accès et à la piste d'audit.
- Chemin journalisé **sans query string** : une recherche peut contenir un nom
  ou un numéro de pièce.
- Aucune adresse IP, aucun courriel, aucun nom. Un compte est désigné par
  `account_ref` : HMAC-SHA256 tronqué à 12 caractères, stable pour
  l'installation, non réversible par simple hachage.
- Une exception ne journalise que le **type** (`error`) : le message d'une
  erreur SQL peut contenir des valeurs de lignes.
- `httpx` et `httpcore` sont réduits aux avertissements : ils écrivaient l'URL
  complète, query string comprise. Défaut trouvé par le test, corrigé.
- `uvicorn.access` est désactivé au profit du middleware applicatif.
- Sondes : `/health/live` (sans base), `/health/ready` (SELECT 1, 503 sans
  détail technique), `/health` conservé en alias.

Tests : formateur fermé, erreur sans fuite, référence HMAC stable, ligne
d'accès sans recherche ni IP, échec de connexion sans adresse électronique,
identifiant de contexte, vivacité insensible à la base, disponibilité en 503
muet.

---

## 6. E — Intégration continue

`.github/workflows/ci.yml` (5 tâches, YAML validé) :

| Tâche | Contenu |
|---|---|
| `tests-backend` | Service `postgres:16`, `alembic upgrade head`, seed du référentiel, `downgrade base` → `upgrade head` → seed, `pytest`. |
| `frontend` | `npm ci`, `npm run build` (tsc + vite). |
| `audit-dependances` | `pip-audit -r backend/requirements.txt`, `npm audit --audit-level=high`. |
| `detection-secrets` | gitleaks sur l'historique complet, configuration `.gitleaks.toml`. |
| `build-images` | Images API et proxy, contrôle `id -u` ≠ 0, sonde `/health/live` dans le conteneur. |

Exécutions locales équivalentes :

| Contrôle | Résultat |
|---|---|
| `pytest -q` (base PostgreSQL de recette) | **187 tests, 0 échec** (exit 0) |
| Build frontal | succès (JS 724 ko, 213 ko gzip ; avertissement de taille de bundle) |
| `npm audit --audit-level=high` | 4 vulnérabilités hautes (Vite) → corrigées, **0 restante** |
| gitleaks | **0 fuite** avec la configuration ; les 8 premiers signalements étaient des caches locaux (`.freebuff`, `.venv`) et une constante de test |
| Images Docker | construites ; UID 100 (API) et 101 (proxy) ; sondes OK |

**Limite** : le workflow n'a pas été exécuté sur GitHub dans ce lot (pas de
dépôt distant ni de runner disponible ici). Les commandes qu'il contient ont
été rejouées localement ; l'ordonnancement, les services et les actions GitHub
restent à confirmer au premier passage.

---

## 7. F — Reverse proxy, HTTPS et environnements

- nginx non privilégié (UID 101), HTTP 8080 → redirection 301 vers HTTPS 8443.
- Vérifié sur l'image réelle : `healthz` 200, `301` vers `https://…`, `nginx -t`
  OK, en-têtes HSTS, CSP, `X-Frame-Options: DENY`, `Referrer-Policy`,
  `Permissions-Policy` présents.
- API derrière `/api/` avec retrait du préfixe, `X-Forwarded-Proto`,
  `X-Request-ID` transmis, délais de proxy bornés (5 s connexion, 30 s lecture).
- Seul le proxy publie des ports ; la base et l'API restent sur le réseau
  interne du compose.
- Environnements séparés (dev / test / production) avec fichiers de variables
  distincts, jamais versionnés ; `APP_ENV=production` verrouille les secrets
  faibles et interdit la documentation OpenAPI.
- Document de déploiement et de retour arrière :
  `documentation/exploitation/deploiement.md` (trois niveaux : applicatif,
  schéma, restauration ; critères de déclenchement).

Défaut corrigé : `dev-certs.sh` produisait un certificat sur deux sous Git Bash
(MSYS réécrivait `-subj "/CN=…"` en chemin Windows) et laissait une clé
orpheline ; le script échoue désormais si l'un des deux fichiers manque.

**Limite** : certificat auto-signé pour les essais, pas de renouvellement
automatique ni de test sur un serveur distant.

---

## 8. G — Pagination, index et charge

### Pagination

`backend/app/pagination.py` : 50 lignes par défaut, 200 au maximum, page ≥ 1
(sinon 422). Le corps reste un tableau ; le total et la page sont dans
`X-Total-Count`, `X-Total-Pages`, `X-Page`, `X-Page-Size`, exposés par CORS.
Tri déterministe (date puis identifiant) pour que deux pages ne se recoupent
pas. Appliqué à `/loans`, `/customers` et désormais `/users`.

### Index et effet mesuré

Ajout de `0003_lot5_ordre_listes` : `(submitted_at, id)`,
`(created_at, id)` et `(created_at)` — PostgreSQL les parcourt à l'envers pour
un `ORDER BY … DESC`.

Mesure `EXPLAIN (ANALYZE, BUFFERS)` sur 50 000 dossiers, statistiques à jour :

| Requête | Sans 0003 | Avec 0003 | Plan sans / avec |
|---|---:|---:|---|
| `/loans` page 1 | 50,319 ms | **0,480 ms** | Seq Scan parallèle + tri externe 2 344 ko / Index Scan |
| `/loans` page 10 (offset 450) | 21,421 ms | **2,542 ms** | Seq Scan parallèle + quicksort / Index Scan |

### Test de charge

Outil : `scripts/load_test.py` (httpx asynchrone, session authentifiée réelle).
Scénario : 20 clients concurrents, 30 s, sans temps de réflexion, en rotation
sur quatre lectures (`/loans` page 1 et 10, `/customers` page 1,
`/dashboard/stats`), sur 50 000 clients / 50 000 dossiers, un seul processus
uvicorn, PostgreSQL en conteneur sur la même machine, boucle locale.

| Indicateur | Valeur mesurée |
|---|---|
| Requêtes réussies | 1 574 |
| Erreurs | 0 (0,0 %) |
| Débit global | 51,9 req/s |
| Latence p50 / p95 / p99 | 312 ms / 757 ms / 957 ms |
| Latence maximale | 1 222 ms |
| `/loans` page 1 | 13,0 req/s — p50 295 ms, p95 472 ms, p99 560 ms |
| `/loans` page 10 | 13,0 req/s — p50 300 ms, p95 466 ms, p99 542 ms |
| `/customers` page 1 | 13,0 req/s — p50 241 ms, p95 370 ms, p99 432 ms |
| `/dashboard/stats` | 13,0 req/s — p50 634 ms, p95 930 ms, p99 1 109 ms |

Lecture honnête : le tableau de bord est le point lent (agrégations sur
50 000 dossiers, dont plusieurs `count` et regroupements). Les listes paient
surtout le `count(*)` du total, calculé sans tri ni limite. Ces chiffres
décrivent un plafond de débit sur un poste de développement ; ils ne
constituent ni une capacité de production ni une prévision de charge bancaire.

---

## 9. Tests

```bash
cd backend
venv/Scripts/python.exe -m pytest -q
# 187 passed (exit 0)
```

Nouveaux tests : 18 (11 d'exploitation, 3 de migration comptant plusieurs
séquences, pagination comprise). Ils s'exécutent contre PostgreSQL, comme le
reste de la suite.

```bash
cd frontend && npm run build   # succès
```

---

## 10. Limites et points à valider

1. **Aucun déploiement sur un serveur distant.** Les procédures ont été
   vérifiées localement (images, migrations, sauvegarde/restauration, proxy,
   sondes), pas sur l'infrastructure cible.
2. **Une seule instance.** Pas de haute disponibilité, pas de répartition de
   charge, limite de débit de l'assistant IA en mémoire du processus.
3. **Pas de WAF ni de limitation de débit au proxy.**
4. **Pas d'archivage WAL** : le RPO est l'intervalle entre deux sauvegardes, pas
   une restauration à la seconde.
5. **Copie hors site non automatisée** et **sauvegarde non chiffrée par le
   script** : à couvrir par le stockage de destination.
6. **Test de charge non représentatif d'une banque** : 20 clients, 30 s,
   données synthétiques, boucle locale, un worker. À rejouer en recette avec le
   matériel et le volume cibles.
7. **`pip-audit` non exécuté jusqu'au bout localement** (installation de
   l'outil bloquée par la lenteur du réseau PyPI sur ce poste) ; `npm audit` est
   propre et la CI exécute les deux. Aucune conclusion sur les dépendances
   Python n'est tirée de ce lot.
8. **Aucun contrôle visuel de l'interface** : le frontend a été compilé, pas
   parcouru dans un navigateur dans ce lot.
9. **Certificats auto-signés** pour les essais ; le renouvellement et le
   rechargement de nginx restent à outiller.
10. **RPO/RTO proposés** (24 h / quelques minutes pour la base) : à valider par
    la banque, et à remesurer sur la base réelle.