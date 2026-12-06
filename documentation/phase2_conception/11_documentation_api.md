# Livrable 11 — Documentation API

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.13.

**Spécification complète** : [`api/openapi.json`](api/openapi.json), généré
depuis l'application (72 chemins, 58 schémas).

---

## 1. Conventions

| Élément | Règle |
|---|---|
| Base URL (production) | `https://<serveur>/api` |
| Base URL (développement) | `http://localhost:8000` |
| Format | JSON, UTF-8 |
| Authentification | Cookie `creditrisk_session` (HttpOnly) ou `Authorization: Bearer` |
| Documentation interactive | Désactivée par défaut ; `API_DOCS_ENABLED=true` hors production |
| Versionnement | Pas de préfixe `/v1` à ce jour ; à introduire avant toute intégration tierce |
| Identifiants | UUID |
| Montants | Entiers ou décimaux en FCFA |
| Dates | ISO 8601, UTC en stockage |
| Erreurs | `{"detail": "..."}` avec code HTTP explicite |

### 1.1 En-têtes utiles

| En-tête | Sens |
|---|---|
| `X-Request-ID` | Corrélation ; repris s'il est fourni, sinon généré |
| `X-Total-Count` | Nombre total d'éléments paginés |
| `X-Total-Pages` | Nombre de pages |
| `X-Page` / `X-Page-Size` | Page courante et taille |
| `Retry-After` | Délai après un verrouillage (429) |

### 1.2 Codes d'erreur

| Code | Signification |
|---|---|
| 400 | Requête mal formée |
| 401 | Non authentifié ou session expirée |
| 403 | Rôle ou périmètre insuffisant |
| 404 | Ressource inexistante ou hors périmètre |
| 409 | Conflit (doublon, usure, état incompatible) |
| 413 | Pièce trop volumineuse |
| 415 | Format de pièce non autorisé |
| 422 | Validation métier ou schéma |
| 429 | Trop de tentatives de connexion |
| 500 | Erreur interne (journalisée avec `request_id`) |

---

## 2. Domaines et endpoints

### 2.1 Authentification (`/auth`)

| Méthode | Chemin | Rôle | Description |
|---|---|---|---|
| POST | `/auth/login` | public | Connexion, pose le cookie |
| POST | `/auth/logout` | authentifié | Révoque la session |
| GET | `/auth/me` | authentifié | Profil courant |
| POST | `/auth/register` | admin | Création de compte |
| POST | `/auth/mfa/enroll` | authentifié | Enrôlement TOTP |
| POST | `/auth/mfa/confirm` | authentifié | Confirmation TOTP |
| POST | `/auth/mfa/verify` | défi | Vérification TOTP |
| POST | `/auth/sessions/revoke` | authentifié | Révocation |
| GET | `/auth/sso/authorize` | public | Début OIDC |
| GET | `/auth/sso/callback` | public | Retour OIDC |
| GET | `/auth/sso/config` | public | Configuration SSO |
| GET/POST | `/auth/sso/demo/*` | public | Démonstration SSO |

### 2.2 Clients (`/customers`)

| Méthode | Chemin | Rôle | Description |
|---|---|---|---|
| GET | `/customers` | tous | Liste paginée, filtrée par périmètre |
| POST | `/customers` | analyst | Création |
| GET | `/customers/{id}` | selon périmètre | Fiche détaillée |
| GET | `/customers/{id}/export` | compliance, auditor | Export DSAR |
| GET/POST | `/customers/{id}/commitments` | analyst | Engagements |
| GET/POST | `/customers/{id}/financials` | analyst | États financiers |
| GET/POST | `/customers/{id}/stakeholders` | analyst | Dirigeants |
| GET/POST | `/customers/{id}/top-clients` | analyst | Concentration |
| GET | `/customers/{id}/business-analysis` | selon périmètre | Ratios |
| GET | `/customers/{id}/business-completeness` | selon périmètre | Complétude |
| GET | `/customers/{id}/documents` | selon périmètre | Pièces |
| POST | `/customers/{id}/documents` | analyst | Pièce (métadonnées) |
| POST | `/customers/{id}/documents/upload` | analyst | Upload fichier |
| PATCH | `/customers/{id}/documents/{doc}/status` | analyst | Statut |

### 2.3 Dossiers (`/loans`, `/loan-types`)

| Méthode | Chemin | Rôle | Description |
|---|---|---|---|
| GET | `/loan-types` | authentifié | Produits |
| GET | `/loans` | tous | Liste filtrée |
| POST | `/loans` | analyst | Création (contrôle TAEG) |
| GET | `/loans/{id}` | selon périmètre | Détail |
| GET | `/loans/{id}/history` | selon périmètre | Transitions |
| GET | `/loans/{id}/report` | selon périmètre | Rapport PDF |
| POST | `/loans/{id}/transition` | analyst | Changement d'état |
| POST | `/loans/{id}/committee-decision` | décision | Décision |
| POST | `/loans/{id}/guarantee-validate` | décision | Validation garanties |
| PATCH | `/loans/{id}/repayment` | back-office, supervisor | Suivi |
| GET | `/loans/{id}/business-analysis` | selon périmètre | Analyse PM |
| GET/POST | `/loans/{id}/client-knowledge` | analyst | Connaissance client |
| GET/POST | `/loans/{id}/participants` | analyst | Co-emprunteur, caution |

### 2.4 Gouvernance (`/lot2c`)

| Méthode | Chemin | Rôle | Description |
|---|---|---|---|
| POST | `/lot2c/versions` | risques | Créer une version |
| GET | `/lot2c/versions/{rule_code}` | authentifié | Historique |
| POST | `/lot2c/versions/{id}/approve` | approbateur | Approuver |
| POST | `/lot2c/version` | risques | Créer (alias) |
| GET | `/lot2c/version/{rule_code}` | authentifié | Lire (alias) |
| POST | `/lot2c/derogations` | analyst, supervisor… | Demander |
| GET | `/lot2c/derogations/{application_id}` | selon périmètre | Lister |
| POST | `/lot2c/derogations/{id}/approve` | approbateur | Approuver |
| POST | `/lot2c/delegation/check` | authentifié | Vérifier la délégation |
| POST | `/lot2c/refus-code` | décision | Valider un code R01–R14 |

### 2.5 Suivi (`/lot4b`)

| Méthode | Chemin | Rôle | Description |
|---|---|---|---|
| POST | `/lot4b/observed-results` | back-office | Saisir un résultat |
| GET | `/lot4b/observed-results/{id}` | selon périmètre | Consulter |
| GET | `/lot4b/indicators` | reporting | Indicateurs |
| GET | `/lot4b/fairness` | reporting | Équité |
| POST | `/lot4b/recipe/replay` | reporting | Rejouer la recette |
| POST | `/lot4b/check-forbidden-variables` | reporting | Variables interdites |

### 2.6 Reporting (`/reporting`, `/dashboard`)

| Méthode | Chemin | Rôle | Description |
|---|---|---|---|
| GET | `/dashboard/stats` | authentifié | Indicateurs |
| GET | `/reporting/monthly-states` | reporting | État mensuel |
| GET | `/reporting/monthly-states/export.pdf` | reporting | Export PDF |
| GET | `/reporting/monthly-states/export.xlsx` | reporting | Export XLSX |
| GET | `/reporting/data-quality` | reporting | Qualité |
| GET | `/reporting/profiles/{profil}` | selon profil | Tableaux de bord |
| POST | `/reporting/_guard/mutation-check` | authentifié | Blocage lecture seule |

### 2.7 Administration et santé

| Méthode | Chemin | Rôle | Description |
|---|---|---|---|
| GET/POST | `/users` | admin | Comptes |
| PATCH | `/users/{id}` | admin | Rôle, agence, état |
| GET | `/health`, `/health/live`, `/health/ready` | public | Santé |

### 2.8 IA (hors décision)

| Méthode | Chemin | Rôle | Description |
|---|---|---|---|
| POST | `/ai/loans/{id}/summary` | authentifié | Synthèse, désactivée par défaut |

---

## 3. Exemples

### 3.1 Connexion

```http
POST /auth/login
Content-Type: application/json

{"email": "analyste@banque.ci", "password": "..."}
```

Réponse 200 : cookie `creditrisk_session` posé, corps avec profil et rôle.

### 3.2 Création d'un dossier

```http
POST /loans
Content-Type: application/json

{
  "customer_id": "…",
  "loan_type_id": "…",
  "amount_requested": 8000000,
  "duration_months": 36,
  "interest_rate": 0.12,
  "fees": 120000
}
```

Réponse 201 ou **422** si le TAEG dépasse le plafond d'usure.

### 3.3 Décision

```http
POST /loans/{id}/committee-decision
Content-Type: application/json

{"decision": "refuse", "refusal_code": "R01", "reason": "DTI 0,41 > 0,33"}
```

Réponses possibles : 200, 403 (rôle, agence, séparation des tâches),
422 (code de refus invalide).

---

## 4. Permissions et périmètre

| Groupe | Permission appliquée |
|---|---|
| Clients, dossiers | Périmètre par rôle (voir livrable 3) |
| Décision | `DECISION_ROLES`, agence, séparation des tâches |
| Remboursement | `REPAYMENT_UPDATE_ROLES` |
| Règles | Création `risques`, approbation distincte |
| Reporting | Tous sauf `back_office` |
| Comptes | `admin` uniquement |
| Export DSAR | `compliance_officer`, `auditor` |

Le contrôle est centralisé dans `app/auth/access.py`. Un routeur ne peut pas
« oublier » le contrôle sans que le test correspondant échoue.

---

## 5. Régénérer la documentation

```bash
cd backend
API_DOCS_ENABLED=true ./venv/Scripts/python.exe -c "
import json
from app.main import app
json.dump(app.openapi(), open('../documentation/phase2_conception/api/openapi.json','w',encoding='utf-8'),
          ensure_ascii=False, indent=2)
"
```

Toute évolution d'endpoint doit être suivie de cette régénération. Un écart
entre le JSON et le code est un défaut de livraison.

---

## 6. Limites actuelles

| Limite | Conséquence |
|---|---|
| Pas de versionnement d'URL | Une rupture d'API casserait les intégrations |
| Pas de clé d'API pour systèmes tiers | Seuls les utilisateurs peuvent appeler |
| Pas de limitation de débit générale | Seule la connexion est protégée |
| Pas de webhooks | Les intégrations doivent interroger |
| SSO en mode démonstration | Pas encore branché sur un annuaire bancaire |
| Documentation désactivée en production | Volontaire, mais à remplacer par une doc interne |

Ces limites sont acceptables pour un pilote, pas pour une plateforme ouverte.
