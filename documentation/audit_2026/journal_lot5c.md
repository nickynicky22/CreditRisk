# Journal du LOT 5C — Reporting, profils et qualité des données

Date de rédaction : 27 novembre 2026 (lot réalisé antérieurement).
Périmètre : tableaux de bord par profil, indicateurs de qualité des données,
états mensuels, exports XLSX et PDF, périmètre de lecture, rôles en lecture seule.

Aucun indicateur n'est inventé : chacun porte sa formule, sa période et sa
population, et les tests recalculent à la main au moins un d'entre eux.

---

## 1. Modules concernés

| Fichier | Rôle |
|---|---|
| `backend/app/routers/reporting.py` | `/reporting/profiles/{analyst,supervisor,risques,direction,audit}`, `/data-quality`, `/monthly-states`, exports `.xlsx` et `.pdf`, `/_guard/mutation-check` |
| `backend/app/services/reporting.py` | Calcul des tableaux de bord, des indicateurs et des états mensuels |
| `backend/app/auth/access.py` | Périmètre de lecture, `READ_ONLY_ROLES` |
| `backend/tests/test_lot5c_reporting.py` | 4 tests |
| `frontend/src/pages/ReportsPage.tsx` (bloc F) | Écran de consultation et d'export |

## 2. Comportement obtenu

- **Profils** : `analyst` (analyste, admin), `supervisor` (superviseur, admin),
  `risques` (risques, contrôle interne, audit, admin), `direction` (direction,
  admin), `audit` (audit, contrôle interne, admin). Un analyste qui demande le
  profil risques reçoit `403`, avec un message mentionnant le refus.
- **Qualité des données** : indicateur `part_dossiers_incomplets` = 100 ×
  incomplets / total, calculé **sur le périmètre de l'utilisateur**. Vérifié à la
  main : 2 incomplets sur 4 dossiers ⇒ 50,0 %, numérateur 2, dénominateur 4. Chaque
  indicateur porte `formule`, `periode` et `population`.
- **Périmètre des états mensuels** : un analyste ne voit que les dossiers qu'il a
  soumis. Deux analystes avec 2 et 5 dossiers du mois obtiennent respectivement
  `total = 2` et `total = 5`.
- **Exports** : `export.xlsx` rend
  `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet` et
  `export.pdf` rend `application/pdf`. Chaque export écrit une ligne d'audit
  `EXPORT` (format, mois, rôle, mention, présence de données nominatives).
- **Lecture seule** : `POST /reporting/_guard/mutation-check` rend `403` pour un
  rôle de `READ_ONLY_ROLES` (`auditor`, `risques`, `controle_interne`,
  `direction`) ; un auditeur ne peut pas créer de fiche client (`403`).

## 3. Tests — exécution réelle du 27 novembre 2026

```bash
cd backend
AI_MODE=disabled ./venv/Scripts/python.exe -m pytest tests/test_lot5c_reporting.py
# 4 passed, 1 warning
```

Les tests créent leurs propres clients et dossiers puis les suppriment, y compris
les lignes `expected_loss` qui n'ont pas de clé étrangère vers `loan_applications`.

## 4. Hypothèses à valider

- La répartition des profils par rôle est une proposition de conception. La banque
  doit confirmer qui voit quoi, en particulier pour `pme_director` et
  `compliance_officer`, qui accèdent à `/data-quality` mais n'ont pas de profil
  dédié.
- La définition de « dossier incomplet » retenue est celle du statut métier. Une
  autre définition (pièces manquantes, données non vérifiées) changerait
  l'indicateur.
- Le mois de référence et la notion de « portefeuille » sont celles du code, pas
  une convention comptable validée.

## 5. Limites

- Quatre tests seulement : les profils `supervisor`, `direction` et `audit` ne sont
  pas couverts par un test dédié ; seul le refus de l'analyste sur `risques` l'est.
- Aucune vérification du **contenu** des fichiers exportés au-delà du type MIME :
  ni le nombre de feuilles, ni les libellés, ni l'absence de données interdites ne
  sont testés.
- Aucun test de charge sur les états mensuels : les agrégations sont les requêtes
  les plus lourdes de l'application (voir `journal_lot5.md`, § tableau de bord).
- L'écran `ReportsPage` du bloc F a été compilé, pas parcouru dans un navigateur.
