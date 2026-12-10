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

## Ce qui a été ajouté au titre de la phase 3.3 (backend)

- `app/errors.py` — format d'erreur unique : `detail` (message français),
  `error.code`, `error.request_id`, et `errors[]` pour la validation. Un conflit
  structuré est renvoyé tel quel. Une erreur imprévue répond 500 sans détail
  technique ; l'identifiant de requête relie la réponse au journal.
- Messages de validation traduits : champs manquants, bornes, formats, énumérations.
- `app/services/notifications.py` — envoi des notifications client par SMTP
  (`smtplib`, STARTTLS ou SSL). Désactivé par défaut : sans configuration,
  aucun appel réseau, seule la trace d'audit est écrite.
- Un changement de statut de dossier tente l'envoi après le commit. Le résultat
  est tracé (`CLIENT_NOTIFICATION_SENT` ou `CLIENT_NOTIFICATION_FAILED`) et un
  échec ne défait jamais le statut.
- Garde-fou de démarrage : `NOTIFICATIONS_ENABLED=true` exige `SMTP_HOST` et
  `SMTP_FROM` ; `SMTP_SSL` et `SMTP_STARTTLS` sont exclusifs.

## Ce qui a été ajouté au titre de la phase 3.5 (fonctionnalités métier)

Les quatre fonctionnalités principales du cahier des charges sont déjà
livrées. Cette section les recense, avec leur point d'entrée et leurs limites.

| N° | Fonctionnalité | État | Point d'entrée |
|---|---|---|---|
| 3.5.1 | Client et dossier : fiche personne physique et personne morale, refus des doublons, pièces justificatives, co-emprunteur et caution | Livré | `routers/customers.py`, `documents_upload.py`, `participants.py` |
| 3.5.2 | Analyse et décision : moteur en 9 étapes, capacité de remboursement et stress, TEG/TAEG, taux d'usure, éligibilité, analyse financière, décision de comité | Livré | `services/decision_engine.py`, `affordability.py`, `pricing.py`, `eligibility.py`, `business_analysis.py` |
| 3.5.3 | Politique et gouvernance : référentiel de règles, versionnement, instantané par dossier, dérogations, délégations, codes de refus, séparation des tâches, journal chaîné | Livré | `rule_registry.py`, `rule_versioning.py`, `derogations.py`, `delegations.py`, `audit.py` |
| 3.5.4 | Pilotage et reporting : tableau de bord, états mensuels PDF et XLSX, rapport de dossier, résultats observés, équité, qualité des données | Livré | `routers/dashboard.py`, `reporting.py`, `lot4b_completion.py` |
| 3.5.5 | Fonctionnalités secondaires : sécurité des sessions, MFA, SSO de démonstration, administration des utilisateurs, export des données d'une personne, assistant IA hors décision, notifications email | Livré, avec limites | `auth/`, `mfa.py`, `sso.py`, `users.py`, `ai_assistant.py`, `notifications.py` |
| 3.5.6 | Intégration globale : 80 routes branchées dans `main.py`, 9 modules d'appel et 11 pages dans l'interface, audit sur chaque action sensible, test du parcours complet | Livré | `app/main.py`, `frontend/src/api/`, `tests/test_lot3c_parcours.py` |

**Limites connues** :

- TEG calculé sur des mensualités constantes ; les flux datés irréguliers ne sont pas gérés.
- Bureau de crédit simulé ; aucun accès réel à la BCEAO ou à Creditinfo.
- Détection de fraude limitée à des règles internes.
- PD, LGD et EAD présents mais non calibrés : ils ne doivent pas être affichés comme des mesures.
- Matrice de délégation à remplir par la banque ; le contrôle, lui, fonctionne.
- Antivirus sur les pièces déposées : absent.
- Core banking et annuaire d'entreprise : non branchés (V1).
- Notification email : envoi SMTP codé et testé avec un faux serveur, désactivé par défaut, non éprouvé chez un fournisseur réel.

## Ce qui a été ajouté au titre de la phase 3.6 (fonctionnalités transversales)

L'authentification, les erreurs et les journaux étaient déjà complets. Trois
manques ont été comblés, et un défaut de sécurité corrigé.

- **Téléchargement des pièces** — `GET /customers/{id}/documents/{doc_id}/download`
  contrôle l'accès à la fiche, puis renvoie le fichier. Le chemin de stockage est
  vérifié comme étant sous `storage/documents`. Chaque téléchargement écrit une
  trace `CONSULTATION`.
- **Chemin de stockage masqué** — `file_path` ne figure plus dans les réponses
  de l'API. Seuls le nom d'origine et le type de pièce sont exposés.
- **Mon compte** — `PATCH /auth/me` change le nom affiché, `POST /auth/password`
  change le mot de passe après vérification de l'ancien. Les autres sessions du
  compte sont révoquées ; la session courante est relancée. Page `/compte`.
- **Administration** — `GET /users/{id}/sessions` liste les sessions actives,
  `POST /users/{id}/reset-password` réinitialise un mot de passe et révoque les
  sessions. Un administrateur ne peut pas réinitialiser le sien par cette voie.
  La page Comptes affiche ces deux actions.
- **Notifications internes** — table `internal_notifications` (migration `0015`),
  API `/notifications` (liste, compteur non lu, marquage lu), page
  `/notifications` et compteur dans la navigation. Un dossier transmis pour
  revue ou validation notifie les superviseurs de son agence ; un dossier
  d'entreprise notifie aussi la direction PME. L'auteur de l'action n'est jamais
  notifié.

**Limites qui restent** : notification cliente par email désactivée par défaut
(voir 3.3.8) ; pas d'antivirus sur les pièces déposées ; pas de récupération de
mot de passe par email (« mot de passe oublié »), la réinitialisation passe par
un administrateur.

## Vérifications

| Contrôle | Résultat |
|---|---|
| `ruff check app tests` | 0 erreur |
| `python -c "import app.main"` | OK |
| `npm run lint` | 0 erreur, 1 avertissement (fast refresh) |
| `pytest -q` (suite complète) | 335 réussis, 0 échec |
| `npm run build` | OK, 38 fichiers vérifiés par TypeScript |
| Page de connexion à 390 px | affichée, pas de défilement horizontal |
| `pytest tests/test_lot_http_endpoints.py` | 3 réussis |
| `docker compose config` (staging et production) | valides |
