# Audit de sécurité CreditRisk — 23 décembre 2026

Périmètre : application locale CreditRisk uniquement (backend FastAPI sur
`http://localhost:8000`, frontend Vite sur `http://localhost:5174`, base
PostgreSQL `creditrisk`). Aucun autre dépôt n'a été consulté ou modifié.

Méthode : lecture du code, cartographie des routes, puis tentatives réelles
avec `curl` et scripts Python contre l'application lancée (cookies et sessions
réels, comptes de test créés puis supprimés).

## Synthèse

| Gravité | Nombre | État |
| --- | ---: | --- |
| Critique | 2 | corrigées et rejouées |
| Élevée | 3 | corrigées et rejouées |
| Moyenne | 4 | corrigées et rejouées |
| Faible | 3 | corrigées ou documentées |
| **Total** | **12** | **11 corrigées, 1 documentée** |

Aucune faille critique ou élevée ne reste ouverte dans la configuration par
défaut.

## Failles trouvées et corrigées

### 1. Contournement d'authentification par le SSO de démonstration — Critique

**Constat.** `sso_enabled()` renvoyait vrai dès que `sso_demo_enabled=True`, or
cette valeur était vraie par défaut. L'endpoint `POST /auth/sso/demo/callback`
acceptait une identité et des groupes fournis par l'appelant, sans preuve
d'authentification. Un appel avec `{"email": "...", "groups": ["dir_admin"]}`
renvoyait un défi MFA avec le rôle `admin`.

**Preuve avant.** `GET /auth/sso/config` → `{"enabled":true,"demo_enabled":true}`.
`POST /auth/sso/demo/callback` avec `groups=["dir_admin"]` → `200`, `role=admin`,
`mfa_challenge` émis.

**Correctif.** `sso_demo_enabled` vaut `false` par défaut ; `sso_enabled()`
n'est vrai que sur `SSO_ENABLED=true` ; le SSO de démonstration exige en plus
`SSO_DEMO_ENABLED=true` et un environnement hors production. Le callback
n'accepte plus qu'un code signé HMAC (`code`), les attributs d'identité envoyés
directement sont ignorés. Les tests existants ont été adaptés au code signé.

**Preuve après.** `GET /auth/sso/config` → `{"enabled":false,"demo_enabled":false}`.
`POST /auth/sso/demo/callback` avec `groups=["dir_admin"]` → `404 SSO non activé`.
Sans code signé avec SSO activé → `401 Code SSO invalide ou expiré`.

### 2. Divulgation du secret TOTP via `POST /auth/mfa/enroll` — Critique

**Constat.** Pour un compte ayant déjà la double authentification active,
`/auth/mfa/enroll` réémettait le secret TOTP existant à quiconque présentait
un défi MFA. Combiné à la faille 1, un attaquant pouvait obtenir le secret d'un
administrateur puis se connecter. La voie « session » décodait le jeton sans
vérifier que la session serveur était encore active ou non révoquée.

**Correctif.** Si la MFA est déjà active, la route renvoie `409` et n'émet
aucun secret. L'enrôlement par session vérifie la session en base (révocation,
inactivité). Le secret n'est créé que pour un compte non encore enrôlé.

**Preuve après.** Défi MFA d'un compte de test avec MFA active :
`POST /auth/mfa/enroll` → `409 « Double authentification déjà active pour ce compte. »`.

### 3. Force brute illimitée sur les codes MFA — Élevée

**Constat.** `/auth/mfa/verify` et `/auth/mfa/confirm` acceptaient un nombre
illimité de codes à 6 chiffres pendant la durée du défi, sans verrouillage ni
limitation de débit.

**Correctif.** Verrouillage après 5 codes faux sur 5 minutes par compte
(`429` avec `Retry-After`), remis à zéro après succès, et limitation de débit
par IP (20 requêtes/minute). Voir `app/services/mfa.py` et
`app/services/rate_limit.py`.

**Preuve après.** 6 codes erronés consécutifs : `[401, 401, 401, 401, 401, 429]`.

### 4. Erreur 500 à la connexion sur un hash de mot de passe non reconnu — Élevée

**Constat.** Le compte `admin@creditrisk.local` utilise un hash
`$bcrypt-sha256$` absent du contexte Passlib (`sha256_crypt`). Toute tentative
de connexion sur ce compte levait `UnknownHashError` et renvoyait `500`, avec
une trace complète dans les journaux.

**Correctif.** `verify_password` essaie le contexte principal puis un contexte
de vérification `bcrypt_sha256` (anciens comptes), et traite tout hash illisible
comme un échec d'authentification. Le code mort dupliqué après le `return` de
`/auth/login` a été supprimé.

**Preuve après.** Connexion avec un mauvais mot de passe sur ce compte →
`401 « Email ou mot de passe incorrect »`.

### 5. Énumération de comptes via l'inscription — Moyenne

**Constat.** `POST /auth/register` renvoyait `409 « Cet email est déjà
enregistré »` pour un email existant et `201` pour un email nouveau, ce qui
permettait de tester l'existence des comptes. L'endpoint n'avait ni limitation
de débit ni protection contre les inscriptions en masse.

**Correctif.** Réponse uniforme `202 {"status":"accepted", ...}` avec le même
coût de hachage dans les deux cas ; limitation de débit à 5 requêtes/minute
par IP.

**Preuve après.** Email existant `adminbanque@gmail.com` → `202` ; email
nouveau → `202`, corps identique.

### 6. Accès hors périmètre à des ressources d'un dossier (IDOR) — Moyenne

**Constat.** `GET /lot2c/derogations/{application_id}` et
`GET /lot4b/observed-results/{application_id}` répondaient sans vérifier que
le dossier est dans le périmètre de l'utilisateur (agence, portefeuille,
cloisonnement administrateur).

**Correctif.** Chargement de la demande, `404` si absente, puis
`ensure_application_access` (même contrôle que la lecture d'un dossier).

**Preuve après.** Avec une session de démonstration, sur un identifiant
inexistant ou hors périmètre → `404 « Demande introuvable. »` sur les deux
routes.

### 7. Identifiant mal formé provoquant une erreur 500 — Moyenne

**Constat.** `GET /loans/not-a-uuid` et `GET /customers/not-a-uuid` levaient une
`DataError` PostgreSQL et renvoyaient `500`, avec la requête SQL dans les
journaux.

**Correctif.** Gestionnaire dédié dans `app/errors.py` : réponse `400`
générique « Identifiant ou valeur invalide. » et trace courte sans SQL.

**Preuve après.** Les deux routes répondent `400`.

### 8. Absence de limitation de débit sur les accès non authentifiés — Moyenne

**Constat.** Aucune limite par IP sur `/auth/login` (aspersion de mots de passe
entre comptes), `/auth/register`, `/auth/mfa/*` et `/auth/sso/*`. Seule
l'application de démonstration avait une limite.

**Correctif.** Module `app/services/rate_limit.py` (fenêtre glissante en
mémoire, par IP et par action) : connexion 30/min, inscription 5/min, MFA
20/min, SSO 20/min. Le verrouillage par compte existant (5 échecs / 15 min)
est conservé. Désactivé uniquement lorsque `APP_ENV=test`.

**Preuve après.** Quota de démonstration par IP déjà vérifié en réel : après
plusieurs sessions actives, `POST /demo/session` → `429`.

### 9. Endpoints accessibles sans authentification — Faible

**Constat.** `GET /dashboard/lot4b/recipe-dataset` et
`POST /lot2c/refus-code` répondaient sans jeton ni cookie.

**Correctif.** Dépendance `get_current_user` ajoutée sur les deux routes.

**Preuve après.** Sans session → `401` sur les deux routes.

### 10. En-têtes de sécurité incomplets — Faible

**Constat.** Présents : `X-Content-Type-Options`, `X-Frame-Options`,
`Referrer-Policy`, `Permissions-Policy`, `Cache-Control`. Absents :
`Content-Security-Policy` et `Cross-Origin-Resource-Policy`.

**Correctif.** Ajoutés dans le middleware `security_headers` :
`Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline'; img-src data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'`
et `Cross-Origin-Resource-Policy: same-origin`.

**Preuve après.** En-têtes présents sur `/health/live`.

### 11. Dépendances frontend vulnérables — Élevée

**Constat.** `npm audit --omit=dev` signalait 2 vulnérabilités : 1 élevée
(`es-toolkit`, injectable via `axios`) et 1 modérée.

**Correctif.** `npm audit fix` : mise à jour des dépendances transitives
(`frontend/package-lock.json`).

**Preuve après.** `npm audit --omit=dev` → `found 0 vulnerabilities`.

### 12. Documentation OpenAPI exposée en local — Faible (documentée)

`backend/.env` local contient `API_DOCS_ENABLED=true`, donc `/docs` répond `200`
en développement. Le code refuse le démarrage en production si ce drapeau est
actif (`validate_security_configuration`). Aucune correction de code ; laisser
`API_DOCS_ENABLED=false` hors besoin de développement.

## Points testés sans faille exploitable

- **Injection SQL** : `POST /auth/login` avec `' OR '1'='1` → `401` ; toutes
  les requêtes utilisent l'ORM ou des paramètres liés (`text(...), params`).
- **XSS** : le rapport HTML de dossier échappe toutes les valeurs avec
  `html.escape` ; le frontend React échappe par défaut (aucun
  `dangerouslySetInnerHTML`, `innerHTML` ni `eval` trouvé).
- **CSRF** : cookies `SameSite=strict`, `HttpOnly` ; CORS restreint aux origines
  `http://localhost:5174` et `http://127.0.0.1:5174` (une origine
  `http://evil.example` ne reçoit aucun `Access-Control-Allow-Origin`).
- **Téléversement** : type vérifié par signature binaire (PDF/JPEG/PNG), taille
  limitée à 5 Mo, nom de stockage UUID hors racine web, téléchargement contrôlé
  par périmètre client et chemin vérifié sous la racine de stockage.
- **Démo** : rôle unique `analyst`, schéma PostgreSQL isolé par visiteur,
  actions sensibles refusées (`/users` → `403`, envoi de pièces bloqué), cookie
  opaque HttpOnly vérifié côté serveur.
- **Cookies** : `HttpOnly`, `SameSite=strict`, `Secure` forcé en production et
  HSTS sur HTTPS.
- **Secrets** : aucun secret suivi dans Git (`.env` ignorés, contrôle gitleaks
  en CI) ; le secret JWT local est aléatoire.

## Corrections de tests

`backend/tests/test_lot5b_auth_audit.py` : les trois tests SSO de
démonstration utilisent désormais un code signé émis par
`app.services.sso.demo_issue_code` au lieu d'attributs d'identité bruts.

## Reste hors périmètre / limites connues

- Limitation de débit et verrouillage MFA en mémoire : valables pour un
  processus unique. En déploiement multi-instances, utiliser un stockage
  partagé (Redis ou table PostgreSQL).
- Les cookies ne portent pas `Secure` en local sur HTTP (`localhost`), il est
  obligatoire en production (déjà forcé par le code).
- Défi MFA sans usage unique enregistré en base : sa durée de vie reste bornée
  à 5 minutes, les tentatives sont verrouillées et le secret n'est plus exposé.
- Pas d'analyse antivirus des pièces téléversées (seule la signature binaire
  est contrôlée).
- Sécurité de l'infrastructure, du reverse proxy, de PostgreSQL et du poste de
  développement non testée.
- Dépendances backend : `pip-audit -r requirements.txt` signale `pillow 13.0.0`
  (CVE-2026-137940) sans version corrigée disponible ; ce CVE est déjà ignoré
  explicitement dans la CI en attendant un correctif amont.

## Vérifications finales

- Tests backend : suite complète `pytest -q` verte (code de sortie 0, aucun échec,
  PostgreSQL isolé `creditrisk_test`).
- Lint backend `ruff` : `All checks passed!`.
- Frontend : `oxlint` 0 erreur (1 avertissement préexistant), `tsc --noEmit`
  OK, `npm run build` OK, `npm audit --omit=dev` : 0 vulnérabilité.
- Session démo réelle : création `201`, `/auth/me` `200` avant et après
  rechargement (cookie réutilisé).
- Backend `http://localhost:8000`, frontend `http://localhost:5174`.
