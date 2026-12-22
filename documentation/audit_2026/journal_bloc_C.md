# Journal des modifications — Bloc C (isolation des tests et CI)

Date : 15 novembre 2026.
Périmètre validé : isolation des tests et matrice CI. L'alignement complet des
modèles et `alembic check` sont reportés au bloc D, sur décision explicite.

## 1. Fichiers modifiés

| Fichier | Modification |
|---|---|

## 2. Cause du défaut

s'exécutaient plus.

variable, dix tests verts.

## 3. Résultats réels

| Exécution | Résultat |
|---|---|
| build frontend | réussi (aucun fichier frontend modifié dans ce bloc) |

## 4. `alembic check` : reporté au bloc D, avec mesure

La vérification n'est pas verte aujourd'hui, pour deux raisons mesurées :

1. **Base non à jour** : elle est en `0009_audit_actions`, la révision `0010`
   du bloc B n'est pas appliquée. Le rôle applicatif `creditrisk_app` n'est pas
   propriétaire des tables (elles appartiennent à `postgres`) et n'a pas le
   droit `CREATEDB`. `alembic check` répond :
   `Target database is not up to date`.
2. **Écart de métadonnées** : la comparaison directe des modèles SQLAlchemy au
   catalogue PostgreSQL relève **208 différences**, dont :
   - ~55 index présents en base et absents des modèles ;
   - ~45 colonnes d'horodatage non nulles en base et nullables dans les modèles ;
   - ~45 commentaires de tables ou colonnes ;
   - ~15 contraintes (nom ou définition) ;
   - ~10 types divergents (`SMALLINT`/`INTEGER`, `TEXT`/`VARCHAR`) ;
   - 2 colonnes absentes des modèles : `collateral.expiry_date` et
     `business_stakeholders.national_id_number` ;
   - 7 colonnes de la révision 0010, attendues.

La CI actuelle construit la base publique avec `alembic upgrade head` seul, sans
les scripts SQL 0006 à 0008 : elle ne contient donc pas les 76 tables attendues
par les modèles. Ajouter `alembic check` maintenant échouerait sur des tables
entières. Le contrôle sera ajouté avec la chaîne unique du bloc D.

## 5. Ce qui n'a pas pu être vérifié

- Exécution réelle du workflow GitHub (rien n'a été poussé).
- `alembic check` vert : dépend de l'application de 0010 par le propriétaire et
  de l'alignement des modèles (bloc D).

## 6. Commandes à relancer

```bash
cd backend
```
