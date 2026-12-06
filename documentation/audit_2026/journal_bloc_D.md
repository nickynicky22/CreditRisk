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
| `backend/tests/test_p2_migration_chain.py` | **nouveau** : une seule tête, 76 tables, zéro écart ; preuve de couverture des objets 0006–0008 et absence des scripts |
| `backend/tests/conftest.py` | retrait des `ALTER TABLE` devenus inutiles |
| `backend/scripts/sync_dev_schema.py` | tête de référence portée à `0011_schema_convergence` |
| `.github/workflows/ci.yml` | étape `alembic check` après la remontée |
| `backend/scripts/migrations/0006…0008*.sql` | **supprimés** : objets couverts par la chaîne Alembic |
| `backend/scripts/apply_migration_0006.py` | **supprimé** : lanceur du script historique |
| `backend/tests/test_lot3a_migration.py` | **supprimé** : testait le script SQL, remplacé par le test de couverture Alembic |
| `backend/scripts/migrate.ps1` | références à 0006/0007 retirées |
| `documentation/exploitation/audit_immutabilite.md` | **nouveau** : proposition de déclencheurs, droits et ancrage, non appliquée |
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

- **La base réelle est passée en `0011` le 19 novembre 2026** (voir §5) : les
  révisions 0010 et 0011 y ont été appliquées par le rôle propriétaire.
- **`alembic check` sur la base réelle reste rouge** : elle contient 200 objets
  legacy créés par les scripts SQL (index `idx_*`, commentaires, types,
  nullabilités) que les modèles ne déclarent pas. La référence du bloc D reste
  une **installation neuve**, celle que la CI construit.
- Aucun déclencheur bloquant `UPDATE`/`DELETE` n'est appliqué sur `audit_logs` :
  les tests de détection de falsification modifient volontairement la table. La
  proposition complète (déclencheurs, révocation des droits, ancrage hors base)
  est dans `documentation/exploitation/audit_immutabilite.md` ; elle attend
  l'accord de l'exploitation.
- Le workflow GitHub n'a pas été exécuté : rien n'a été poussé.

## 5. Application à la base réelle (19 novembre 2026)

Une sauvegarde complète a été prise avant l'opération :
`creditrisk_ai_20261119_235019.dump` (format personnalisé, 330 Ko), avec
`pg_dump -Fc -Z 6`. Elle a ensuite été déplacée hors du dépôt, dans
`$TEMP/creditrisk_ai_backups/`, pour respecter le test d'hygiène qui interdit un
dossier `backups/` dans le projet. Les migrations ont été appliquées avec le rôle
propriétaire `postgres` :

```bash
DATABASE_URL='postgresql+psycopg2://postgres:<mot_de_passe>@localhost:5432/creditrisk_ai' \
  python -m alembic upgrade head
# 0009_audit_actions -> 0010_lot2b_affordability -> 0011_schema_convergence
```

Vérifications faites avec le rôle applicatif `creditrisk_app` (sans DDL) :

| Contrôle | Résultat |
|---|---|
| `alembic_version` | **`0011_schema_convergence`** |
| Tables dans `public` | **76** |
| Colonnes de 0010/0011 | **8/8** (`convention_employeur`, les 6 colonnes de `affordability_assessments`, `collateral.expiry_date`) |
| Index de 0011 | **15/15** |
| Lecture applicative des nouvelles colonnes | **OK** |
| `compare_metadata` sur la base réelle | **200 écarts legacy** : 53 index `idx_*`, 41 commentaires de table, 66 nullabilités, 12 commentaires de colonne, 10 types, 10 contraintes à retirer, 4 contraintes attendues, 3 clés étrangères, 1 colonne |

Ces 200 écarts sont antérieurs à 0010/0011 et viennent des scripts SQL
0006–0008 : `alembic check` reste rouge sur cette base, comme annoncé. Le
référentiel de comparaison reste une base neuve construite par Alembic.

## 6. Suppression des scripts 0006 à 0008 (19 novembre 2026)

Les scripts `0006_lot3a_personnes_morales.sql`,
`0007_lot3c_parcours_personnes_morales.sql` et
`0008_lot5b_auth_audit_immuable.sql`, leurs rollbacks, ainsi que
`scripts/apply_migration_0006.py` et `tests/test_lot3a_migration.py`, ont été
supprimés.

Preuve de redondance : `test_la_chaine_couvre_les_objets_des_scripts_0006_a_0008`
construit un schéma uniquement par `alembic upgrade head` et vérifie la présence
des tables et colonnes de 3A/3C/5B ; il passe. Le test
d'absence échouait avant suppression sur les six fichiers ; il passe après.

`scripts/migrate.ps1` ne référence plus 0006/0007. Les objets restent couverts
par les modèles et la chaîne Alembic ; l'historique Git conserve les scripts
supprimés.

## 7. Proposition d'immuabilité du journal d'audit

`documentation/exploitation/audit_immutabilite.md` décrit, sans les appliquer :
les déclencheurs refusant `UPDATE`/`DELETE`, la révocation des droits du rôle
applicatif, l'ancrage périodique de la tête de chaîne hors base et leurs
limites. Un superutilisateur peut encore désactiver les protections et
recalculer la chaîne ; l'ancrage rend la falsification détectable, pas
impossible. Aucune de ces mesures n'est active.

## 8. Commandes de vérification

```bash
cd backend
python -m alembic heads
python -m alembic check
python -m pytest tests/test_p2_migration_chain.py tests/test_lot5_migrations.py -q
```

## 9. Convergence de la base réelle (0012)

La révision `0012_legacy_convergence` aligne la base réelle sur les modèles :
**200 objets** (66 nullabilités, 53 index, 41 commentaires de table, 12
commentaires de colonne, 10 types, 10 contraintes, 3 clés étrangères, 1 colonne
vide). Elle est idempotente et sans effet sur une base neuve.

Preuve : `test_p2_migration_chain.py` construit un schéma uniquement par
`alembic upgrade head`, compte 76 tables et compare les modèles : **5 réussis,
zéro écart**. La suite complète après application de 0012 compte **315 tests,
sortie 0**.

Sauvegarde pré-0012 : `$TEMP/creditrisk_ai_backups/creditrisk_ai_pre_0012_20261120_012807.dump`
(317 Ko, schéma `public`, format personnalisé).

**Application réelle** : 0012 a été appliquée le 20 novembre 2026 avec le rôle
`postgres` (propriétaire des 76 tables), via un `pgpass` local hors dépôt.
Résultat : `alembic current` = `0012_legacy_convergence (head)` ;
`alembic check` = « No new upgrade operations detected. » avec `postgres`
**et** avec `creditrisk_app`. Le compte applicatif reste sans droit DDL ; le
mot de passe `postgres` n'est pas dans le dépôt.
