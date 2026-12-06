# Livrable 4 — Parcours utilisateurs

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.5.

Chaque parcours indique : l'acteur, les écrans, les appels API, le résultat
attendu et les branches d'erreur. Les routes correspondent au frontend réel
(`frontend/src/App.tsx`).

---

## P1 — Connexion et double authentification

| # | Acteur | Écran | Action | API |
|---|---|---|---|---|
| 1 | Utilisateur | `/login` | Saisit e-mail et mot de passe | `POST /auth/login` |
| 2 | Système | — | Vérifie le verrouillage (5 échecs → 15 min) | — |
| 3 | Système | `/login` | Si MFA requise, demande le code | `POST /auth/mfa/verify` |
| 4 | Utilisateur | `/login` | Saisit le code TOTP | — |
| 5 | Système | `/` | Crée la session, pose le cookie HttpOnly | — |

**Branches d'erreur**

| Cas | Résultat |
|---|---|
| Identifiants faux | Message unique, tentative journalisée |
| Compte verrouillé | 429 + `Retry-After` |
| Code TOTP faux | Refus, compteur de tentatives |
| Session expirée (15 min) | 401, retour `/login` |

---

## P2 — Création d'un client personne physique

| # | Acteur | Écran | Action | API |
|---|---|---|---|---|
| 1 | Analyste | `/customers` | Clique « Nouveau client » | `GET /customers` |
| 2 | Analyste | `/customers/new` | Choisit « Personne physique » | — |
| 3 | Analyste | formulaire | Saisit identité, ménage, emploi, revenus, charges, engagements | `POST /customers` |
| 4 | Système | formulaire | Contrôle les doublons (pièce normalisée) | — |
| 5 | Analyste | `/customers/:id` | Dépose les pièces | `POST /customers/{id}/documents/upload` |
| 6 | Analyste | `/customers/:id` | Vérifie les statuts et l'expiration | `GET /customers/{id}/documents` |

**Branches d'erreur**

| Cas | Résultat |
|---|---|
| Pièce déjà utilisée | 409, message explicite |
| Format de pièce non autorisé | 415 |
| Pièce > 5 Mo | 413 |
| Champ obligatoire manquant | 422 avec champ |

---

## P3 — Instruction d'un dossier

| # | Acteur | Écran | Action | API |
|---|---|---|---|---|
| 1 | Analyste | `/loans/new` | Choisit le client et le produit | `GET /loan-types` |
| 2 | Analyste | `/loans/new` | Saisit montant, durée, taux, frais | `POST /loans` |
| 3 | Système | — | Contrôle le TAEG contre l'usure | — |
| 4 | Analyste | `/loans/:id` | Lance l'analyse | `POST /loans/{id}/transition` |
| 5 | Système | `/loans/:id` | Exécute les 9 étapes, fige l'instantané | — |
| 6 | Analyste | `/loans/:id` | Consulte règles passées/échouées | `GET /loans/{id}` |
| 7 | Analyste | `/loans/:id` | Transmet au comité ou au superviseur | `POST /loans/{id}/transition` |

**Résultat** : dossier en `en_revue` ou `en_attente_validation`, avec
instantané de règles et étapes journalisées.

---

## P4 — Refus motivé

| # | Acteur | Écran | Action | API |
|---|---|---|---|---|
| 1 | Système | `/loans/:id` | Signale la règle bloquante (code, seuil, valeur, version) | — |
| 2 | Analyste | `/loans/:id` | Ouvre la décision | — |
| 3 | Comité | `/loans/:id` | Choisit « Refuser » | — |
| 4 | Comité | `/loans/:id` | Sélectionne un code R01–R14 | `POST /lot2c/refus-code` |
| 5 | Comité | `/loans/:id` | Enregistre la décision | `POST /loans/{id}/committee-decision` |
| 6 | Système | — | Écrit la décision, le motif, l'auteur, la version | — |

**Règle** : sans code de refus valide, la décision est rejetée (422).

---

## P5 — Dérogation

| # | Acteur | Écran | Action | API |
|---|---|---|---|---|
| 1 | Analyste | `/loans/:id` | Constate un écart de DTI | — |
| 2 | Analyste | panneau dérogation | Saisit un motif (≥ 20 caractères) | `POST /lot2c/derogations` |
| 3 | Système | — | Vérifie plafond (10 points), usure, statut | — |
| 4 | Superviseur | `/loans/:id` | Approuve ou refuse | `POST /lot2c/derogations/{id}/approve` |
| 5 | Système | — | Trace demandeur, approbateur, motif, écart | — |

**Branches d'erreur** : écart > 10 points, motif trop court, demandeur =
approbateur, TAEG non conforme → refus.

---

## P6 — Décision en comité

| # | Acteur | Écran | Action | API |
|---|---|---|---|---|
| 1 | Comité | `/loans/:id` | Ouvre le dossier en revue | `GET /loans/{id}` |
| 2 | Système | — | Vérifie le rôle, l'agence, la séparation des tâches | — |
| 3 | Comité | `/loans/:id` | Consulte la synthèse et les règles | `GET /loans/{id}/report` |
| 4 | Comité | `/loans/:id` | Décide : approuvé, approuvé sous conditions, refusé | `POST /loans/{id}/committee-decision` |
| 5 | Système | — | Historise la transition, notifie | — |

**Branches d'erreur** : rôle non décisionnaire (403), dossier hors agence
(403), saisisseur ou instructeur (403).

---

## P7 — Audit et rejeu

| # | Acteur | Écran | Action | API |
|---|---|---|---|---|
| 1 | Auditeur | `/loans` | Recherche le dossier de mars | `GET /loans` |
| 2 | Auditeur | `/loans/:id` | Ouvre l'historique | `GET /loans/{id}/history` |
| 3 | Auditeur | `/loans/:id` | Consulte la version de règles appliquée | `GET /loans/{id}` |
| 4 | Auditeur | `/reports` | Vérifie l'équité et la concordance | `GET /lot4b/fairness` |
| 5 | Auditeur | `/loans/:id` | Exporte le rapport | `GET /loans/{id}/report` |

**Objectif** : reconstituer une décision en moins de 10 minutes.

---

## P8 — Suivi des résultats observés

| # | Acteur | Écran | Action | API |
|---|---|---|---|---|
| 1 | Back-office | `/loans/:id` | Ouvre le suivi de remboursement | `GET /loans/{id}` |
| 2 | Back-office | `/loans/:id` | Saisit remboursement, retard ou défaut 90 j | `PATCH /loans/{id}/repayment` |
| 3 | Back-office | `/loans/:id` | Enregistre le résultat observé | `POST /lot4b/observed-results` |
| 4 | Risques | `/reports` | Consulte les indicateurs trimestriels | `GET /lot4b/indicators` |

**Règle** : un analyste ne peut pas modifier le suivi de remboursement.

---

## P9 — Administration des comptes

| # | Acteur | Écran | Action | API |
|---|---|---|---|---|
| 1 | Admin | `/admin/users` | Liste les comptes | `GET /users` |
| 2 | Admin | `/admin/users` | Crée un compte (rôle, agence) | `POST /users` |
| 3 | Admin | `/admin/users` | Modifie rôle, agence ou état | `PATCH /users/{id}` |
| 4 | Système | — | Interdit l'accès au contenu des dossiers | — |

---

## P10 — Parcours d'erreur transverses

| Situation | Comportement attendu |
|---|---|
| Session expirée | 401, redirection `/login`, message unique |
| Accès hors périmètre | 403, message sans révéler l'existence du dossier |
| Dossier incomplet | Statut `incomplet`, liste des manques |
| KYC bloquant | Décision impossible, motif affiché |
| Pièce obligatoire expirée | Analyse non fiable, blocage |
| Service indisponible | Message explicite, aucune décision enregistrée à moitié |
| Double clic sur « décider » | Idempotence par statut, pas de double décision |

---

## 11. Carte des parcours

```
Connexion ─▶ Tableau de bord ─┬─▶ Clients ─▶ Fiche ─▶ Pièces
                              │                 └─▶ Dossier ─▶ Analyse
                              ├─▶ Demandes ─▶ Dossier ─▶ Analyse ─▶ Revue
                              │                                   ├─▶ Décision
                              │                                   └─▶ Dérogation
                              ├─▶ Rapports ─▶ Indicateurs / Équité / Exports
                              ├─▶ Méthode
                              └─▶ Comptes (admin)
```
