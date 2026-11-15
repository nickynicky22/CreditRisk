# Journal — LOT 1 (seconde passe) : périmètres et intégrité

**Date** : 29 octobre 2026
**Périmètre** : contrôle d'accès par dossier, séparation des tâches, suivi de
remboursement, verrouillage de connexion, exposition HTTP, configuration de
démarrage, comparatif de session.
**Point de départ** : 77 tests verts (P0, P1, LOT 1 première passe, LOT 2).

---

## 1. Correspondance des rôles

Le vocabulaire de l'énoncé est traduit ainsi, sans renommer les rôles existants
(qui portent déjà des contraintes, des transitions et des tests) :

| Énoncé | Rôle applicatif | Périmètre |
|---|---|---|
| chargé de clientèle | `analyst` | dossiers qu'il a créés |
| superviseur | `supervisor` (nouveau) | dossiers de son agence |
| administrateur | `admin` | gestion des comptes uniquement |
| (existant) | `credit_committee`, `compliance_officer`, `auditor` | visibilité globale |
| back-office remboursement | `back_office` (nouveau) | crédits de son agence |

L'agence est figée **à la saisie** sur le dossier et **à la création** sur la fiche
client. Un compte sans agence ne voit rien par ce canal : aucun droit ne découle
d'un `NULL`.

Les rôles globaux sont une exception explicite et motivée (comité national,
LBC-FT, audit interne), pas un oubli. Si la banque veut les aligner sur l'agence,
il suffit de les retirer de `GLOBAL_VISIBILITY_ROLES`.

---

## 2. Ce qui a été corrigé

### A — Contrôle d'accès par dossier

- `app/auth/access.py` centralise la politique : lecture d'un dossier, liste,
  rapport, décision, suivi de remboursement, statistiques.
- L'administrateur reçoit `403` sur **tout contenu de dossier** (détail, liste,
  clients, rapport, statistiques), y compris les agrégats. Il conserve `/users`.
- Chaque refus écrit une ligne `ACCES_REFUSE` (utilisateur, rôle, agence,
  ressource, identifiant, motif, `request_id`).
- Le rapport est servi par `GET /loans/{id}/report`. **Aucun générateur PDF
  n'existe dans ce dépôt** : la vue imprimable est l'unique surface d'export et
  porte donc le contrôle. Une génération PDF future devra passer par la même
  fonction, pas ouvrir un second chemin de lecture.

### B — Séparation des tâches

- Le chargé de clientèle ne prononce plus de décision finale : les transitions
  `en_revue → approuve/refuse` lui ont été retirées.
- Le superviseur décide, mais uniquement dans son agence ; le comité conserve sa
  compétence transversale.
- Ni le saisisseur ni l'auteur de la dernière instruction (`en_revue`) ne peuvent
  enregistrer la décision finale.
- Règles configurables : `DECISION_ROLES`, `DECISION_REQUIRE_SAME_AGENCY`,
  `SEPARATION_OF_DUTIES_ENABLED`. L'administrateur reste exclu même si la
  configuration le liste : c'est une règle de contrôle interne, pas un réglage.

### C — Suivi de remboursement

- Nouvel endpoint `PATCH /loans/{application_id}/repayment` (le crédit décaissé
  rattaché au dossier).
- Rôles habilités : `REPAYMENT_UPDATE_ROLES` (défaut `back_office,supervisor`),
  **et** crédit dans le périmètre de l'utilisateur.
- Chaque modification écrit une ligne d'audit `REPAYMENT_UPDATE` avec
  `old_values` / `new_values`, l'auteur et le `request_id`.

### D — Verrouillage de connexion

- Fenêtre glissante : `LOGIN_MAX_FAILED_ATTEMPTS` échecs dans
  `LOGIN_ATTEMPT_WINDOW_MINUTES` verrouillent pendant
  `LOGIN_LOCKOUT_MINUTES` (5 / 15 / 15 par défaut).
- Une réussite remet le compteur à zéro ; les échecs hors fenêtre sont ignorés.
- Réponse identique (401, même message) que le compte existe ou non ; réponse
  identique (429 + `Retry-After`) une fois verrouillé.
- Chaque échec (`LOGIN_FAILURE`) et chaque verrouillage (`LOGIN_LOCKOUT`) est
  journalisé ; les tentatives restent en base dans `login_attempts`.
- Un compte désactivé renvoie désormais 401 (et non 403 « Compte désactivé »),
  pour ne pas révéler son existence.

### E — Exposition HTTP

- `/docs`, `/redoc`, `/openapi.json` restent fermés par défaut ; un double verrou
  les ferme en production même si `API_DOCS_ENABLED=true`, et ce cas refuse
  désormais le démarrage.
- `ENVIRONMENT` est accepté comme synonyme de `APP_ENV`.
- CORS est lu exclusivement depuis `CORS_ORIGINS` (`parse_cors_origins`) ; `*`
  reste interdit en production.

### F — Configuration

- `.env.example` réécrit : toutes les variables, commentées, aucune valeur réelle.
- Au démarrage : refus en production d'un secret JWT faible (< 32 caractères,
  marqueur d'exemple, moins de 10 caractères distincts), d'un mot de passe de
  base faible (< 16 caractères ou marqueur d'exemple), d'une documentation
  active, d'une durée de session hors 5–480 minutes. Hors production, les mêmes
  faiblesses sont signalées sans bloquer le poste de développement.
- Un test vérifie que `.env.example` couvre tous les champs de `Settings`.

### G — Session

Voir [comparatif_session_localstorage_cookie.md](comparatif_session_localstorage_cookie.md).
Constat important : le dépôt utilise **déjà** un cookie `HttpOnly` depuis la
première passe du LOT 1 ; l'énoncé supposait `localStorage`. Aucun changement de
mécanisme n'a été fait dans ce lot, conformément à la consigne.

---

## 3. Tests

Ajout de 31 tests de non-régression :

- `tests/test_lot1_perimetres.py` (14) : lecture croisée, listes, statistiques,
  rapport, journalisation, décision, agence, saisisseur, configuration,
  remboursement, audit avant/après.
- `tests/test_lot1_demarrage.py` (17) : 25 échecs, réponse indifférenciée,
  journalisation, seuil configurable, fenêtre, réinitialisation, docs/CORS,
  `.env.example`, secrets faibles.

**Résultat** : `108 passed` (77 existants + 31 nouveaux), code de sortie 0.
**Frontend** : `npm run build` (tsc + vite) réussi.

### Tests existants adaptés (et pourquoi)

| Test | Adaptation | Justification |
|---|---|---|
| `test_secret_correct_accepte_en_production` | secret `"x"*48` remplacé par un secret varié | `"x"*48` n'a qu'un caractère distinct : le LOT 1.F le refuse désormais. L'ancien test validait précisément ce que le durcissement interdit. |
| `_config()` de `TestGardeFousDemarrage` | mot de passe de base robuste | le contrôle couvre aussi `DATABASE_URL` ; `u:p` est un secret faible. |

Aucun autre test n'a été modifié. `test_comite_et_admin_conservent_une_vision_globale`
ne vérifiait que le comité ; l'accès admin est couvert par le nouveau test
`test_administrateur_ne_lit_aucun_contenu`.

---

## 4. Limites et actions restantes

1. ~~**Migration `0003_lot1_perimetres.sql` non appliquée** à la base réelle~~ —
   **appliquée le 30 octobre 2026** avec le propriétaire, en même temps que 0001
   et 0002 (voir `journal_lot2.md` §5). Les colonnes `agency` existent, mais
   restent `NULL` sur les données existantes : le seul compte n'a pas d'agence,
   aucune ne peut donc être déduite.
2. **Aucun PDF** : la vue imprimable couvre le besoin fonctionnel, pas un format
   PDF signé. Un vrai export demandera une bibliothèque et devra réutiliser le
   contrôle d'accès existant.
3. **CSRF** : le cookie est `SameSite=Strict` mais il n'y a pas encore de jeton
   anti-CSRF explicite (voir comparatif).
4. **Révocation** : la déconnexion efface le cookie ; un jeton copié reste
   valable jusqu'à expiration. Pas de table de sessions dans ce lot.
5. **Verrouillage** : journalisé dans les logs applicatifs (`creditrisk.auth`) et
   dans `login_attempts` ; aucun écran d'administration ne permet encore de
   déverrouiller un compte.
6. **Interface** : le rôle superviseur et le droit de décision ont été ajoutés
   aux types et au formulaire, mais aucun parcours navigateur n'a été ouvert
   (vérification par build TypeScript uniquement).
7. **Règle provisoire** : agences, exceptions globales et séparation des tâches
   restent à valider par la banque (contrôle interne et conformité).
