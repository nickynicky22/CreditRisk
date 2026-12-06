# Journal du LOT 5B — Authentification d'entreprise et journal non modifiable

Date de rédaction : 27 novembre 2026 (lot réalisé antérieurement).
Périmètre : rôle issu d'un annuaire (SSO), double authentification des rôles
privilégiés, expiration de session, révocation, chaîne d'audit, mode local.

---

## 1. Modules concernés

| Fichier | Rôle |
|---|---|
| `backend/app/routers/auth.py` | `/auth/login`, `/mfa/enroll`, `/mfa/confirm`, `/mfa/verify`, `/logout`, `/sessions/revoke`, `/sso/*` |
| `backend/app/services/sso.py` | Validation du retour d'annuaire, mapping groupe → rôle |
| `backend/app/services/mfa.py` | Secret TOTP, vérification du code |
| `backend/app/services/sessions.py` | Session serveur, `last_seen_at`, révocation |
| `backend/app/services/login_protection.py` | Verrouillage après échecs (P0-1) |
| `backend/app/services/password_policy.py` | Politique de mot de passe |
| `backend/app/services/audit.py` | Écriture chaînée (`chain_sequence`, `prev_hash`, `entry_hash`), `verify_audit_chain` |
| `backend/app/models/security.py` | Sessions, tentatives de connexion |
| `backend/scripts/verify_audit_integrity.py` | Recopie de la vérification en ligne de commande |
| `backend/tests/test_lot5b_auth_audit.py` | 9 tests |

La migration SQL `0008_lot5b_auth_audit_immuable.sql` a été retirée au profit de la
chaîne Alembic (bloc D). L'immuabilité **renforcée** (déclencheurs, révocation de
droits, ancrage externe) reste une **proposition non appliquée** : voir
`documentation/exploitation/audit_immutabilite.md`.

## 2. Comportement obtenu

- **Rôle depuis un groupe** : le retour SSO porte des groupes ; le mapping
  (`sso_group_role_mapping`, par exemple `credit-auditors:auditor`) désigne le
  rôle. Un groupe inconnu ne donne aucun rôle privilégié.
- **MFA obligatoire** pour `admin`, `supervisor`, `pme_director`,
  `credit_committee`, `compliance_officer` (`mfa_required_roles`). La connexion
  rend `mfa_required = true` et un `mfa_challenge` ; **aucune session complète**
  n'est délivrée avant le second facteur.
- Un jeton de défi MFA (portée `mfa`) présenté en `Authorization` est refusé en
  `401` sur les routes métier : il ne vaut pas session.
- **Cycle MFA** : `enroll` rend le secret, `confirm` (ou `verify`) valide le code
  TOTP et ouvre la session.
- **Inactivité** : `session_inactivity_minutes = 15`. Une session dont
  `last_seen_at` a plus de 16 minutes est refusée en `401`.
- **Révocation** : `POST /auth/sessions/revoke` invalide immédiatement le jeton
  utilisé (`401` ensuite).
- **Chaîne d'audit** : `verify_audit_chain` rend `ok = true` sur une chaîne
  intacte, et `ok = false` avec `entry_hash_mismatch` ou `prev_hash_mismatch`
  après altération directe d'une ligne.
- **Mode local** : `local_login_enabled = false` ⇒ `POST /auth/login` rend `403`
  avec un message indiquant que la connexion locale est désactivée ; le SSO reste
  disponible.

## 3. Tests — exécution réelle du 27 novembre 2026

```bash
cd backend
AI_MODE=disabled ./venv/Scripts/python.exe -m pytest tests/test_lot5b_auth_audit.py
# 9 passed, 1 warning
```

## 4. Hypothèses à valider

- La liste des rôles soumis au MFA est une proposition. Le RSSI doit la confirmer,
  ainsi que la durée d'inactivité de 15 minutes.
- Le mapping groupe → rôle est un paramètre de configuration : la banque doit
  fournir les noms réels de ses groupes d'annuaire.
- Le SSO livré est **démonstratif** (`/auth/sso/demo/*`) : aucun connecteur OIDC
  réel n'est configuré ni testé contre un annuaire bancaire.
- La chaîne d'audit **détecte** une altération ; elle ne l'empêche pas. Un compte
  capable d'écrire dans `audit_logs` peut recalculer les empreintes.

## 5. Limites

- Aucun test ne couvre un vrai fournisseur d'identité (pas d'annuaire disponible).
- Les déclencheurs PostgreSQL interdisant `UPDATE`/`DELETE` sur `audit_logs` ne sont
  pas appliqués ; le rôle applicatif conserve aujourd'hui ses droits d'écriture.
- L'ancrage périodique hors base n'existe pas : une réécriture complète et cohérente
  de la chaîne resterait indétectable.
- Le test d'altération remet à zéro `chain_sequence` et redémarre la séquence dans
  la base de test : c'est une manipulation de test, jamais une procédure
  d'exploitation.
- Aucun écran MFA n'a été parcouru dans un navigateur ; seul le contrat d'API est
  testé.
