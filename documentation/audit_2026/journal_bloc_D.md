# Journal des modifications — Bloc D (chaîne de migrations unique)

Date : 17 novembre 2026.
Périmètre validé : rendre une base neuve entièrement reproductible par Alembic,
aligner les modèles, retirer le DDL au démarrage et ajouter `alembic check` à la
CI. La convergence de la base réelle reste hors périmètre.

## 1. Constat mesuré

Une base jetable (`d_check`) construite uniquement par `alembic upgrade head`
contenait déjà **76 tables** et la révision `0010_lot2b_affordability`. La
comparaison avec les modèles donnait **16 écarts**, et non 208 :

- **15 index** créés par les révisions 0002/0003 mais jamais déclarés dans les
  modèles ;
- **1 colonne** : `collateral.expiry_date`, présente depuis le schéma initial.

Les 208 écarts de la base réelle viennent des scripts SQL 0006–0008 appliqués
historiquement : index `idx_*`, commentaires, nullabilités, types. La base réelle
est donc un héritage, pas la référence reproductible.

## 2. Fichiers modifiés

| Fichier | Modification |
|---|---|
| `backend/app/models/customer.py` | 3 index (`agency/created_at`, `created_at/id`, `client_type/segment`) |
| `backend/app/models/application.py` | 5 index (dossiers et transitions de statut) |
| `backend/app/models/loans.py` | `ix_loans_customer_id` |
| `backend/app/models/risk.py` | `ix_credit_scores_application` |
| `backend/app/models/compliance.py` | `ix_fraud_alerts_status` |
| `backend/app/models/security.py` | `ix_login_attempts_email_attempted` |
| `backend/app/models/reference.py` | `ix_users_created_at` |
| `backend/app/models/governance.py` | 2 index sur `audit_logs` |
| `backend/app/models/collateral.py` | `expiry_date` |
| `backend/alembic/versions/0011_schema_convergence.py` | **nouveau** : crée les objets s'ils manquent, sans jamais les retirer |
| `backend/app/main.py` | retrait de `ensure_security_tables` : plus aucun DDL au démarrage |
| `backend/tests/test_p2_migration_chain.py` | **nouveau** : une seule tête, 76 tables, zéro écart |
| `backend/tests/conftest.py` | retrait des `ALTER TABLE` devenus inutiles |
| `backend/scripts/sync_dev_schema.py` | tête de référence portée à `0011_schema_convergence` |
| `.github/workflows/ci.yml` | étape `alembic check` après la remontée |
| `documentation/audit_2026/journal_bloc_D.md` | ce journal |

La révision 0011 est **idempotente** (`ADD COLUMN IF NOT EXISTS`,
`CREATE INDEX IF NOT EXISTS`). Sa descente est volontairement sans effet : les
index appartiennent à 0002/0003 et la colonne au schéma initial. Les retirer
casserait la descente de 0003, qui tente de les supprimer à son tour.

## 3. Résultats réels

| Vérification | Résultat |
|---|---|
| `alembic check` sur la base construite par Alembic | **`No new upgrade operations detected.`** |
| `alembic downgrade 0010` puis `upgrade head` | **succès** |
| Test de chaîne (schéma jetable) | **3 réussis** |
| `test_lot5_migrations.py` + test de chaîne | **6 réussis** |
| Suite complète avec `AI_MODE=disabled` | **302 tests, sortie 0** |
| Suite complète sans `AI_MODE` | **302 tests, sortie 0** |
| `alembic heads` | **une seule tête : `0011_schema_convergence`** |

Un premier essai avait échoué sur deux tests de descente : le `downgrade` de
0011 supprimait les index de 0002/0003, puis 0003 échouait en voulant les
supprimer à nouveau. La descente a été rendue sans effet, et les tests sont
repassés au vert.

## 4. Limites explicites

- **La base réelle est toujours en `0009`.** La migration 0010 n'a pas pu être
  appliquée par le rôle applicatif. Le propriétaire doit exécuter
  `alembic upgrade head` ; 0011 créera alors les index manquants.
- **`alembic check` sur la base réelle restera rouge** après 0010/0011 : elle
  contient environ 192 objets legacy créés par les scripts SQL (index `idx_*`,
  commentaires, types) que les modèles ne déclarent pas. La référence du bloc D
  est une **installation neuve**, celle que la CI construit.
- Aucun déclencheur bloquant `UPDATE`/`DELETE` n'a été ajouté sur `audit_logs` :
  les tests de détection de falsification modifient volontairement la table. La
  révocation physique des droits reste une action d'exploitation.
- Le workflow GitHub n'a pas été exécuté : rien n'a été poussé.

## 5. Commandes de vérification

```bash
cd backend
python -m alembic heads
python -m alembic check
python -m pytest tests/test_p2_migration_chain.py tests/test_lot5_migrations.py -q
```
