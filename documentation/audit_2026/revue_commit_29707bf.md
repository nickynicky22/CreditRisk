# Revue du commit `29707bf` — 6 décembre 2026

Périmètre : relecture du commit « feat(lots): livrer les blocs D à G et réparer
le chaînage d'audit », simplification du code, vérification des migrations
`0013`/`0014` et achèvement des parcours navigateur du bloc F.

Aucune formule financière n'a été touchée. Les migrations appliquées à la base
locale restent `0014_audit_action_vocabulary`.

## 1. Code mort retiré

Quatre fichiers ajoutés par le commit n'étaient référencés nulle part :

| Fichier | Constat |
|---|---|
| `app/models/alert.py` | Modèle `Alert` absent de `app/models/__init__.py` (seulement cité dans `__all__`), donc non enregistré dans les métadonnées et absent des migrations ; la table `alerts` n'existe pas. |
| `app/models/treatment_log.py` | Même situation ; la table `treatment_logs` n'existe pas. |
| `app/services/notification.py` | `send_decision_notification` n'a aucun appelant ; doublonne `client_notifications.py`, avec un `commit` interne et un `datetime.utcnow()` naïf sur une colonne timezone. |
| `app/services/deadline_checker.py` | `check_overdue_decisions` n'a aucun appelant et importe `Alert` dans la fonction ; l'alerte de délai réellement livrée est `_audit_deadline_if_exceeded` dans `routers/loans.py`. |

Les deux entrées `Alert` et `TreatmentLog` de `__all__` ont été retirées : elles
pointaient vers des noms non importés, ce qui rendait `from app.models import *`
inutilisable.

## 2. Simplifications

- `app/services/audit.py` : la requête de tête de chaîne était écrite deux fois
  (avec et sans `FOR UPDATE`). Elle est extraite dans `_HEAD_QUERY` ; le repli
  applicatif conserve son point de sauvegarde.
- `alembic/versions/0013_audit_chain_sequence.py` : le bloc `DO` de création est
  remplacé par `CREATE SEQUENCE IF NOT EXISTS`, et le recalage par un seul
  `setval(... GREATEST(...))` conditionné à la présence d'une chaîne. Même
  résultat, sans variable PL/pgSQL ni double lecture.

## 3. Vérification des migrations 0013/0014

Schéma PostgreSQL jetable, `alembic upgrade head`, puis cycle
`downgrade 0012_legacy_convergence` → `upgrade head` :

| Étape | Séquence | Colonnes `credit_decisions` | Actions ajoutées dans la contrainte |
|---|---|---|---|
| Après `upgrade head` | `(1, false)` | `deadline`, `notification_sent_at` | les 5 présentes |
| Après `downgrade 0012` | conservée `(1, false)` | absentes | les 5 absentes |
| Après remontée | `(1, false)` | rétablies | les 5 présentes |

Recalage testé séparément : après insertion d'une entrée `chain_sequence = 7`,
descente puis remontée, la séquence vaut `(7, true)` et `nextval` renvoie `8`.
Aucun recul de séquence, aucune réutilisation.

`alembic check` reste sans opération détectée après retrait des modèles morts.

La base locale avait déjà appliqué la version précédente de `0013` ; le schéma
produit est identique. Aucun autre environnement n'a appliqué ce commit, qui
n'a pas été poussé.

## 4. Points relevés, non modifiés

- `POST /users` n'écrit **aucune** entrée d'audit, alors que `PATCH /users/{id}`
  écrit `UPDATE_USER`. La création d'un compte n'est donc pas tracée.
- `POST /users` ne normalise pas l'email en minuscules, contrairement à
  `/auth/register` et à la connexion (`normalize_email`). Un compte créé avec
  une majuscule ne pourrait pas se connecter avec la même adresse.
- `UserCreateByAdmin` hérite d'`EmailStr` : les domaines `.test`/`.local` sont
  refusés par `email-validator`, alors que des comptes existants les utilisent.
  C'est cohérent avec une validation d'adresse réelle, mais à connaître pour les
  jeux de démonstration.
- `GET /loans/{id}` écrit `CONSULTATION` puis `commit` : une lecture modifie la
  base. C'est voulu pour l'audit, mais mérite d'être su.
- Un administrateur peut changer son propre rôle (seule l'auto-désactivation est
  bloquée), ce qui peut laisser l'installation sans administrateur.
- `notification`/`deadline_checker` supprimés ne sont pas remplacés : l'envoi
  réel au client et le balayage périodique des échéances restent hors périmètre.

## 5. Parcours navigateur achevés

- Dépôt d'une pièce PDF : **201**, fichier stocké sous UUID, ligne « cni ·
  cni-revue.pdf · Reçu · 01 janv. 2030 » et message de confirmation.
- Création de compte : **201**, compte visible en tête de liste, formulaire
  réinitialisé. Une adresse en `.test` est refusée en **422** avec le message du
  serveur affiché.
- Comptes de test désactivés et sessions révoquées ensuite.

Détail dans `journal_bloc_F.md`, section 6.

## 6. Preuve

- Suite complète : **317 tests réussis** après simplification.
- `alembic check` : aucune opération détectée.
- Aucun de ces parcours ne couvre la pagination, les dérogations, le mobile ni
  l'accessibilité.
